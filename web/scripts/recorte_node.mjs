// Uso: node recorte_node.mjs entrada.rgba ancho alto salida.rgb
// Aplica recorteBox (el mismo código de la app) a pixeles RGBA crudos.
import { readFileSync, writeFileSync } from "node:fs";
import { recorteBox } from "../src/preproceso.js";

const [, , entrada, ancho, alto, salida] = process.argv;
const rgba = new Uint8Array(readFileSync(entrada));
writeFileSync(salida, recorteBox(rgba, Number(ancho), Number(alto), 224));
