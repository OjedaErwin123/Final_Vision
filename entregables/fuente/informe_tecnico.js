const fs = require("fs");
const L = require("./lib");
const { d, P, H1, H2, H3, VIN, NUM, SALTO, IMG, FILA_IMG, EQ, TABLA, CODIGO } = L;

const C = (t) => `[[COMPLETAR: ${t}]]`;
const c = (t) => `[[${t}]]`; // marcador corto para celdas numéricas

// ------------------------------------------------------------------ carátula
const caratula = [
  new d.Paragraph({ spacing: { before: 600 } }),
  ...["UNIVERSIDAD CATÓLICA BOLIVIANA “SAN PABLO”", "Unidad Académica Regional Santa Cruz", "Ingeniería en Inteligencia Artificial"].map((t, i) =>
    new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 80 }, children: [new d.TextRun({ text: t, bold: i === 0, size: i === 0 ? 28 : 24 })] })),
  new d.Paragraph({ spacing: { before: 900 } }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 200 }, children: [new d.TextRun({ text: "Visión por Computadora · Proyecto Integrador", size: 24, color: "2A6FDB", bold: true })] }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 240 }, children: [new d.TextRun({ text: "Reconocimiento visual de piezas de computadora para un taller de soporte técnico mediante embeddings auto-supervisados (DINOv2) y rechazo por similitud coseno", size: 36, bold: true, color: "1F3A5F" })] }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 900 }, children: [new d.TextRun({ text: "Parte 1 — Informe de investigación y aplicación", size: 24, italics: true })] }),
  ...[["Estudiante", "Erwin Alejandro Ojeda Justiniano"], ["Docente", "Ing. Pedro Campos"], ["Repositorio", "github.com/OjedaErwin123/Final_Vision"], ["Aplicación", "[[COMPLETAR: URL de Vercel]]"]].map(([k, v]) =>
    new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: 80 }, children: [new d.TextRun({ text: `${k}: `, bold: true }), ...L.runs(v)] })),
  new d.Paragraph({ spacing: { before: 1200 } }),
  new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: [new d.TextRun({ text: "Santa Cruz de la Sierra, diciembre de 2026", size: 22 })] }),
  SALTO(),
];

// ------------------------------------------------------------------ resumen
const resumen = [
  new d.Paragraph({ children: [new d.TextRun({ text: "Resumen", bold: true, size: 28, color: "1F3A5F" })], spacing: { after: 160 } }),
  P("En un taller de soporte técnico, varias piezas de computadora son visualmente muy parecidas. Un disco duro de 2.5\" y uno de 3.5\" comparten textura y etiqueta, y un SSD de 2.5\" comparte formato con el disco de laptop. Confundirlas lleva a comprar o instalar componentes incompatibles. Este trabajo presenta una aplicación web que, a partir de una fotografía tomada con el celular, reconoce cinco piezas (HDD 2.5\", HDD 3.5\", SSD 2.5\", memoria RAM DDR3 y fuente de poder ATX) y despliega su ficha técnica. El reconocimiento usa embeddings del modelo auto-supervisado DINOv2 ViT-S/14 y una búsqueda por similitud coseno contra una galería de fotos propias. Un umbral calibrado con objetos ajenos (tasa de aceptación falsa ≤ 5 %) permite responder “producto no reconocido” en lugar de mostrar una ficha equivocada. El dataset propio se capturó en cuatro sesiones con distinto fondo, iluminación y dispositivo, y se dividió por sesión para evitar fugas. El modelo se cuantizó a int8, se exportó a ONNX y se ejecuta íntegramente en el navegador del teléfono. Se verificó que el preprocesamiento en JavaScript es idéntico bit a bit al de Python. En la sesión de prueba independiente se obtuvo una exactitud de " + c("x.xx") + ", un F1 macro de " + c("x.xx") + ", una tasa de aceptación falsa de " + c("x %") + " y una latencia mediana de " + C("xxx ms") + " en el teléfono. El sistema se comparó con una sonda lineal softmax sobre las mismas características, con MobileNetV3 ajustado por fine-tuning y con CLIP zero-shot."),
  P("**Palabras clave:** reconocimiento de objetos, DINOv2, Vision Transformer, similitud coseno, reconocimiento de conjunto abierto, ONNX Runtime Web, cuantización."),
  SALTO(),
  new d.Paragraph({ children: [new d.TextRun({ text: "Contenido", bold: true, size: 28, color: "1F3A5F" })], spacing: { after: 160 } }),
  new d.TableOfContents("Contenido", { hyperlink: true, headingStyleRange: "1-2" }),
  P("*(En Word: clic derecho sobre el índice → Actualizar campos, para que aparezcan los números de página.)*", { run: { size: 18, color: "666666" } }),
  SALTO(),
];

// ------------------------------------------------------------------ 1
const cap1 = [
  H1("1. Formulación del problema y objetivos"),
  H2("1.1 Entorno y usuario"),
  P("El entorno es un **taller de mantenimiento y soporte técnico de computadoras**: un espacio donde se reciben, diagnostican y reparan equipos, y donde conviven piezas nuevas, usadas y retiradas. El **usuario** es un técnico de soporte, o un estudiante en formación, que tiene una pieza en la mano y necesita saber qué es, cuáles son sus especificaciones, con qué equipos es compatible y qué precauciones tomar al instalarla."),
  H2("1.2 Problema y justificación"),
  P("Identificar una pieza parece trivial, pero en la práctica falla por tres motivos:"),
  VIN("**Similitud visual entre piezas distintas.** Un HDD de 2.5\" y uno de 3.5\" tienen el mismo aspecto (carcasa metálica, etiqueta, conector SATA) y difieren sobre todo en escala y grosor. Un SSD de 2.5\" tiene exactamente el mismo formato que el HDD de laptop. Sin una referencia de tamaño, una foto o una mirada rápida los confunde."),
  VIN("**Etiquetas ilegibles o incompletas.** En piezas usadas la etiqueta suele estar gastada, tapada o en otro idioma, y no siempre indica lo que el técnico necesita (por ejemplo, si una RAM es DDR3 de 1.5 V o DDR3L de 1.35 V)."),
  VIN("**Información dispersa.** La compatibilidad y las precauciones (no abrir una fuente, el selector de 230 V en Bolivia, la sensibilidad a la estática) están repartidas en manuales y foros."),
  P("Un error tiene costo concreto: comprar un disco que no entra en la bahía, instalar una RAM con el voltaje equivocado o manipular una fuente sin precaución. Un sistema que reconozca la pieza desde una foto y muestre su ficha reduce ese riesgo. Igual de importante: **debe abstenerse** cuando no está seguro, porque una ficha equivocada mostrada con confianza es peor que ninguna."),
  H2("1.3 Objetivo general"),
  P("Diseñar, implementar y evaluar una aplicación web móvil que reconozca, a partir de una fotografía, cinco piezas de computadora de un taller de soporte técnico y despliegue su ficha técnica, rechazando con un umbral calibrado los objetos que no pertenecen al catálogo."),
  H2("1.4 Objetivos específicos"),
  ...TABLA(["Objetivo específico", "Métrica", "Meta", "Dónde se mide"], [
    ["OE1. Construir un dataset propio de 5 piezas, con variación controlada y sin fuga entre conjuntos", "imágenes por clase; pares duplicados entre conjuntos", "≥ 30 de entrenamiento por clase; 0 duplicados", "Tabla de conteo y detector dHash (§4)"],
    ["OE2. Reconocer las piezas conocidas en una sesión de prueba independiente", "exactitud y F1 macro (conjunto cerrado)", "≥ 0.90", "Sesión S4 (§7.2)"],
    ["OE3. Rechazar objetos ajenos al catálogo", "tasa de aceptación falsa (FAR) sobre negativos de S4, manteniendo la aceptación de conocidas", "FAR ≤ 5 %, aceptación ≥ 90 %", "§7.4"],
    ["OE4. Responder en tiempo útil en el teléfono", "latencia de inferencia en el navegador", "< 2 s (mediana)", "Modo diagnóstico de la app (§7.7)"],
    ["OE5. Cuantificar la dificultad del trío de discos y compararla con líneas base", "confusiones por par; diferencia frente a CLIP zero-shot y softmax", "análisis reportado", "§7.5"],
  ], [34, 26, 18, 22], "Objetivos específicos medibles"),
  H2("1.5 Alcance y supuestos"),
  VIN("**Cinco clases**, con **un ejemplar físico por clase**. El sistema reconoce *esos* ejemplares en condiciones nuevas. Generalizar a otras marcas o modelos de la misma categoría queda fuera del alcance y se discute como limitación (§8.3)."),
  VIN("**Una pieza por foto**, aproximadamente centrada. La aplicación analiza el cuadrado central de la imagen. No se hace detección de múltiples objetos."),
  VIN("Iluminación suficiente para distinguir la pieza a simple vista; fondo arbitrario."),
  VIN("Navegador moderno con WebAssembly (Chrome, Safari o Firefox recientes) y conexión para la **primera** descarga del modelo (≈23 MB). Después la inferencia es local."),
  VIN("La ficha describe el **modelo** de la pieza (especificaciones, compatibilidad), no la unidad física: dos unidades idénticas son indistinguibles por visión, y un inventario por número de serie se resolvería con un código QR, no con este sistema."),
  H2("1.6 Hipótesis de trabajo"),
  P("Se formularon **antes** de ver los resultados de prueba, para que la evaluación las contraste y no las acomode:"),
  NUM("**H1.** Con las mismas características DINOv2, el rechazo por similitud coseno logra menor tasa de aceptación falsa que el rechazo por probabilidad softmax, a igual tasa de aceptación de conocidas (mayor AUROC).", "numeros"),
  NUM("**H2.** Los errores del modelo principal se concentran en el par HDD 2.5\" ↔ HDD 3.5\" (diferencia de escala) más que en HDD 2.5\" ↔ SSD 2.5\" (diferencia de textura).", "numeros"),
  NUM("**H3.** CLIP zero-shot, sin fotos propias, distingue categorías generales (RAM frente a fuente) pero falla en el trío de discos, lo que justifica el dataset propio.", "numeros"),
];

