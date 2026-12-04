// Preprocesamiento idéntico a vpc/preproceso.py.
//
// Contrato:
//   1. Pixeles RGBA ya decodificados con orientación EXIF y en sRGB.
//   2. Recorte del cuadrado central con aritmética entera.
//   3. Redimensionado BOX a 224x224 replicando Pillow (Resample.c):
//      coeficientes en punto fijo de 22 bits y pase HORIZONTAL primero,
//      con resultado intermedio redondeado a 8 bits.
//   4. (pixel/255 - media)/desv en float32, orden CHW.
//
// Si los pasos 2-3 no son bit a bit iguales a los de Python, los embeddings
// se desplazan y el umbral τ calibrado deja de valer.

const BITS = 22; // PRECISION_BITS = 32 - 8 - 2 en Pillow
const UNO = 1 << BITS;

/** Coeficientes del filtro BOX de Pillow para una dimensión. */
function coeficientes(entrada, salida) {
  const escala = entrada / salida;
  const escalaFiltro = Math.max(escala, 1.0);
  const soporte = 0.5 * escalaFiltro; // soporte del filtro box = 0.5
  const limites = new Int32Array(salida * 2);
  const pesos = [];
  for (let xx = 0; xx < salida; xx++) {
    const centro = (xx + 0.5) * escala;
    let xmin = Math.trunc(centro - soporte + 0.5);
    if (xmin < 0) xmin = 0;
    let xmax = Math.trunc(centro + soporte + 0.5);
    if (xmax > entrada) xmax = entrada;
    xmax -= xmin;
    const k = new Float64Array(xmax);
    let suma = 0;
    for (let x = 0; x < xmax; x++) {
      const t = (x + xmin - centro + 0.5) / escalaFiltro;
      const w = t > -0.5 && t <= 0.5 ? 1.0 : 0.0;
      k[x] = w;
      suma += w;
    }
    const ki = new Int32Array(xmax);
    for (let x = 0; x < xmax; x++) {
      const v = suma !== 0 ? k[x] / suma : k[x];
      ki[x] = v < 0 ? Math.trunc(-0.5 + v * UNO) : Math.trunc(0.5 + v * UNO);
    }
    limites[xx * 2] = xmin;
    limites[xx * 2 + 1] = xmax;
    pesos.push(ki);
  }
  return { limites, pesos };
}

function clip8(v) {
  const r = Math.floor(v / UNO);
  return r < 0 ? 0 : r > 255 ? 255 : r;
}

/**
 * Recorta el cuadrado central de una imagen RGBA y la reduce a `tam` x `tam`
 * con el filtro BOX de Pillow. Devuelve RGB Uint8Array (tam*tam*3).
 */
export function recorteBox(rgba, ancho, alto, tam = 224) {
  const lado = Math.min(ancho, alto);
  const x0 = Math.floor((ancho - lado) / 2);
  const y0 = Math.floor((alto - lado) / 2);
  const h = coeficientes(lado, tam);
  const v = coeficientes(lado, tam);

  // Filas que necesita el pase vertical
  let yPrimera = lado, yUltima = 0;
  for (let i = 0; i < tam; i++) {
    yPrimera = Math.min(yPrimera, v.limites[i * 2]);
    yUltima = Math.max(yUltima, v.limites[i * 2] + v.limites[i * 2 + 1]);
  }
  const filas = yUltima - yPrimera;

  // Pase horizontal: (filas x lado) -> (filas x tam), uint8 intermedio
  const tmp = new Uint8Array(filas * tam * 3);
  const mitad = 1 << (BITS - 1);
  for (let y = 0; y < filas; y++) {
    const filaSrc = ((y0 + yPrimera + y) * ancho + x0) * 4;
    for (let xx = 0; xx < tam; xx++) {
      const xmin = h.limites[xx * 2], n = h.limites[xx * 2 + 1], k = h.pesos[xx];
      let r = mitad, g = mitad, b = mitad;
      for (let x = 0; x < n; x++) {
        const p = filaSrc + (xmin + x) * 4;
        r += rgba[p] * k[x];
        g += rgba[p + 1] * k[x];
        b += rgba[p + 2] * k[x];
      }
      const o = (y * tam + xx) * 3;
      tmp[o] = clip8(r);
      tmp[o + 1] = clip8(g);
      tmp[o + 2] = clip8(b);
    }
  }

  // Pase vertical: (filas x tam) -> (tam x tam)
  const out = new Uint8Array(tam * tam * 3);
  for (let yy = 0; yy < tam; yy++) {
    const ymin = v.limites[yy * 2] - yPrimera, n = v.limites[yy * 2 + 1], k = v.pesos[yy];
    for (let xx = 0; xx < tam; xx++) {
      let r = mitad, g = mitad, b = mitad;
      for (let y = 0; y < n; y++) {
        const p = ((ymin + y) * tam + xx) * 3;
        r += tmp[p] * k[y];
        g += tmp[p + 1] * k[y];
        b += tmp[p + 2] * k[y];
      }
      const o = (yy * tam + xx) * 3;
      out[o] = clip8(r);
      out[o + 1] = clip8(g);
      out[o + 2] = clip8(b);
    }
  }
  return out;
}

/** RGB uint8 (HWC) -> Float32Array CHW normalizado. */
export function normalizar(rgb, tam, media, desv) {
  const n = tam * tam;
  const x = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < 3; c++) {
      // mismo orden de operaciones que numpy en float32
      x[c * n + i] = Math.fround((Math.fround(rgb[i * 3 + c] / 255) - Math.fround(media[c])) / Math.fround(desv[c]));
    }
  }
  return x;
}
