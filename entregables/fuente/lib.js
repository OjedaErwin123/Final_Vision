// Utilidades compartidas para generar los documentos Word (docx-js).
const fs = require("fs");
const path = require("path");
const d = require("docx");

const A = (p) => path.join(__dirname, "assets", p);
const SIZES = JSON.parse(fs.readFileSync(A("sizes.json"), "utf8"));
const FUENTE = "Arial";
const ANCHO_UTIL = 9360; // Carta con márgenes de 1": 12240 - 2*1440 (DXA)
const ANCHO_PX = 624; // ancho útil en px (96 dpi)

// Mini-marcado en línea: **negrita**, *cursiva*, `código`, [[COMPLETAR: ...]] resaltado
function runs(texto, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[\[[^\]]+\]\])/g;
  let i = 0, m;
  while ((m = re.exec(texto))) {
    if (m.index > i) out.push(new d.TextRun({ text: texto.slice(i, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new d.TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("[[")) out.push(new d.TextRun({ text: "[" + t.slice(2, -2) + "]", highlight: "yellow", bold: true, ...base }));
    else if (t.startsWith("`")) out.push(new d.TextRun({ text: t.slice(1, -1), font: "Consolas", ...base, size: (base.size || 22) - 2 }));
    else out.push(new d.TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    i = m.index + t.length;
  }
  if (i < texto.length) out.push(new d.TextRun({ text: texto.slice(i), ...base }));
  return out;
}

const P = (t, o = {}) =>
  new d.Paragraph({ children: runs(t, o.run || {}), alignment: o.align ?? d.AlignmentType.JUSTIFIED, spacing: { after: 120, ...(o.spacing || {}) }, keepNext: o.keepNext, indent: o.indent });
const H1 = (t) => new d.Paragraph({ text: t, heading: d.HeadingLevel.HEADING_1 });
const H2 = (t) => new d.Paragraph({ text: t, heading: d.HeadingLevel.HEADING_2 });
const H3 = (t) => new d.Paragraph({ text: t, heading: d.HeadingLevel.HEADING_3 });
const VIN = (t, nivel = 0) => new d.Paragraph({ children: runs(t), numbering: { reference: "vinetas", level: nivel }, spacing: { after: 60 }, alignment: d.AlignmentType.LEFT });
const NUM = (t, ref = "numeros") => new d.Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 }, spacing: { after: 60 }, alignment: d.AlignmentType.LEFT });
const SALTO = () => new d.Paragraph({ children: [new d.PageBreak()] });

let nFig = 0, nTab = 0, nEq = 0;
const reiniciar = () => { nFig = 0; nTab = 0; nEq = 0; };

function leyenda(t) {
  return new d.Paragraph({ children: runs(t, { size: 18, italics: true, color: "444444" }), alignment: d.AlignmentType.CENTER, spacing: { before: 60, after: 200 } });
}

function IMG(archivo, anchoPx, titulo) {
  const [w, h] = SIZES[archivo];
  const ancho = Math.min(anchoPx, ANCHO_PX);
  const alto = Math.round((h / w) * ancho);
  const parr = [
    new d.Paragraph({ children: [new d.ImageRun({ type: "png", data: fs.readFileSync(A(archivo)), transformation: { width: ancho, height: alto }, altText: { title: titulo || archivo, description: titulo || archivo, name: archivo } })], alignment: d.AlignmentType.CENTER, keepNext: !!titulo, spacing: { before: 120 } }),
  ];
  if (titulo) parr.push(leyenda(`Figura ${++nFig}. ${titulo}`));
  return parr;
}

// Varias imágenes en una fila (tabla sin bordes)
function FILA_IMG(items, titulo) {
  const anchoCol = Math.floor(ANCHO_UTIL / items.length);
  const sinBorde = { style: d.BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const bordes = { top: sinBorde, bottom: sinBorde, left: sinBorde, right: sinBorde };
  const celdas = items.map(([archivo, sub]) => {
    const [w, h] = SIZES[archivo];
    const ancho = Math.floor((anchoCol / 1440) * 96) - 16;
    return new d.TableCell({
      width: { size: anchoCol, type: d.WidthType.DXA }, borders: bordes,
      children: [
        new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: [new d.ImageRun({ type: "png", data: fs.readFileSync(A(archivo)), transformation: { width: ancho, height: Math.round((h / w) * ancho) }, altText: { title: sub, description: sub, name: archivo } })] }),
        new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: runs(sub, { size: 16, color: "444444" }) }),
      ],
    });
  });
  return [
    new d.Table({ width: { size: ANCHO_UTIL, type: d.WidthType.DXA }, columnWidths: items.map(() => anchoCol), borders: { ...bordes, insideHorizontal: sinBorde, insideVertical: sinBorde }, rows: [new d.TableRow({ children: celdas })] }),
    leyenda(`Figura ${++nFig}. ${titulo}`),
  ];
}