// ------------------------------------------------------------------ 2
const cap2 = [
  H1("2. Marco teórico y estado del arte"),
  H2("2.1 Transferencia de aprendizaje"),
  P("Entrenar una red profunda desde cero requiere millones de imágenes etiquetadas; con 30 fotos por clase el modelo memorizaría el conjunto de entrenamiento. La **transferencia de aprendizaje** reutiliza una red preentrenada en un conjunto grande y adapta solo lo necesario. Yosinski et al. [5] mostraron que las primeras capas aprenden características generales (bordes, texturas) y las últimas, específicas de la tarea original. Hay dos formas de transferir: (a) **fine-tuning**, que reajusta los pesos con los datos nuevos, y (b) **extracción de características**, que congela la red y usa su salida como representación. Este proyecto usa (b) para el modelo principal y (a) para una línea base."),
  H2("2.2 Vision Transformer (ViT)"),
  P("El ViT [2] trata una imagen como una secuencia. La imagen de 224 × 224 píxeles se divide en parches de 14 × 14, que dan 16 × 16 = 256 parches. Cada parche se proyecta linealmente a un vector de dimensión *D* = 384 (en la variante ViT-S), se le suma una codificación de posición y se antepone un token aprendible **[CLS]**. La secuencia de 257 tokens pasa por 12 bloques de **auto-atención multi-cabeza** [4]:"),
  EQ("atencion"),
  P("donde *Q*, *K* y *V* son proyecciones lineales de los tokens y *d*ₖ es la dimensión por cabeza. A diferencia de la convolución, cuyo campo receptivo crece capa a capa, la atención relaciona **cualquier par de parches desde la primera capa**. Para este problema eso importa: comparar el tamaño del conector SATA con el ancho total del disco requiere relacionar regiones distantes de la imagen."),
  H2("2.3 Aprendizaje auto-supervisado: DINO y DINOv2"),
  P("DINO [3] entrena un ViT **sin etiquetas** por auto-destilación. Una red “estudiante” *s* recibe recortes locales y globales de una imagen y debe imitar la distribución de salida de una red “maestra” *t* que solo ve recortes globales. La maestra es un promedio móvil exponencial del estudiante:"),
  EQ("dino"),
  P("Para que ambas vistas produzcan la misma salida, la red tiene que codificar **qué objeto es**, de forma invariante al recorte, al color y a la escala. DINOv2 [1] escala la idea a 142 millones de imágenes curadas y destila un ViT-g de 1 100 millones de parámetros en modelos pequeños como el ViT-S/14 (21 M) que usamos. Sus autores muestran que sus características, usadas **sin fine-tuning**, rinden muy bien en clasificación por k vecinos más cercanos y en recuperación de imágenes. Ese es justo el uso de este proyecto."),
  P("**Representación usada.** Se evalúan dos variantes: el token [CLS] de la última capa (384-d) y la concatenación de [CLS] con el promedio de los 256 tokens de parche (768-d). La segunda es la representación del protocolo de evaluación lineal de DINOv2 y conserva más información local (texto de la etiqueta, conectores). Ambas se normalizan con norma L2."),
  H2("2.4 Clasificación softmax y su límite en conjunto abierto"),
  P("Un clasificador convencional produce *logits* *z*ₖ y los convierte en probabilidades con softmax, entrenando con entropía cruzada:"),
  EQ("softmax"),
  EQ("entropia"),
  P("El problema para R5 es estructural: la suma de las probabilidades es 1 **sobre las clases conocidas**, haya o no un objeto conocido en la foto. Softmax responde “¿cuál de estas K clases?”, no “¿es alguna de estas K clases?”. Nguyen et al. [8] mostraron que las redes asignan confianzas > 99 % a imágenes sin ningún objeto, y Guo et al. [9] que las redes modernas están mal calibradas, en general sobreconfiadas. La probabilidad máxima (*maximum softmax probability*, MSP) sirve como línea base de detección de fuera de distribución [7], pero no garantiza que un objeto ajeno reciba baja confianza. Este es el **reconocimiento de conjunto abierto** formalizado por Scheirer et al. [10]: en operación aparecen clases que no existían en el entrenamiento."),
  H2("2.5 Clasificación por similitud coseno, prototipos y k-NN"),
  P("Con embeddings normalizados, la similitud coseno se reduce a un producto punto:"),
  EQ("coseno"),
  P("Sea *f* el codificador DINOv2 y {(*x*ᵢ, *y*ᵢ)} la **galería** de fotos de entrenamiento. Para una consulta **q** = *f*(*x*) se definen dos puntajes por clase *c*. El de **prototipo** (como en las redes prototípicas [11]) compara con la media de la clase:"),
  EQ("proto"),
  P("El de **k vecinos** promedia las *k* mayores similitudes con elementos de la clase:"),
  EQ("knn"),
  P("y la decisión con rechazo es:"),
  EQ("decision"),
  P("La diferencia con softmax es geométrica. Una pieza conocida cae cerca de sus referencias en la hiperesfera unitaria, así que su puntaje es alto. Un objeto ajeno cae lejos de **todas** las referencias, así que su puntaje máximo es bajo. Nada obliga a que los puntajes sumen 1. Además, agregar una pieza nueva solo requiere agregar sus embeddings a la galería, sin reentrenar. El k-NN con *k* = 1 conserva la variabilidad intra-clase (distintos ángulos), y el prototipo la promedia y es más robusto a referencias atípicas. Cuál conviene es una cuestión empírica que se decide en validación (§5.3)."),
  H2("2.6 Umbral por tasa de aceptación falsa"),
  P("El umbral τ es un hiperparámetro y se elige con datos de validación, nunca de prueba. Sea 𝒩 el conjunto de imágenes de objetos ajenos en validación y α la tasa de aceptación falsa (FAR) tolerada. Se elige el menor umbral que la respeta:"),
  EQ("tau"),
  P("Elegir el **menor** τ admisible maximiza la aceptación de piezas conocidas sujeto a la restricción de seguridad. Con |𝒩| negativos la FAR solo puede tomar valores múltiplos de 1/|𝒩|: con 75 negativos la resolución es de 1.3 puntos porcentuales. Esta limitación se reporta en §8.3."),
  H2("2.7 Geometría de la cámara y el problema de la escala"),
  P("Según el modelo de cámara estenopeica [15], un objeto de tamaño real *S* a distancia *Z* de una cámara con distancia focal *f* ocupa en la imagen:"),
  EQ("proyeccion", 110),
  P("Una sola imagen **no permite recuperar S** sin conocer *Z*: un HDD de 3.5\" a 45 cm se ve del mismo tamaño que uno de 2.5\" a ≈31 cm. Tampoco ayuda la proporción, porque las caras grandes de ambos discos son casi semejantes (100 × 69.85 mm → 1.43; 147 × 101.6 mm → 1.45). Las pistas reales son **relativas**: el grosor respecto del ancho y el tamaño del conector SATA, que es idéntico en ambos discos y funciona como regla interna. De aquí salen dos decisiones de diseño: el protocolo fotografía los tres discos a las **mismas** distancias (§4.2) y el preprocesamiento recorta en lugar de estirar (§5.2)."),
  H2("2.8 Cuantización y despliegue en el navegador"),
  P("La cuantización int8 representa cada peso con un entero de 8 bits y un factor de escala [14]:"),
  EQ("cuantizacion"),
  P("La cuantización *dinámica* aplicada aquí cuantiza los pesos de las multiplicaciones matriciales fuera de línea y las activaciones en tiempo de ejecución. Reduce el modelo ≈4 veces (de 88 MB a 22 MB) y acelera la inferencia en CPU. El modelo se exporta a **ONNX** y se ejecuta con **ONNX Runtime Web** [21] sobre WebAssembly, que está disponible en todos los navegadores modernos de celular."),
  H2("2.9 Estado del arte y soluciones afines"),
  ...TABLA(["Trabajo / solución", "Enfoque", "Datos", "Rechazo de desconocidos", "Relación con este proyecto"], [
    ["GroZi-120 — Merler et al., 2007 [16]", "Histogramas de color, SIFT y Haar sobre productos de supermercado", "120 productos; entrenamiento con fotos web (in vitro) y prueba con video en tienda (in situ)", "No", "Mismo problema de fondo: reconocer con imágenes de referencia en condiciones distintas a las de prueba. Aquí se ataca con sesiones de captura separadas y características aprendidas."],
    ["RPC — Wei et al., 2019 [17]", "Detección multi-objeto para cobro automático (baselines con detectores CNN)", "200 productos, 83 739 imágenes; fotos individuales controladas + escenas de caja", "No (conjunto cerrado)", "Muestra la naturaleza de grano fino de los productos. Usa detección porque hay varios objetos por imagen; aquí hay uno, y la clasificación por recuperación basta."],
    ["Products-10K — Bai et al., 2020 [18]", "Clasificación de grano fino a nivel SKU con CNN y trucos de entrenamiento", "≈10 000 SKU de JD.com, fotos de tienda y de clientes", "No", "Confirma que productos “visualmente similares a simple vista” son el caso difícil. Este proyecto replica esa dificultad en pequeño con el trío de discos."],
    ["Google Lens [19]", "Búsqueda visual por embeddings contra un índice web masivo (servicio en la nube)", "Índice de escala web", "Implícito (muestra resultados similares, no una decisión)", "Solución comercial general. No da fichas técnicas curadas ni funciona sin conexión; aquí la inferencia es local y la respuesta es una ficha verificada o una abstención explícita."],
    ["Este proyecto", "Embeddings DINOv2 + k-NN coseno, umbral calibrado, ONNX int8 en el navegador", "5 piezas, fotos propias en 4 sesiones + negativos", "Sí, con FAR controlada", "—"],
  ], [17, 19, 19, 13, 32], "Comparación con trabajos y soluciones afines", { size: 16 }),
  P("La síntesis es que los trabajos de reconocimiento de productos abordan el problema como **conjunto cerrado** y con miles de imágenes. Lo que aporta este proyecto es combinar tres cosas: características auto-supervisadas que funcionan con pocas fotos, un **rechazo calibrado** de lo desconocido y la ejecución completa en el dispositivo."),
];

