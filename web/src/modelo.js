// Carga del codificador ONNX, la galería y las fichas; clasificación por coseno.
// La lógica de puntajes replica vpc/galeria.py (GaleriaCoseno).
import { normalizar, recorteBox } from "./preproceso.js";

// ORT se importa dinámicamente para que quede en su propio chunk: sus workers
// (multihilo) re-importan el módulo que lo contiene, y si fuera main.js
// ejecutarían código de la interfaz dentro del worker ("document is not defined").
let ort = null;

const BASE = import.meta.env.BASE_URL + "modelo/";

export class ModeloNoEntrenado extends Error {}

async function descargar(url, alProgreso) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  const total = Number(r.headers.get("content-length")) || 0;
  if (!r.body || !total || !alProgreso) return new Uint8Array(await r.arrayBuffer());
  const lector = r.body.getReader();
  const partes = [];
  let recibido = 0;
  for (;;) {
    const { done, value } = await lector.read();
    if (done) break;
    partes.push(value);
    recibido += value.length;
    alProgreso(recibido / total);
  }
  const out = new Uint8Array(recibido);
  let o = 0;
  for (const p of partes) {
    out.set(p, o);
    o += p.length;
  }
  return out;
}

export class Reconocedor {
  /** Carga galeria.json, galeria.bin, fichas.json y el modelo ONNX. */
  static async cargar(alProgreso = () => {}) {
    const rMeta = await fetch(BASE + "galeria.json");
    if (rMeta.status === 404 || !(rMeta.headers.get("content-type") || "").includes("json")) {
      throw new ModeloNoEntrenado("No se encontró modelo/galeria.json");
    }
    const meta = await rMeta.json();
    const [bin, fichas] = await Promise.all([
      descargar(BASE + "galeria.bin"),
      fetch(import.meta.env.BASE_URL + "fichas.json").then((r) => r.json()),
    ]);
    const galeria = new Float32Array(bin.buffer, bin.byteOffset, bin.byteLength / 4);
    if (galeria.length !== meta.n * meta.dim) throw new Error("galeria.bin no coincide con galeria.json");

    ort = await import("onnxruntime-web/wasm");
    const hilos = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1;
    ort.env.wasm.numThreads = hilos;
    const bytes = await descargar(BASE + (meta.archivo_modelo || "encoder.onnx"), alProgreso);
    const sesion = await ort.InferenceSession.create(bytes, {
      executionProviders: ["wasm"],
      graphOptimizationLevel: "all",
    });
    const r = new Reconocedor(meta, galeria, fichas, sesion);
    r.hilos = hilos;
    r.tamModeloMB = bytes.byteLength / 1e6;
    return r;
  }

  constructor(meta, galeria, fichas, sesion) {
    this.meta = meta;
    this.galeria = galeria;
    this.sesion = sesion;
    this.fichas = Object.fromEntries(fichas.productos.map((p) => [p.id, p]));
    this.etiquetas = Int32Array.from(meta.etiquetas);
    this.K = meta.clases.length;
    this.D = meta.dim;
    this.N = meta.n;
    this.protos = this.#prototipos();
  }

