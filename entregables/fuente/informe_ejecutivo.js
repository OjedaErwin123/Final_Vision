const fs = require("fs");
const L = require("./lib");
const { d, P, H1, H2, VIN, NUM, FILA_IMG, TABLA } = L;
const C = (t) => `[[COMPLETAR: ${t}]]`;
const c = (t) => `[[${t}]]`;

const caratula = [
  new d.Paragraph({ spacing: { before: 1400 } }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 120 }, children: [new d.TextRun({ text: "INFORME EJECUTIVO", size: 26, bold: true, color: "2A6FDB" })] }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 200 }, children: [new d.TextRun({ text: "Identificador visual de piezas de computadora", size: 40, bold: true, color: "1F3A5F" })] }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 1400 }, children: [new d.TextRun({ text: "Una foto con el celular y el técnico sabe qué pieza tiene en la mano, cómo instalarla y qué cuidados tener", size: 24, italics: true })] }),
  ...[["Preparado para", "Responsable de un taller de mantenimiento y soporte técnico"], ["Autor", "Erwin Alejandro Ojeda Justiniano"], ["Contexto", "Proyecto Integrador · Visión por Computadora · UCB Santa Cruz"], ["Docente", "Ing. Pedro Campos"], ["Aplicación", "[[COMPLETAR: URL de Vercel]]"]].map(([k, v]) =>
    new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 80 }, children: [new d.TextRun({ text: `${k}: `, bold: true }), ...L.runs(v)] })),
  new d.Paragraph({ spacing: { before: 1400 } }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: [new d.TextRun("Santa Cruz de la Sierra, diciembre de 2026")] }),
];