// ------------------------------------------------------------------ 3
const cap3 = [
  H1("3. Productos y base de características"),
  H2("3.1 Selección de las piezas"),
  P("Las cinco piezas se eligieron con tres criterios: (1) que existan físicamente y sean portables, para la demostración en vivo; (2) que la clase sea un **modelo** de pieza con ficha técnica propia; y (3) que haya **pares difíciles** a propósito. Si las cinco clases fueran fáciles de separar, la matriz de confusión no diría nada sobre el modelo."),
  ...TABLA(["Clase (id)", "Pieza", "Rol en el experimento"], [
    ["hdd25", "Disco duro 2.5\" (portátil)", "Trío: comparte textura con hdd35 y forma con ssd25"],
    ["hdd35", "Disco duro 3.5\" (escritorio)", "Trío: difiere de hdd25 solo en escala relativa y grosor"],
    ["ssd25", "SSD SATA 2.5\"", "Trío: misma silueta que hdd25, distinta textura y color"],
    ["ram_ddr3", "Memoria RAM DDR3", "Pieza plana y pequeña; ficha con la distinción DDR3/DDR3L"],
    ["psu", "Fuente de poder ATX", "Pieza voluminosa; ficha con precauciones eléctricas"],
  ], [16, 30, 54], "Piezas del catálogo"),
  H2("3.2 Diseño del trío de discos"),
  P("Las tres parejas del trío aíslan rasgos distintos, de modo que la matriz de confusión funciona como experimento controlado:"),
  ...TABLA(["Pareja", "Comparten", "Difieren en", "Qué pone a prueba"], [
    ["hdd25 ↔ hdd35", "textura, color, etiqueta, conector SATA", "escala relativa y grosor", "si el modelo infiere escala sin conocer la distancia"],
    ["hdd25 ↔ ssd25", "forma y contorno (mismo formato)", "textura y color", "si usa apariencia y no solo silueta"],
    ["hdd35 ↔ ssd25", "casi nada", "todo", "control: debería separarlos siempre"],
  ], [18, 28, 22, 32], "Diseño experimental del trío"),
  H2("3.3 Estructura de la ficha"),
  P("Cada ficha se guarda en `web/public/fichas.json` y se valida contra un **JSON Schema** formal (`docs/fichas.schema.json`, draft 2020-12). El esquema exige los campos de la Tabla 5 y que el identificador coincida con la carpeta de la clase en el dataset, lo que une la base de fichas con el modelo."),
  ...TABLA(["Campo", "Tipo", "Contenido"], [
    ["id", "texto (a-z, 0-9, _)", "Identificador de clase = carpeta del dataset"],
    ["nombre, categoria", "texto; enumeración", "Nombre legible; Almacenamiento / Memoria / Energía"],
    ["marca_modelo", "texto", "Tomado de la etiqueta física"],
    ["descripcion", "texto (≥ 20 caracteres)", "Qué es y para qué sirve"],
    ["especificaciones", "objeto clave→valor (≥ 3)", "Varía según el tipo: capacidad, interfaz, rpm, voltaje, potencia…"],
    ["compatibilidad", "texto", "Con qué equipos y conectores funciona"],
    ["instalacion", "lista (≥ 2 pasos)", "Procedimiento resumido"],
    ["precauciones", "lista (≥ 1)", "Riesgos para la pieza o para la persona"],
    ["como_distinguir", "lista de {id, pista} (opcional)", "Con qué pieza se confunde y la pista física para distinguirla"],
  ], [22, 26, 52], "Campos de la ficha (JSON Schema)"),
  P("El campo `como_distinguir` traslada el diseño experimental a la interfaz: cuando la app reconoce un HDD 2.5\", también indica cómo distinguirlo físicamente del 3.5\" y del SSD. Un extracto:"),
  ...CODIGO([
    "{",
    "  \"id\": \"hdd25\",",
    "  \"nombre\": \"Disco duro 2.5\\\" (portátil)\",",
    "  \"categoria\": \"Almacenamiento\",",
    "  \"especificaciones\": { \"formato\": \"2.5 pulgadas\", \"interfaz\": \"SATA\", \"alimentacion\": \"+5 V\", ... },",
    "  \"como_distinguir\": [",
    "    { \"id\": \"hdd35\", \"pista\": \"Más delgado; el conector SATA ocupa una fracción mayor del borde\" },",
    "    { \"id\": \"ssd25\", \"pista\": \"Metálico, más pesado, placa de circuito expuesta abajo\" } ]",
    "}",
  ]),
  P(""),
  P("La consistencia de la base se verifica con pruebas automáticas (`tests/test_fichas.py`): cumple el esquema, contiene exactamente las 5 clases del modelo y las referencias cruzadas existen. Marca, modelo y valores de etiqueta se completan a partir de las fotos de las etiquetas: " + C("confirmar que no quedan campos pendientes en fichas.json") + "."),
];