  #prototipos() {
    const { K, D, N } = this;
    const P = new Float64Array(K * D);
    for (let i = 0; i < N; i++) {
      const c = this.etiquetas[i];
      for (let d = 0; d < D; d++) P[c * D + d] += this.galeria[i * D + d];
    }
    for (let c = 0; c < K; c++) {
      let n2 = 0;
      for (let d = 0; d < D; d++) n2 += P[c * D + d] ** 2;
      const n = Math.sqrt(n2) || 1;
      for (let d = 0; d < D; d++) P[c * D + d] /= n;
    }
    return P;
  }

  /** pixeles RGBA -> {tensor de entrada, miniatura RGB 224x224, ms} */
  preprocesar(rgba, ancho, alto) {
    const t0 = performance.now();
    const { tam, media, desv } = this.meta.entrada;
    const rgb = recorteBox(rgba, ancho, alto, tam);
    const x = normalizar(rgb, tam, media, desv);
    return { x, rgb, ms: performance.now() - t0 };
  }

  async embedding(x) {
    const { tam } = this.meta.entrada;
    const t0 = performance.now();
    const entrada = new ort.Tensor("float32", x, [1, 3, tam, tam]);
    const salida = await this.sesion.run({ [this.sesion.inputNames[0]]: entrada });
    const e = salida[this.sesion.outputNames[0]].data;
    return { e: Float32Array.from(e), ms: performance.now() - t0 };
  }

  /** Puntaje por clase: prototipo o promedio de los k vecinos más similares. */
  puntajes(q) {
    const { K, D, N } = this;
    const s = new Float64Array(K);
    if (this.meta.metodo === "proto") {
      for (let c = 0; c < K; c++) {
        let v = 0;
        for (let d = 0; d < D; d++) v += q[d] * this.protos[c * D + d];
        s[c] = v;
      }
      return s;
    }
    const porClase = Array.from({ length: K }, () => []);
    for (let i = 0; i < N; i++) {
      let v = 0;
      const o = i * D;
      for (let d = 0; d < D; d++) v += q[d] * this.galeria[o + d];
      porClase[this.etiquetas[i]].push(v);
    }
    for (let c = 0; c < K; c++) {
      const arr = porClase[c].sort((a, b) => b - a);
      const k = Math.min(this.meta.k, arr.length);
      let suma = 0;
      for (let j = 0; j < k; j++) suma += arr[j];
      s[c] = suma / k;
    }
    return s;
  }

  clasificar(e) {
    const s = this.puntajes(e);
    const orden = [...s.keys()].sort((a, b) => s[b] - s[a]);
    const [i1, i2] = orden;
    const id = this.meta.clases[i1];
    return {
      id,
      ficha: this.fichas[id],
      confianza: s[i1],
      segundo: { id: this.meta.clases[i2], ficha: this.fichas[this.meta.clases[i2]], confianza: s[i2] },
      aceptado: s[i1] >= this.meta.tau,
      tau: this.meta.tau,
      puntajes: Object.fromEntries(this.meta.clases.map((c, i) => [c, s[i]])),
    };
  }

  /** Pipeline completo desde pixeles RGBA. */
  async reconocer(rgba, ancho, alto) {
    const p = this.preprocesar(rgba, ancho, alto);
    const { e, ms } = await this.embedding(p.x);
    const t0 = performance.now();
    const r = this.clasificar(e);
    r.ms = { preproceso: p.ms, inferencia: ms, busqueda: performance.now() - t0 };
    r.ms.total = r.ms.preproceso + r.ms.inferencia + r.ms.busqueda;
    r.miniatura = p.rgb;
    r.embedding = e;
    return r;
  }
}

// ---------------------------------------------------------------- imágenes

const MAX_PIXELES = 16_700_000; // límite de canvas en iOS Safari

/** Decodifica un archivo/blob con orientación EXIF -> {rgba, ancho, alto, aproximado} */
export async function pixelesDeArchivo(archivo) {
  let bmp;
  try {
    bmp = await createImageBitmap(archivo, { imageOrientation: "from-image" });
  } catch {
    throw new Error("No se pudo leer la imagen. Si es HEIC, usa la cámara o convierte a JPG.");
  }
  return pixelesDeFuente(bmp, bmp.width, bmp.height, () => bmp.close());
}

/** Captura el cuadro actual de un <video>. */
export function pixelesDeVideo(video) {
  return pixelesDeFuente(video, video.videoWidth, video.videoHeight);
}

function pixelesDeFuente(fuente, ancho, alto, liberar = () => {}) {
  let w = ancho, h = alto, aproximado = false;
  if (w * h > MAX_PIXELES) {
    // Imagen enorme (p. ej. 48 MP): se reduce con el escalador del navegador.
    // Rompe la igualdad bit a bit con Python, pero solo en este caso extremo.
    const f = Math.sqrt(MAX_PIXELES / (w * h));
    w = Math.floor(w * f);
    h = Math.floor(h * f);
    aproximado = true;
  }
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
  ctx.drawImage(fuente, 0, 0, w, h);
  liberar();
  const datos = ctx.getImageData(0, 0, w, h, { colorSpace: "srgb" }).data;
  return { rgba: datos, ancho: w, alto: h, aproximado };
}

export function coseno(a, b) {
  let ab = 0, aa = 0, bb = 0;
  for (let i = 0; i < a.length; i++) {
    ab += a[i] * b[i];
    aa += a[i] * a[i];
    bb += b[i] * b[i];
  }
  return ab / Math.sqrt(aa * bb);
}
