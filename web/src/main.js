import "./estilo.css";

import { coseno, ModeloNoEntrenado, pixelesDeArchivo, pixelesDeVideo, Reconocedor } from "./modelo.js";

const $ = (id) => document.getElementById(id);
let modelo = null;
let flujo = null; // MediaStream de la cámara
const historialMs = [];

// ------------------------------------------------------------------ vistas
function mostrar(id) {
  document.querySelectorAll(".vista").forEach((v) => v.classList.toggle("activa", v.id === id));
  window.scrollTo({ top: 0 });
}

function escapar(t) {
  return String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function pintarMiniatura(canvas, rgb, tam) {
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(tam, tam);
  for (let i = 0; i < tam * tam; i++) {
    img.data[i * 4] = rgb[i * 3];
    img.data[i * 4 + 1] = rgb[i * 3 + 1];
    img.data[i * 4 + 2] = rgb[i * 3 + 2];
    img.data[i * 4 + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
}

// ------------------------------------------------------------------ cámara
async function iniciarCamara() {
  if (flujo) return;
  const video = $("video");
  try {
    flujo = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
      audio: false,
    });
    video.srcObject = flujo;
    await video.play().catch(() => {});
    $("sin-camara").hidden = true;
    $("b-capturar").hidden = false;
  } catch {
    $("sin-camara").hidden = false;
    $("b-capturar").hidden = true;
    video.hidden = true;
  }
}

function detenerCamara() {
  flujo?.getTracks().forEach((t) => t.stop());
  flujo = null;
}

async function volverACamara() {
  // R6: limpia el resultado anterior y vuelve a la cámara
  $("r-ficha").innerHTML = "";
  $("i-camara").value = "";
  $("i-subir").value = "";
  mostrar("v-camara");
  await iniciarCamara();
}

// ------------------------------------------------------------ reconocimiento
async function procesar(obtenerPixeles) {
  try {
    // Primero se leen los píxeles y DESPUÉS se apaga la cámara: si se apaga antes,
    // el <video> ya no tiene cuadro y se captura una imagen negra.
    const { rgba, ancho, alto } = await obtenerPixeles();
    detenerCamara();
    mostrar("v-procesando");
    await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0))); // pinta "Analizando…"
    const r = await modelo.reconocer(rgba, ancho, alto);
    historialMs.push(r.ms);
    if (r.aceptado) mostrarResultado(r);
    else mostrarNoReconocido(r);
  } catch (e) {
    alert(e.message || String(e));
    await volverACamara();
  }
}

function mostrarResultado(r) {
  const f = r.ficha;
  const tam = modelo.meta.entrada.tam;
  pintarMiniatura($("miniatura"), r.miniatura, tam);
  $("r-categoria").textContent = f.categoria;
  $("r-nombre").textContent = f.nombre;
  $("r-modelo").textContent = f.marca_modelo || "";
  $("r-modelo").hidden = !f.marca_modelo;
  $("r-confianza").textContent = r.confianza.toFixed(3);
  $("r-medidor").style.width = `${Math.max(0, Math.min(1, r.confianza)) * 100}%`;
  $("r-umbral").style.left = `${r.tau * 100}%`;
  $("r-umbral").title = `Mínimo para aceptar: ${r.tau.toFixed(3)}`;
  const margen = r.confianza - r.segundo.confianza;
  $("r-detalle").innerHTML =
    `Mínimo para aceptar ${r.tau.toFixed(3)} · Segundo candidato: <strong>${escapar(r.segundo.ficha.nombre)}</strong> ` +
    `(${r.segundo.confianza.toFixed(3)}, margen ${margen.toFixed(3)}) · ${r.ms.total.toFixed(0)} ms`;

  const specs = Object.entries(f.especificaciones)
    .map(([k, v]) => `<tr><th>${escapar(k)}</th><td>${escapar(v)}</td></tr>`)
    .join("");
  const lista = (xs) => xs.map((x) => `<li>${escapar(x)}</li>`).join("");
  const distinguir = (f.como_distinguir || [])
    .map((d) => `<li><strong>${escapar(modelo.fichas[d.id]?.nombre || d.id)}:</strong> ${escapar(d.pista)}</li>`)
    .join("");
  $("r-ficha").innerHTML = `
    <h3>Descripción</h3><p>${escapar(f.descripcion)}</p>
    <h3>Características típicas</h3><table class="specs">${specs}</table>
    ${f.revisar_etiqueta?.length ? `<h3>Qué revisar en la etiqueta</h3><ul class="etiqueta-lista">${lista(f.revisar_etiqueta)}</ul>` : ""}
    <h3>Compatibilidad</h3><p>${escapar(f.compatibilidad)}</p>
    <h3>Instalación</h3><ol>${lista(f.instalacion)}</ol>
    <h3>Precauciones</h3><ul class="precauciones">${lista(f.precauciones)}</ul>
    ${distinguir ? `<h3>No confundir con</h3><ul>${distinguir}</ul>` : ""}`;
  mostrar("v-resultado");
}