// ------------------------------------------------------------------ 4
const cap4 = [
  H1("4. Dataset de imágenes"),
  H2("4.1 Protocolo de captura"),
  P("Todas las imágenes son fotografías propias, tomadas con la aplicación de cámara del celular, sin zoom digital ni filtros. Una **sesión** es un bloque de fotos con un mismo fondo, iluminación y dispositivo. Las sesiones se diseñaron para que cada una aporte condiciones distintas:"),
  ...TABLA(["Sesión", "Fondo", "Iluminación", "Dispositivo", "Uso"], [
    ["S1", "mesa de madera", "natural (ventana)", C("modelo de celular"), "entrenamiento (galería)"],
    ["S2", "papel/tela blanca", "LED blanca de techo", C("modelo de celular"), "entrenamiento (galería)"],
    ["S3", "escritorio con objetos", "cálida/tenue (lámpara)", C("modelo de celular"), "validación (método y τ)"],
    ["S4", C("fondo nuevo"), "mixta", C("otro celular, si se usó"), "prueba (solo al final)"],
  ], [10, 22, 22, 22, 24], "Sesiones de captura"),
  H2("4.2 Variación dentro de cada sesión"),
  P("Para el **trío de discos** se usó una grilla fija de 3 distancias (20, 35 y 50 cm) × 4 ángulos (frontal con etiqueta, 45°, canto y reverso), más 3 fotos con oclusión parcial (la mano tapando ≈25 % de la pieza): 15 fotos por clase y sesión. Las distancias son **las mismas para los tres discos**. Si el disco de 3.5\" se fotografiara siempre más lejos para que entre en el cuadro, el tamaño en píxeles quedaría correlacionado con la clase y el modelo aprendería esa correlación espuria en lugar de la escala relativa (§2.7)."),
  P("Para la **RAM** y la **fuente**, cuyo tamaño impide usar las mismas distancias (la fuente no entra en el cuadro a 20 cm), se usó un encuadre relativo: la pieza ocupando ≈80 %, ≈50 % y ≈25 % del cuadro, con los mismos 4 ángulos y 3 oclusiones."),
  H2("4.3 Negativos"),
  P("Para calibrar y medir el rechazo se fotografiaron **objetos ajenos del mismo entorno**: " + C("lista de objetos: tarjeta, cables SATA, ventilador, pendrive, cargador…") + ". Se eligieron objetos del taller y no objetos cualquiera porque son los que más se parecen a las piezas del catálogo y hacen exigente la prueba de rechazo. Los negativos también se separan por sesión: los de S1–S3 calibran τ y los de S4 lo evalúan."),
  H2("4.4 División sin fuga de datos"),
  P("Dos fotos de la misma sesión, tomadas con segundos de diferencia, son casi idénticas. Con una división aleatoria, una quedaría en entrenamiento y su gemela en prueba, y la exactitud medida sería en realidad memoria, no generalización: es la **fuga de datos** descrita por Kaufman et al. [20]. Por eso la división es **por sesión** (S1–S2 entrenamiento, S3 validación, S4 prueba) y la hace el código a partir de la carpeta de cada foto, sin intervención manual."),
  P("Como control adicional, el notebook calcula un hash perceptual por diferencias (dHash, 64 bits) de cada imagen y busca pares de **conjuntos distintos** con distancia de Hamming ≤ 4. Un par así indicaría la misma foto copiada en dos sesiones. Las pruebas automáticas verifican que el detector encuentra una copia aunque haya sido reescalada y recomprimida. Resultado sobre el dataset real: " + C("N pares sospechosos (esperado: 0)") + "."),
  H2("4.5 Aumento de datos"),
  P("El aumento se aplica solo a la galería de entrenamiento y es una opción que se acepta o rechaza en validación (§5.3), no una decisión a priori. Se incluyen espejo horizontal, variación de brillo, contraste y saturación (±20–30 %) y rotación de ±15°, transformaciones que no cambian la identidad de la pieza. Se excluye **a propósito el zoom y el recorte aleatorio** (*RandomResizedCrop*), que es estándar en otros contextos: cambiaría la escala aparente y borraría justo la pista que separa el HDD 2.5\" del 3.5\"."),
  H2("4.6 Conteo por clase"),
  ...TABLA(["Clase", "S1", "S2", "S3", "S4", "Total"], [
    ["hdd25", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["hdd35", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["ssd25", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["ram_ddr3", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["psu", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["negativos", c("n"), c("n"), c("n"), c("n"), c("n")],
    ["**Total**", c("n"), c("n"), c("n"), c("n"), c("n")],
  ], [22, 13, 13, 13, 13, 26], "Imágenes por clase y sesión (salidas/conteo_por_clase.csv). Plan: 15 por clase y sesión, 25 negativos por sesión"),
];

// ------------------------------------------------------------------ 5
const cap5 = [
  H1("5. Modelo de reconocimiento"),
  H2("5.1 Arquitectura elegida frente a alternativas"),
  ...TABLA(["Enfoque", "Ventajas", "Desventajas para este problema", "Uso"], [
    ["**DINOv2 ViT-S/14 + k-NN/prototipo coseno**", "Sin entrenamiento del backbone; funciona con pocas fotos; rechazo geométrico; agregar piezas sin reentrenar; 22 MB en int8", "Inferencia más pesada que una CNN móvil; depende de la calidad de la galería", "**Principal**"],
    ["CNN con fine-tuning (MobileNetV3-Large) [13]", "Liviana y rápida; estándar de transfer learning", "Con 30 fotos por clase tiende a sobreajustar; rechazo solo por softmax (§2.4); reentrenar para cada pieza nueva", "Línea base"],
    ["Sonda lineal softmax sobre DINOv2", "Mismas características que el principal", "Rechazo por softmax", "Línea base (aísla coseno vs. softmax)"],
    ["CLIP zero-shot [12]", "No requiere fotos propias, solo texto", "Descripciones genéricas; no distingue modelos de grano fino", "Línea base (mide el aporte del dataset)"],
    ["Detección (YOLO)", "Localiza varios objetos", "Requiere anotar cajas; innecesario con una pieza por foto", "Descartado"],
  ], [24, 27, 33, 16], "Alternativas consideradas"),
  P("Se eligió DINOv2 + coseno porque es el único enfoque que cumple a la vez cuatro condiciones: funciona con decenas de fotos, tiene un mecanismo de rechazo con fundamento geométrico, admite piezas nuevas sin reentrenar y cabe en un teléfono. La elección no se da por buena a priori: las tres líneas base existen para refutarla si los datos lo indican."),
  H2("5.2 Preprocesamiento"),
  P("El preprocesamiento es un **contrato** que Python (`vpc/preproceso.py`) y JavaScript (`web/src/preproceso.js`) cumplen de forma idéntica:"),
  NUM("Decodificar respetando la orientación EXIF y convertir a sRGB (las fotos de iPhone vienen en Display P3).", "numeros2"),
  NUM("Recortar el **cuadrado central**: lado = min(*w*, *h*), con origen en ⌊(*w* − lado)/2⌋, ⌊(*h* − lado)/2⌋.", "numeros2"),
  NUM("Redimensionar a 224 × 224 con filtro **BOX** (promedio de área), que equivale a un antialiasing exacto al reducir una foto de 12 MP.", "numeros2"),
  NUM("Normalizar con la media (0.485, 0.456, 0.406) y la desviación (0.229, 0.224, 0.225) de ImageNet [6], con las que se entrenó DINOv2.", "numeros2"),
  P("Se recorta en lugar de estirar la imagen a 224 × 224 porque estirar deforma la proporción de la pieza, que es una de las pistas del trío. El tamaño 224 es múltiplo de los parches de 14 px (16 × 16 parches)."),
  H2("5.3 Selección del método en validación"),
  P("Como DINOv2 no se reentrena, el “ajuste” del modelo principal consiste en elegir sus hiperparámetros. Se evaluaron 16 combinaciones en la sesión de validación S3: variante de embedding (CLS o CLS+promedio) × método (prototipo, 1-NN, 3-NN, 5-NN) × aumento de galería (sí/no). Para cada una se calibró τ con los negativos de validación y se midió el **F1 macro de conjunto abierto** (5 clases + “desconocido”); en caso de empate decide el AUROC. Se usa este criterio, y no la exactitud, porque mide a la vez acertar con las conocidas y rechazar lo ajeno, que es lo que importa en operación."),
  P("**Configuración elegida:** " + C("variante, método, k, aumento — ver salidas/seleccion_validacion.csv") + ". F1 abierto en validación: " + c("x.xx") + "; AUROC: " + c("x.xx") + ". " + C("Insertar figura seleccion_validacion.png y comentar: ¿qué variante y método ganaron y por qué? ¿ayudó el aumento?")),
  H2("5.4 Líneas base y su entrenamiento"),
  ...TABLA(["Modelo", "Hiperparámetros"], [
    ["Sonda lineal softmax", "Capa lineal D→5, entropía cruzada, Adam (lr 10⁻², weight decay 10⁻⁴), lote completo, hasta 300 épocas con parada temprana por pérdida de validación (paciencia 30)"],
    ["MobileNetV3-Large", "Preentrenada en ImageNet; fine-tuning completo; AdamW (lr 3·10⁻⁴, wd 10⁻⁴), programación coseno, 15 épocas, lote 32; aumentos: espejo, rotación ±15°, color (sin zoom); se conserva la época con mejor exactitud de validación"],
    ["CLIP ViT-B/32 zero-shot", "Dos descripciones en inglés por clase (p. ej. “a photo of a 2.5 inch laptop hard disk drive”), promediadas y normalizadas; sin fotos propias"],
  ], [24, 76], "Configuración de las líneas base"),
  P(C("Insertar figuras curvas_mobilenet.png y curvas_sonda.png (pérdida y exactitud por época) y comentar si hay sobreajuste: ¿la exactitud de entrenamiento llega a 1.0 mientras la de validación se estanca?")),
  P("Las tres líneas base usan como confianza la probabilidad máxima (MSP), y su umbral se calibra con exactamente el mismo procedimiento y los mismos negativos que el modelo principal. Así la comparación es justa."),
  H2("5.5 Umbral de confianza"),
  P("τ se calcula con la Ecuación (9) sobre los puntajes de los negativos de validación, con α = 0.05. El código trabaja en float32, la precisión de los puntajes. Durante el desarrollo se detectó que calcular τ en float64 y compararlo luego contra puntajes float32 lo redondeaba de vuelta al valor de un negativo, que quedaba aceptado: la FAR observada era 6 % en vez de ≤ 5 %. Se corrigió y se cubrió con pruebas automáticas. Valor obtenido: **τ = " + C("0.xxxx") + "**, con aceptación de conocidas en validación de " + C("xx %") + " y FAR de " + c("x %") + "."),
  P(C("Insertar figura rechazo_validacion.png: histogramas de puntaje (conocidas vs. ajenos) con τ marcado y curva ROC con el punto de operación.")),
  H2("5.6 Optimización para el despliegue"),
  VIN("**Posiciones fijas para 224 px.** DINOv2 se entrenó a 518 px (37 × 37 parches) e interpola sus codificaciones de posición con bicúbica en cada llamada. Al exportar, eso agregaba un `Resize` cúbico al grafo ONNX. Las posiciones se interpolan una sola vez y se guardan como constante; una prueba automática verifica que los tokens resultantes coinciden con los originales (tolerancia 10⁻⁴)."),
  VIN("**Exportación a ONNX** (opset 17), en un archivo único sin pesos externos, para servirlo como archivo estático."),
  VIN("**Cuantización dinámica int8** de los pesos: " + C("xx MB") + " (fp32) → " + C("xx MB") + " (int8). Se adopta int8 solo si el coseno mínimo entre embeddings fp32 e int8 en validación es ≥ 0.99; resultado: " + C("coseno mínimo x.xxxx") + "."),
  VIN("**Recalibración con el modelo desplegado.** Galería, τ y todas las métricas de prueba se recalculan con el mismo archivo ONNX que corre en la app, no con el modelo de PyTorch. Lo reportado es lo que el usuario recibe."),
];

// ------------------------------------------------------------------ 6
const cap6 = [
  H1("6. Desarrollo de la aplicación"),
  H2("6.1 Arquitectura"),
  P("La aplicación tiene tres partes (Figura 1): el **cliente**, que hace toda la inferencia en el navegador del teléfono; un **servidor estático** (Vercel) que solo entrega archivos; y el **entrenamiento fuera de línea** en Google Colab, que al terminar publica el modelo en el repositorio y dispara un nuevo despliegue."),
  ...IMG("arquitectura.png", 624, "Arquitectura cliente – modelo – base de datos"),
  P("Hacer la inferencia en el cliente tiene tres ventajas: la foto **nunca sale del teléfono** (privacidad), no hay servidor de inferencia que mantener ni pagar, y la demostración no depende de la red después de la primera carga. El costo es la descarga inicial de ≈23 MB, que el navegador guarda en caché."),
  P("**Tecnologías:** Vite 8 (empaquetado), ONNX Runtime Web 1.31 con backend WebAssembly (multihilo cuando el sitio está aislado con las cabeceras COOP/COEP, configuradas en `vercel.json`) y JavaScript sin framework, para minimizar el peso."),
  H2("6.2 Flujo y pantallas"),
  ...FILA_IMG([["app_camara.png", "a) Captura"], ["app_resultado.png", "b) Ficha y confianza"], ["app_no.png", "c) No reconocido"]], "Pantallas de la aplicación " + C("reemplazar por capturas con el modelo entrenado")),
  P("**a) Captura.** El visor es cuadrado y, con `object-fit: cover`, muestra exactamente el recorte central que analiza el modelo: lo que el usuario encuadra es lo que se clasifica. Hay tres formas de entrada: captura desde la vista previa en vivo, la cámara nativa del teléfono (mayor resolución) o subir una imagen."),
  P("**b) Resultado.** Se muestran el recorte analizado, el nombre de la pieza, la **confianza** (similitud coseno) con una barra que marca el umbral τ, el segundo candidato con su margen (útil para ver la ambigüedad dentro del trío), el tiempo de respuesta y la ficha completa."),
  P("**c) No reconocido.** Si la similitud máxima es menor que τ, la app no muestra ninguna ficha. Explica el motivo con el valor y el umbral y sugiere cómo mejorar la foto. Los botones “Escanear otro producto” e “Intentar con otra foto” limpian el resultado y vuelven a la cámara."),
  H2("6.3 Cumplimiento de requisitos"),
  ...TABLA(["Req.", "Condición", "Implementación", "Verificación"], [
    ["R1", "≥ 5 productos de un entorno", "5 piezas de un taller de soporte", "fichas.json + tests"],
    ["R2", "Foto con la cámara (o subir)", "getUserMedia en vivo, input con capture=environment, subir archivo", "Prueba E2E con cámara simulada"],
    ["R3", "Modelo de visión", "DINOv2 ViT-S/14 + k-NN/prototipo coseno (ONNX int8)", "§5, §7"],
    ["R4", "Ficha con ≥ 3 campos", "8 campos + especificaciones (≥ 3) validados con JSON Schema", "tests/test_fichas.py"],
    ["R5", "Confianza y “no reconocido” bajo el umbral", "Similitud coseno visible con τ; abstención si s < τ", "Prueba E2E con objeto ajeno"],
    ["R6", "Botón de retorno", "“Escanear otro producto” limpia la ficha y vuelve a la cámara", "Prueba E2E verifica ficha vacía"],
    ["R7", "Dataset propio, ≥ 30 por producto, prueba separada", "4 sesiones propias, split por sesión, detector de fuga", "§4"],
  ], [8, 26, 40, 26], "Cumplimiento de R1–R7"),
  H2("6.4 Fidelidad del preprocesamiento entre Python y el navegador"),
  P("Este es el punto donde un sistema así suele fallar sin que nadie lo note. Si el navegador redimensiona la imagen de forma distinta a Python, los embeddings se desplazan, el umbral τ calibrado deja de valer y la app empieza a rechazar piezas conocidas (o a aceptar ajenas) sin dar ningún error. Por eso `preproceso.js` reimplementa el algoritmo de remuestreo de Pillow (`Resample.c`): coeficientes en punto fijo de 22 bits, pase horizontal primero con resultado intermedio redondeado a 8 bits, y luego el vertical."),
  ...TABLA(["Verificación", "Resultado"], [
    ["Recorte + BOX en JS (ejecutado en Node) vs. Pillow, 7 tamaños: 4032×3024, 3024×4032, 1920×1080, 1001×777, 225×300, 150×120 (ampliación) y 224×224", "**Diferencia máxima 0 en todos los píxeles** (idéntico bit a bit)"],
    ["Embedding de punta a punta en Chrome (decodificación JPEG del navegador + ONNX Runtime Web int8) vs. Python (Pillow + ONNX Runtime CPU), con un ViT-S/14 de arquitectura real", "Coseno 0.99989 (modelo de prueba); con el modelo entrenado: " + C("x.xxxxx")],
  ], [62, 38], "Verificación de paridad"),
  P("La aplicación incluye un **modo de diagnóstico** (`?diag=1`) que repite la prueba de paridad en el dispositivo del usuario con una imagen de referencia y mide la latencia (20 inferencias tras 3 de calentamiento). Así la latencia de OE4 se mide en el teléfono real y no en una computadora."),
  H2("6.5 Organización del código y pruebas"),
  P("El repositorio separa el paquete de Python (`vpc/`, 11 módulos), el notebook de Colab que lo orquesta, la aplicación web (`web/`) y la documentación (`docs/`). Hay 53 pruebas automáticas (pytest) que cubren el inventario y la detección de fuga, el preprocesamiento (incluida la orientación EXIF), la galería y el umbral, la exportación a ONNX con la arquitectura real, las líneas base, las figuras y la paridad JS↔Python. Además hay una prueba de punta a punta del notebook con datos sintéticos y otra de la app en Chrome sin interfaz gráfica (Playwright), que recorre captura → ficha → retorno → rechazo. El historial de commits documenta cada componente por separado."),
];

// ------------------------------------------------------------------ 7
const cap7 = [
  H1("7. Evaluación experimental"),
  H2("7.1 Protocolo y métricas"),
  P("Toda la evaluación final usa **solo la sesión S4**, que no se miró durante el desarrollo: ni la selección del método ni el umbral usaron sus fotos. Se reportan dos familias de métricas:"),
  VIN("**Conjunto cerrado** (solo las 5 piezas, sin rechazo): exactitud, F1 macro y matriz de confusión 5 × 5. Miden la capacidad de discriminar entre piezas conocidas."),
  VIN("**Conjunto abierto** (piezas + negativos, con τ): fracción de conocidas aceptadas y correctas, fracción de conocidas rechazadas, FAR sobre negativos, F1 macro de 6 clases y matriz 6 × 6. Miden el comportamiento real de la app."),
  EQ("f1"),
  EQ("far"),
  P("Se usa el F1 *macro* (promedio sin ponderar entre clases) para que una clase difícil, como el HDD 3.5\", no quede oculta detrás de las fáciles. El AUROC entre puntajes de conocidas y de negativos resume la capacidad de rechazo sin depender del umbral elegido."),
  H2("7.2 Resultados principales"),
  ...TABLA(["Modelo", "Exactitud", "F1 macro", "Aceptadas correctas", "FAR", "F1 abierto", "AUROC"], [
    ["DINOv2 + coseno (desplegado, int8)", c("x.xx"), c("x.xx"), c("x.xx"), c("x %"), c("x.xx"), c("x.xx")],
    ["DINOv2 + sonda softmax", c("x.xx"), c("x.xx"), c("x.xx"), c("x %"), c("x.xx"), c("x.xx")],
    ["MobileNetV3 fine-tuning", c("x.xx"), c("x.xx"), c("x.xx"), c("x %"), c("x.xx"), c("x.xx")],
    ["CLIP zero-shot", c("x.xx"), c("x.xx"), c("x.xx"), c("x %"), c("x.xx"), c("x.xx")],
  ], [30, 11, 11, 13, 10, 12, 13], "Comparación en la sesión de prueba S4 (salidas/comparacion_prueba.csv)", { size: 16 }),
  P(C("Interpretar: ¿el modelo principal cumple OE2 (≥ 0.90)? ¿Cuál es la diferencia con cada línea base y qué la explica?")),
  H2("7.3 Matrices de confusión"),
  P(C("Insertar confusion_cerrado_principal.png y confusion_abierto_principal.png (y, como contraste, confusion_cerrado_clip.png). Describir dónde están los errores fuera de la diagonal.")),
  H2("7.4 Rechazo de objetos ajenos"),
  P(C("Insertar rechazo_prueba.png. Reportar: FAR en S4 = x % (meta ≤ 5 %), conocidas aceptadas = x % (meta ≥ 90 %). Contrastar H1: comparar el AUROC del modelo coseno con el de la sonda softmax, que usa las mismas características.")),
  P("Nota sobre la resolución: con " + c("n") + " negativos en S4, cada objeto ajeno aceptado equivale a " + C("100/n") + " puntos porcentuales de FAR. Una diferencia de un solo negativo entre validación y prueba no es significativa."),
  H2("7.5 Análisis del trío de discos"),
  ...TABLA(["Pareja (confusiones en ambos sentidos)", "Principal", "Sonda softmax", "MobileNetV3", "CLIP"], [
    ["hdd25 ↔ hdd35 (escala)", c("n"), c("n"), c("n"), c("n")],
    ["hdd25 ↔ ssd25 (forma igual, textura distinta)", c("n"), c("n"), c("n"), c("n")],
    ["hdd35 ↔ ssd25 (control)", c("n"), c("n"), c("n"), c("n")],
  ], [40, 15, 15, 15, 15], "Confusiones dentro del trío en S4"),
  P(C("Contrastar H2 (¿los errores se concentran en el par de escala?) y H3 (¿CLIP falla en el trío pero no entre categorías?).")),
  H2("7.6 Robustez"),
  P("Además de las condiciones reales de S4, se aplicaron perturbaciones controladas a sus fotos para aislar cada factor: oscurecimiento al 40 %, sobreexposición al 160 %, desenfoque gaussiano, rotación de 30°, oclusión del 30 % y ruido (σ = 20)."),
  ...TABLA(["Condición", "DINOv2 + coseno", "MobileNetV3"], [
    ["original", c("x.xx"), c("x.xx")], ["oscura (40 %)", c("x.xx"), c("x.xx")], ["sobreexpuesta (160 %)", c("x.xx"), c("x.xx")],
    ["desenfoque", c("x.xx"), c("x.xx")], ["rotación 30°", c("x.xx"), c("x.xx")], ["oclusión 30 %", c("x.xx"), c("x.xx")], ["ruido σ = 20", c("x.xx"), c("x.xx")],
  ], [40, 30, 30], "Fracción de conocidas aceptadas y correctas bajo perturbaciones (S4)"),
  P(C("Insertar robustez.png y comentar qué perturbación degrada más y por qué; por ejemplo, la oclusión puede tapar el conector SATA, que es la referencia de escala.")),
  H2("7.7 Latencia"),
  ...TABLA(["Entorno", "Modelo", "Media", "Mediana", "p95"], [
    ["Teléfono 1: " + C("modelo, navegador"), "DINOv2 int8 (WASM)", c("ms"), c("ms"), c("ms")],
    ["Teléfono 2: " + C("modelo, navegador"), "DINOv2 int8 (WASM)", c("ms"), c("ms"), c("ms")],
    ["Colab CPU", "DINOv2 ONNX fp32", c("ms"), c("ms"), c("ms")],
    ["Colab CPU", "DINOv2 ONNX int8", c("ms"), c("ms"), c("ms")],
    ["Colab CPU", "MobileNetV3 PyTorch", c("ms"), c("ms"), c("ms")],
    ["Referencia: Chrome sin interfaz, 2 núcleos (desarrollo)", "ViT-S/14 int8 (WASM)", "175 ms", "156 ms", "290 ms"],
  ], [36, 24, 13, 13, 14], "Latencia de inferencia (sin contar la carga inicial del modelo)"),
  P("El preprocesamiento en JavaScript (recorte + BOX de una foto) tarda ≈4 ms y la búsqueda en la galería menos de 1 ms, así que la latencia total la domina la inferencia del ViT. " + C("Concluir sobre OE4 (< 2 s).")),
  H2("7.8 Análisis de errores"),
  P(C("Insertar errores_prueba.png y falsos_aceptados.png. Para cada error responder: ¿qué condición lo explica (distancia, ángulo de canto, reflejo, oclusión)? ¿El segundo candidato era el correcto? ¿Qué foto adicional en la galería lo habría evitado?")),
];

// ------------------------------------------------------------------ 8
const cap8 = [
  H1("8. Discusión y conclusiones"),
  H2("8.1 Conclusiones por objetivo"),
  ...TABLA(["Objetivo", "Resultado", "¿Cumplido?"], [
    ["OE1. Dataset propio sin fuga", C("n imágenes, ≥ 30 de entrenamiento por clase, 0 duplicados"), C("sí/no")],
    ["OE2. Exactitud y F1 ≥ 0.90 en S4", C("x.xx / x.xx"), C("sí/no")],
    ["OE3. FAR ≤ 5 % con aceptación ≥ 90 %", C("x % / x %"), C("sí/no")],
    ["OE4. Latencia < 2 s en el teléfono", C("xxx ms"), C("sí/no")],
    ["OE5. Trío y líneas base analizados", C("resumen"), C("sí/no")],
  ], [34, 48, 18], "Cumplimiento de objetivos"),
  H2("8.2 Contraste de hipótesis"),
  P(C("H1, H2, H3: confirmada / refutada, con el número que lo sustenta. Si una hipótesis se refuta, decirlo explícitamente; es un resultado válido.")),
  H2("8.3 Limitaciones"),
  VIN("**Un ejemplar por clase.** El modelo reconoce *ese* HDD 2.5\", no cualquier HDD 2.5\". Otro de distinta marca o color puede quedar por debajo de τ y ser rechazado. El rechazo protege contra la ficha equivocada, pero el alcance real es de reconocimiento de instancia."),
  VIN("**Sesiones en un mismo día.** Las sesiones difieren en fondo, luz y dispositivo, pero no en fecha. No se mide el efecto del desgaste o de cambios en el entorno a largo plazo."),
  VIN("**Pocos negativos.** Con ≈25 negativos de prueba, la FAR tiene una resolución de ≈4 puntos porcentuales y un intervalo de confianza amplio. Además, los negativos son objetos del mismo taller: el rechazo de objetos muy distintos (una taza, una persona) no se evaluó por separado, aunque se espera que sea más fácil."),
  VIN("**Una pieza por foto, centrada.** Con dos piezas en el cuadro la app clasifica la composición completa."),
  VIN("**Imágenes de más de 16.7 MP.** En ese caso el navegador debe reducirlas antes (límite de canvas en iOS) y se pierde la igualdad bit a bit con Python. Afecta a fotos de 24–48 MP y el modo diagnóstico lo permite detectar."),
  VIN("La confianza mostrada es una **similitud coseno**, no una probabilidad calibrada: 0.80 no significa “80 % de probabilidad de acierto”. La interfaz la etiqueta como similitud y muestra τ como referencia."),
  H2("8.4 Trabajo futuro"),
  NUM("Agregar 2–3 ejemplares por clase (distintas marcas) para pasar de reconocimiento de instancia a reconocimiento de modelo, y medir cuánto baja la similitud entre ejemplares.", "numeros3"),
  NUM("Detección previa con un detector liviano para admitir varias piezas por foto.", "numeros3"),
  NUM("Lectura de la etiqueta con OCR para completar marca y capacidad automáticamente y desambiguar el par DDR3/DDR3L, que la visión global no resuelve.", "numeros3"),
  NUM("Calibrar la similitud a una probabilidad (por ejemplo, regresión isotónica sobre validación) para mostrar una confianza interpretable.", "numeros3"),
  NUM("Agregar piezas desde la propia app: tomar 20 fotos y sumar sus embeddings a la galería sin reentrenar, que es la ventaja estructural del enfoque.", "numeros3"),
];

// ------------------------------------------------------------------ 9
const cap9 = [
  H1("9. Reproducibilidad, ética y licencias"),
  H2("9.1 Reproducibilidad"),
  P("El repositorio **github.com/OjedaErwin123/Final_Vision** contiene todo lo necesario para reproducir el trabajo. El README tiene las instrucciones paso a paso: fotos en Drive → notebook en Colab (un solo “Ejecutar todas”, semilla fija 42) → despliegue en Vercel con raíz `web/` → verificación en el teléfono con `?diag=1`. El notebook guarda todas las métricas en `resultados.json` y las figuras en `resultados/figuras/`, y publica el modelo (`encoder.onnx`), la galería y el umbral en `web/public/modelo/`. Las dependencias están en `requirements.txt` y `web/package.json`. El notebook puede ejecutarse completo con datos sintéticos (`VPC_MODO_PRUEBA=1`) para verificar el código sin las fotos."),
  H2("9.2 Privacidad"),
  VIN("Las fotos del dataset no muestran rostros ni pantallas con datos personales; pueden aparecer manos (fotos con oclusión), sin rasgos identificables."),
  VIN("Las fotos **no se publican** en el repositorio. Solo se publican sus embeddings (vectores de 384 o 768 números), de los que no se puede reconstruir la imagen original con fidelidad."),
  VIN("La aplicación procesa la imagen **en el dispositivo**: la foto no se envía a ningún servidor ni se guarda. El servidor solo entrega archivos estáticos."),
  H2("9.3 Licencias de terceros"),
  ...TABLA(["Componente", "Licencia", "Uso"], [
    ["DINOv2 (Meta AI) — código y pesos", "Apache 2.0", "Codificador principal"],
    ["CLIP (OpenAI)", "MIT", "Línea base zero-shot"],
    ["MobileNetV3 / torchvision", "BSD-3-Clause", "Línea base"],
    ["Hugging Face Transformers", "Apache 2.0", "Carga de modelos"],
    ["ONNX Runtime / ONNX Runtime Web", "MIT", "Exportación e inferencia"],
    ["Vite", "MIT", "Empaquetado de la app"],
  ], [40, 20, 40], "Licencias"),
  P("Todas permiten el uso académico y la redistribución con atribución. El uso de herramientas de IA generativa como apoyo en la programación y la redacción se declara aquí; las decisiones de diseño, la captura de datos, la ejecución de los experimentos y la interpretación de los resultados son responsabilidad del autor. " + C("Ajustar esta declaración a la política de la materia.")),
];

// ------------------------------------------------------------------ referencias
const refs = [
  "M. Oquab et al., “DINOv2: Learning robust visual features without supervision,” *Transactions on Machine Learning Research*, 2024. arXiv:2304.07193.",
  "A. Dosovitskiy et al., “An image is worth 16x16 words: Transformers for image recognition at scale,” in *Proc. ICLR*, 2021.",
  "M. Caron et al., “Emerging properties in self-supervised vision transformers,” in *Proc. IEEE/CVF ICCV*, 2021, pp. 9650–9660.",
  "A. Vaswani et al., “Attention is all you need,” in *Advances in Neural Information Processing Systems 30*, 2017.",
  "J. Yosinski, J. Clune, Y. Bengio y H. Lipson, “How transferable are features in deep neural networks?,” in *Advances in Neural Information Processing Systems 27*, 2014.",
  "J. Deng, W. Dong, R. Socher, L.-J. Li, K. Li y L. Fei-Fei, “ImageNet: A large-scale hierarchical image database,” in *Proc. IEEE CVPR*, 2009, pp. 248–255.",
  "D. Hendrycks y K. Gimpel, “A baseline for detecting misclassified and out-of-distribution examples in neural networks,” in *Proc. ICLR*, 2017.",
  "A. Nguyen, J. Yosinski y J. Clune, “Deep neural networks are easily fooled: High confidence predictions for unrecognizable images,” in *Proc. IEEE CVPR*, 2015, pp. 427–436.",
  "C. Guo, G. Pleiss, Y. Sun y K. Q. Weinberger, “On calibration of modern neural networks,” in *Proc. ICML*, 2017, pp. 1321–1330.",
  "W. J. Scheirer, A. de Rezende Rocha, A. Sapkota y T. E. Boult, “Toward open set recognition,” *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 35, no. 7, pp. 1757–1772, 2013.",
  "J. Snell, K. Swersky y R. Zemel, “Prototypical networks for few-shot learning,” in *Advances in Neural Information Processing Systems 30*, 2017.",
  "A. Radford et al., “Learning transferable visual models from natural language supervision,” in *Proc. ICML*, 2021, pp. 8748–8763.",
  "A. Howard et al., “Searching for MobileNetV3,” in *Proc. IEEE/CVF ICCV*, 2019, pp. 1314–1324.",
  "B. Jacob et al., “Quantization and training of neural networks for efficient integer-arithmetic-only inference,” in *Proc. IEEE CVPR*, 2018, pp. 2704–2713.",
  "R. Hartley y A. Zisserman, *Multiple View Geometry in Computer Vision*, 2.ª ed. Cambridge University Press, 2004.",
  "M. Merler, C. Galleguillos y S. Belongie, “Recognizing groceries in situ using in vitro training data,” in *Proc. IEEE CVPR Workshops (SLAM)*, 2007.",
  "X.-S. Wei, Q. Cui, L. Yang, P. Wang y L. Liu, “RPC: A large-scale retail product checkout dataset,” arXiv:1901.07249, 2019. Versión extendida en *Science China Information Sciences*, vol. 65, no. 9, 2022.",
  "Y. Bai, Y. Chen, W. Yu, L. Wang y W. Zhang, “Products-10K: A large-scale product recognition dataset,” arXiv:2008.10545, 2020.",
  "Google, “Google Lens.” [En línea]. Disponible: https://lens.google/ (consultado: dic. 2026).",
  "S. Kaufman, S. Rosset, C. Perlich y O. Stitelman, “Leakage in data mining: Formulation, detection, and avoidance,” *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 4, 2012.",
  "ONNX Runtime developers, “ONNX Runtime.” [En línea]. Disponible: https://onnxruntime.ai (consultado: dic. 2026).",
];
const referencias = [
  H1("Referencias"),
  ...refs.map((r, i) => new d.Paragraph({ children: [new d.TextRun({ text: `[${i + 1}]\t` }), ...L.runs(r)], tabStops: [{ type: d.TabStopType.LEFT, position: 600 }], indent: { left: 600, hanging: 600 }, spacing: { after: 80 }, alignment: d.AlignmentType.LEFT })),
];

const anexo = [
  H1("Anexo A. Archivos generados por el notebook"),
  ...TABLA(["Archivo (salidas/ en Drive; resultados/ en el repo)", "Contenido", "Sección"], [
    ["conteo_por_clase.csv", "Tabla de conteo por clase y sesión", "§4.6"],
    ["seleccion_validacion.csv, figuras/seleccion_validacion.png", "16 configuraciones evaluadas en S3", "§5.3"],
    ["figuras/curvas_mobilenet.png, curvas_sonda.png", "Pérdida y exactitud por época", "§5.4"],
    ["figuras/rechazo_validacion.png, rechazo_prueba.png", "Histogramas de puntaje con τ y curvas ROC", "§5.5, §7.4"],
    ["comparacion_prueba.csv", "Tabla comparativa en S4", "§7.2"],
    ["figuras/confusion_*.png", "Matrices de confusión", "§7.3"],
    ["figuras/robustez.png", "Perturbaciones", "§7.6"],
    ["figuras/errores_prueba.png, falsos_aceptados.png", "Galerías de errores", "§7.8"],
    ["resultados.json, resumen.md", "Todos los números del informe", "§5–§8"],
    ["web_modelo/ → web/public/modelo/", "encoder.onnx, galeria.bin/json, paridad.jpg/json", "§5.6, §6"],
  ], [42, 40, 18], "Dónde está cada resultado"),
];

// ------------------------------------------------------------------ documento
const doc = new d.Document({
  creator: "Erwin Alejandro Ojeda Justiniano",
  title: "Informe técnico — Reconocimiento visual de piezas de computadora",
  styles: L.estilos(276),
  numbering: L.numeracion,
  features: { updateFields: true },
  sections: [
    { properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children: caratula },
    {
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      footers: { default: L.pie("Proyecto Integrador · Visión por Computadora · UCB") },
      children: [...resumen, ...cap1, ...cap2, ...cap3, ...cap4, ...cap5, ...cap6, ...cap7, ...cap8, ...cap9, ...referencias, ...anexo],
    },
  ],
});
d.Packer.toBuffer(doc).then((b) => {
  fs.writeFileSync(process.argv[2] || "Informe_tecnico.docx", b);
  console.log("ok");
});