const cuerpo = [
  H1("1. Resumen"),
  P("En un taller de soporte técnico se manipulan a diario piezas que **se parecen mucho entre sí** pero no son intercambiables: un disco de laptop y uno de escritorio, un disco mecánico y uno de estado sólido. Confundirlas cuesta dinero (compras equivocadas) y tiempo (instalaciones fallidas). Este proyecto entrega una **aplicación web para el celular** que reconoce la pieza a partir de una foto y muestra al instante su ficha técnica: especificaciones, compatibilidad, pasos de instalación y precauciones. Cuando no está segura, **lo dice** en lugar de adivinar."),
  ...TABLA(["Indicador", "Meta", "Resultado"], [
    ["Piezas reconocidas correctamente (fotos nuevas)", "≥ 90 %", C("xx %")],
    ["Objetos ajenos aceptados por error", "≤ 5 %", C("x %")],
    ["Tiempo de respuesta en el celular", "< 2 s", C("x.x s")],
    ["Costo de operación (uso académico)", "—", "USD 0"],
  ], [52, 18, 30], "Resultados clave"),
  P("**Recomendación:** " + C("adoptar en piloto / ajustar antes de adoptar, según los resultados") + ". Se propone un piloto de un mes con los técnicos del taller, ampliando el catálogo a las 15–20 piezas de mayor rotación."),

  H1("2. El problema y la propuesta de valor"),
  P("Hoy, para identificar una pieza el técnico depende de su experiencia y de la etiqueta. Esto falla en tres situaciones frecuentes:"),
  VIN("**Piezas casi idénticas.** Un disco de 2.5\" (laptop) y uno de 3.5\" (escritorio) tienen la misma apariencia; un SSD tiene exactamente la misma forma que el disco de laptop."),
  VIN("**Etiquetas gastadas o incompletas** en piezas usadas, que además no dicen lo importante: por ejemplo, si una memoria funciona a 1.5 V o a 1.35 V."),
  VIN("**Información dispersa** en manuales y foros. Algunos datos son de seguridad, como que una fuente de poder **no debe abrirse** o que su selector debe estar en 230 V en Bolivia."),
  P("**Propuesta de valor:** una consulta de segundos, desde el celular que el técnico ya tiene, con información verificada y la misma para todos. Sirve especialmente para **técnicos nuevos y estudiantes en práctica**, que son quienes más se equivocan, y no requiere equipos adicionales ni conexión permanente."),

  H1("3. La solución"),
  P("El uso tiene tres pasos: **(1)** el técnico apunta la cámara a la pieza y toma la foto; **(2)** la aplicación la compara con fotos de referencia de cada pieza del catálogo; **(3)** muestra la ficha técnica o, si la foto no se parece lo suficiente a ninguna, el aviso “Producto no reconocido” con sugerencias para tomar una mejor foto. El botón “Escanear otro producto” deja la aplicación lista para la siguiente pieza."),
  ...FILA_IMG([["app_camara.png", "1. Tomar la foto"], ["app_resultado.png", "2. Ficha técnica y nivel de confianza"], ["app_no.png", "3. Aviso cuando no reconoce"]], "La aplicación en el celular " + C("reemplazar por capturas reales")),
  P("**Cómo “sabe” qué pieza es.** La aplicación usa un modelo de inteligencia artificial de uso general, desarrollado por Meta y de libre uso, que convierte cada foto en una especie de “huella digital” numérica. Fotos de la misma pieza producen huellas parecidas aunque cambien la luz, el ángulo o el fondo. La aplicación compara la huella de la foto nueva con las de las fotos de referencia tomadas en el taller, y solo muestra una ficha si la semejanza supera un **nivel mínimo de seguridad**, calibrado con fotos de objetos que no pertenecen al catálogo."),
  P("**Ventajas prácticas de este diseño:**"),
  VIN("**Privacidad:** la foto se analiza dentro del celular y no se envía a ningún servidor."),
  VIN("**Funciona sin conexión** después de la primera carga."),
  VIN("**Ampliar el catálogo es barato:** para agregar una pieza basta con tomarle unas 45 fotos y escribir su ficha. No hace falta “reentrenar” la inteligencia artificial."),
  VIN("**No necesita instalación:** se abre como una página web en cualquier celular moderno (Android o iPhone)."),

  H1("4. Resultados"),
  P("La aplicación se evaluó con un criterio exigente: fotos tomadas **en otro momento, con otro fondo y otra luz** (y, cuando fue posible, con otro celular) que las usadas para configurarla. Así se simula el uso real, en el que nadie fotografía la pieza igual que en las fotos de referencia."),
  ...TABLA(["Qué se midió", "Resultado", "Qué significa para el taller"], [
    ["Piezas del catálogo identificadas correctamente", C("xx %"), C("p. ej. 9 de cada 10 consultas dan la ficha correcta al primer intento")],
    ["Objetos ajenos que la app confunde con una pieza", C("x %"), C("p. ej. casi nunca muestra una ficha para algo que no está en el catálogo")],
    ["Piezas del catálogo que la app no se anima a identificar", C("x %"), "En esos casos pide otra foto; es una molestia menor, no un error."],
    ["Confusión más frecuente", C("p. ej. disco 2.5\" vs. 3.5\""), C("para esos casos la ficha incluye cómo distinguirlos físicamente")],
    ["Tiempo de respuesta en " + C("modelo de celular"), C("x.x s"), "Respuesta prácticamente inmediata."],
  ], [34, 18, 48], "Desempeño con fotos nuevas"),
  P("**Comparación con alternativas.** Se compararon otros tres enfoques: un modelo de propósito general que reconoce objetos solo por su descripción en texto, sin fotos del taller; un modelo clásico de reconocimiento entrenado con las mismas fotos; y una variante que decide con probabilidades en lugar de semejanza. " + C("Resumir en una frase cuál fue mejor y por cuánto; p. ej.: “El modelo general sin fotos propias confundió los discos en x % de los casos, lo que confirma que las fotos del propio taller son necesarias”.")),

  H1("5. Requisitos y costos de implementación"),
  ...TABLA(["Concepto", "Requisito", "Costo"], [
    ["Dispositivos", "Celulares que el taller ya tiene (Android o iPhone con navegador actualizado)", "USD 0"],
    ["Alojamiento de la aplicación", "Vercel. El plan Hobby es gratuito, pero solo para uso personal y no comercial (como este proyecto académico). Para uso comercial corresponde el plan Pro.", "USD 0 (académico); USD 20 por mes y por miembro (Pro)"],
    ["Configuración del modelo", "Google Colab (computadora en la nube con GPU); unos 15 minutos por actualización", "USD 0 (nivel gratuito)"],
    ["Agregar una pieza nueva", "≈ 45 fotos en 3–4 sesiones + redactar su ficha técnica", "≈ 1 hora de un técnico"],
    ["Mantenimiento", "Revisar las fichas cuando cambie el catálogo; volver a ejecutar la configuración", "≈ 1 hora por mes"],
    ["Conectividad", "Solo para la primera carga (≈ 23 MB, similar a una app pequeña)", "—"],
  ], [22, 52, 26], "Requisitos y costos"),
  P("La aplicación no requiere servidores propios ni licencias de software: todos los componentes son de código abierto con licencias que permiten su uso (Apache 2.0, MIT, BSD)."),

  H1("6. Limitaciones a tener en cuenta"),
  VIN("**Reconoce los ejemplares con los que se configuró.** Un disco de otra marca o color puede no ser reconocido, y en ese caso la app pide otra foto en vez de equivocarse. Para el uso real conviene fotografiar 2–3 ejemplares distintos de cada tipo."),
  VIN("**Una pieza por foto**, centrada en el cuadro."),
  VIN("**Lo que la vista no distingue tampoco lo distingue la app:** dos memorias de la misma forma y distinto voltaje, por ejemplo. Para eso hay que leer la etiqueta; la ficha lo advierte."),
  VIN("El indicador de confianza mide **qué tan parecida** es la foto a las referencias; no es un porcentaje de probabilidad de acierto."),

  H1("7. Recomendaciones"),
  NUM("**Piloto de un mes** con los técnicos del taller, registrando cuántas consultas resultan útiles y cuántas veces la app pide otra foto.", "numeros"),
  NUM("**Ampliar el catálogo** a las 15–20 piezas de mayor rotación, con 2–3 ejemplares por tipo.", "numeros"),
  NUM("**Asignar un responsable** de las fichas técnicas, porque la calidad de la información es tan importante como el reconocimiento.", "numeros"),
  NUM("**Evaluar una segunda fase** con lectura automática de etiquetas, que completaría datos como la capacidad o el voltaje que la imagen sola no resuelve.", "numeros"),
  NUM("Si se usa comercialmente, **pasar al plan Pro** de Vercel o alojar la página en un servidor del taller (son archivos estáticos y cualquier servidor web sirve).", "numeros"),
  P(""),
  P("**Enlaces:** aplicación " + C("URL de Vercel") + " · código y documentación técnica: github.com/OjedaErwin123/Final_Vision", { align: d.AlignmentType.LEFT }),
];

const pagina = { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } };
const doc = new d.Document({
  creator: "Erwin Alejandro Ojeda Justiniano",
  title: "Informe ejecutivo — Identificador visual de piezas",
  styles: L.estilos(276), // Arial 11, interlineado 1.15
  numbering: L.numeracion,
  sections: [
    { properties: { page: pagina }, children: caratula },
    { properties: { page: { ...pagina, pageNumbers: { start: 1 } } }, footers: { default: L.pie("Informe ejecutivo · Identificador visual de piezas") }, children: cuerpo },
  ],
});
d.Packer.toBuffer(doc).then((b) => { fs.writeFileSync(process.argv[2] || "Informe_ejecutivo.docx", b); console.log("ok"); });