function mostrarNoReconocido(r) {
  pintarMiniatura($("miniatura-no"), r.miniatura, modelo.meta.entrada.tam);
  $("n-detalle").innerHTML =
    `La confianza más alta fue <strong>${r.confianza.toFixed(3)}</strong> (con ${escapar(r.ficha.nombre)}), ` +
    `por debajo del mínimo para aceptar (${r.tau.toFixed(3)}). Para no mostrar una ficha equivocada, la app no da un resultado.`;
  mostrar("v-no");
}

// ------------------------------------------------------------- diagnóstico
let ultimoDiag = null;
async function diagnostico() {
  const out = $("diag-salida");
  out.textContent = "Ejecutando…";
  const m = modelo.meta;
  const blob = await (await fetch(import.meta.env.BASE_URL + "modelo/paridad.jpg")).blob();
  const esperado = (await (await fetch(import.meta.env.BASE_URL + "modelo/paridad.json")).json()).embedding;
  const px = await pixelesDeArchivo(blob);
  const r = await modelo.reconocer(px.rgba, px.ancho, px.alto);
  const cos = coseno(r.embedding, esperado);

  const tiempos = [];
  const pre = modelo.preprocesar(px.rgba, px.ancho, px.alto);
  for (let i = 0; i < 23; i++) {
    const t = await modelo.embedding(pre.x);
    if (i >= 3) tiempos.push(t.ms); // 3 de calentamiento
  }
  tiempos.sort((a, b) => a - b);
  const media = tiempos.reduce((a, b) => a + b, 0) / tiempos.length;
  const p95 = tiempos[Math.ceil(0.95 * tiempos.length) - 1];
  ultimoDiag = {
    fecha: new Date().toISOString(),
    agente: navigator.userAgent,
    hilos: modelo.hilos,
    aislado: self.crossOriginIsolated,
    modelo: { metodo: m.metodo, k: m.k, tau: m.tau, variante: m.variante, galeria: m.n, dim: m.dim, mb: +modelo.tamModeloMB.toFixed(1), fecha: m.fecha },
    paridad_coseno: +cos.toFixed(6),
    // int8 dinámico: las activaciones se cuantizan en tiempo de ejecución y cada CPU/WASM
    // redondea distinto (medido: coseno ≈ 0.996 entre CPUs con píxeles idénticos;
    // |Δ similitud| media 0.005). Con fp32 la paridad es > 0.9999.
    paridad_ok: cos > 0.99,
    inferencia_ms: { media: +media.toFixed(1), mediana: +tiempos[tiempos.length >> 1].toFixed(1), p95: +p95.toFixed(1), n: tiempos.length },
    preproceso_ms: +pre.ms.toFixed(1),
    historial_sesion: historialMs.map((x) => +x.total.toFixed(1)),
  };
  out.textContent = JSON.stringify(ultimoDiag, null, 2);
  document.body.dataset.diag = cos > 0.99 ? "ok" : "fallo";
}

// ------------------------------------------------------------------ inicio
async function iniciar() {
  const params = new URLSearchParams(location.search);
  try {
    modelo = await Reconocedor.cargar((f) => {
      $("carga-barra").style.width = `${(f * 100).toFixed(0)}%`;
      $("carga-texto").textContent = `Descargando modelo… ${(f * 100).toFixed(0)} %`;
    });
  } catch (e) {
    if (e instanceof ModeloNoEntrenado) {
      $("sin-modelo-detalle").textContent = e.message;
      mostrar("v-sin-modelo");
    } else {
      $("carga-texto").textContent = `Error al cargar el modelo: ${e.message}`;
    }
    return;
  }
  const m = modelo.meta;
  $("pie-info").textContent = `DINOv2 · ${m.metodo === "proto" ? "prototipo" : `${m.k}-NN`} · τ ${m.tau.toFixed(3)} · ${m.n} ref.`;
  $("n-lista").textContent = m.clases.map((c) => modelo.fichas[c]?.nombre || c).join(", ");
  document.body.dataset.listo = "1";

  if (params.has("diag")) {
    mostrar("v-diag");
    return;
  }
  await volverACamara();
}

$("b-capturar").addEventListener("click", () => procesar(async () => pixelesDeVideo($("video"))));
$("i-camara").addEventListener("change", (e) => e.target.files[0] && procesar(() => pixelesDeArchivo(e.target.files[0])));
$("i-subir").addEventListener("change", (e) => e.target.files[0] && procesar(() => pixelesDeArchivo(e.target.files[0])));
$("b-otro").addEventListener("click", volverACamara);
$("b-reintentar").addEventListener("click", volverACamara);
$("b-diag").addEventListener("click", () => diagnostico().catch((e) => ($("diag-salida").textContent = "Error: " + e.message)));
$("b-diag-copiar").addEventListener("click", () => ultimoDiag && navigator.clipboard?.writeText(JSON.stringify(ultimoDiag, null, 2)));

iniciar();