function EQ(nombre, anchoPx) {
  const archivo = `eq_${nombre}.png`;
  const [w, h] = SIZES[archivo];
  const ancho = anchoPx || Math.min(Math.round(w / 3.6), 470);
  const alto = Math.round((h / w) * ancho);
  return new d.Paragraph({
    tabStops: [{ type: d.TabStopType.CENTER, position: ANCHO_UTIL / 2 }, { type: d.TabStopType.RIGHT, position: ANCHO_UTIL }],
    spacing: { before: 100, after: 140 },
    children: [
      new d.TextRun("\t"),
      new d.ImageRun({ type: "png", data: fs.readFileSync(A(archivo)), transformation: { width: ancho, height: alto }, altText: { title: nombre, description: `Ecuación ${nombre}`, name: archivo } }),
      new d.TextRun({ text: `\t(${++nEq})`, font: FUENTE, size: 22 }),
    ],
  });
}

const borde = { style: d.BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const bordes = { top: borde, bottom: borde, left: borde, right: borde };

function TABLA(encabezados, filas, anchosRel, titulo, o = {}) {
  const total = anchosRel.reduce((a, b) => a + b, 0);
  const anchos = anchosRel.map((x) => Math.floor((x / total) * ANCHO_UTIL));
  anchos[anchos.length - 1] += ANCHO_UTIL - anchos.reduce((a, b) => a + b, 0);
  const tam = o.size || 18;
  const celda = (t, i, enc) =>
    new d.TableCell({
      width: { size: anchos[i], type: d.WidthType.DXA }, borders: bordes,
      shading: enc ? { fill: "1F3A5F", type: d.ShadingType.CLEAR, color: "auto" } : undefined,
      margins: { top: 60, bottom: 60, left: 90, right: 90 },
      children: String(t).split("\n").map((linea) => new d.Paragraph({ children: runs(linea, enc ? { bold: true, color: "FFFFFF", size: tam } : { size: tam }), alignment: d.AlignmentType.LEFT })),
    });
  const out = [];
  if (titulo) out.push(new d.Paragraph({ children: runs(`Tabla ${++nTab}. ${titulo}`, { size: 18, italics: true, color: "444444" }), keepNext: true, spacing: { before: 160, after: 60 } }));
  out.push(new d.Table({
    width: { size: ANCHO_UTIL, type: d.WidthType.DXA }, columnWidths: anchos,
    rows: [new d.TableRow({ tableHeader: true, children: encabezados.map((t, i) => celda(t, i, true)) }), ...filas.map((f) => new d.TableRow({ cantSplit: true, children: f.map((t, i) => celda(t, i, false)) }))],
  }));
  out.push(new d.Paragraph({ text: "", spacing: { after: 80 } }));
  return out;
}

function CODIGO(lineas) {
  return lineas.map((l, i) => new d.Paragraph({
    children: [new d.TextRun({ text: l || " ", font: "Consolas", size: 16 })],
    shading: { fill: "F3F4F6", type: d.ShadingType.CLEAR, color: "auto" },
    spacing: { after: 0, line: 240 }, indent: { left: 200 },
    keepLines: true, keepNext: i < lineas.length - 1,
  }));
}

function estilos(interlineado = 276) {
  const h = (size, before, after, color = "1F3A5F") => ({ run: { font: FUENTE, size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true } });
  return {
    default: { document: { run: { font: FUENTE, size: 22 }, paragraph: { spacing: { line: interlineado, lineRule: d.LineRuleType.AUTO } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...h(30, 360, 160), paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...h(25, 240, 100), paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...h(22, 180, 80, "2A6FDB"), paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
    ],
  };
}

const numeracion = {
  config: [
    { reference: "vinetas", levels: [
      { level: 0, format: d.LevelFormat.BULLET, text: "•", alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
      { level: 1, format: d.LevelFormat.BULLET, text: "–", alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 1000, hanging: 270 } } } },
    ] },
    ...["numeros", "numeros2", "numeros3", "numeros4", "numeros5"].map((reference) => ({ reference, levels: [{ level: 0, format: d.LevelFormat.DECIMAL, text: "%1.", alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] })),
  ],
};

function pie(texto) {
  return new d.Footer({
    children: [new d.Paragraph({
      alignment: d.AlignmentType.CENTER,
      children: [new d.TextRun({ text: texto + "  ·  Página ", size: 16, color: "666666" }), new d.TextRun({ children: [d.PageNumber.CURRENT], size: 16, color: "666666" })],
    })],
  });
}

module.exports = { d, runs, P, H1, H2, H3, VIN, NUM, SALTO, IMG, FILA_IMG, EQ, TABLA, CODIGO, estilos, numeracion, pie, leyenda, reiniciar, ANCHO_UTIL, FUENTE };
