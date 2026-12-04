# Protocolo de captura del dataset

Este documento define cómo se toman las fotos. Es parte de la metodología (criterio C4): cada decisión responde a un riesgo concreto de **fuga de datos** o de **correlación espuria**.

## 1. Clases y negativos

| Carpeta | Pieza | Nota |
|---|---|---|
| `hdd25` | Disco duro 2.5" (portátil) | trío de discos |
| `hdd35` | Disco duro 3.5" (escritorio) | trío de discos |
| `ssd25` | SSD 2.5" | trío de discos |
| `ram_ddr3` | Memoria RAM DDR3 | |
| `psu` | Fuente de poder ATX | |
| `negativos` | Cualquier objeto **que no sea** una de las 5 piezas | tarjeta, cables SATA y de poder, ventilador, cooler, pendrive, cargador, mouse, etc. |

Los negativos sirven para calibrar y medir el rechazo ("producto no reconocido"). Conviene que sean **objetos del mismo entorno** (otras piezas de computadora), porque son los que más se parecen a las clases y hacen exigente la prueba.

## 2. Sesiones

Una sesión es un bloque de fotos con **un mismo fondo, luz y celular**. El conjunto de entrenamiento, el de validación y el de prueba se separan **por sesión**, nunca al azar: dos fotos de la misma sesión son casi gemelas, y si una cae en entrenamiento y otra en prueba la exactitud sale inflada.

| Sesión | Momento | Fondo | Luz | Celular | Uso |
|---|---|---|---|---|---|
| **S1** | mañana | mesa de madera | natural, cerca de una ventana | principal | entrenamiento (galería) |
| **S2** | mediodía o tarde | papel o tela blanca | LED blanca del techo | principal | entrenamiento (galería) |
| **S3** | tarde o noche | escritorio con objetos alrededor | cálida o tenue (lámpara) | principal | **validación**: aquí se elige el método y se calibra el umbral τ |
| **S4** | noche, **otro ambiente** | un fondo que no se usó antes (piso, sofá, cuaderno) | mixta | **otro celular** si es posible | **prueba**: no se mira hasta el final |

La S4 debe tener al menos una condición que no aparezca en S1–S3. Así la prueba mide generalización a condiciones nuevas, que es lo que ocurre en la demo en vivo.

## 3. Fotos por clase y sesión (≈15)

En cada sesión, para cada pieza:

**Trío de discos (`hdd25`, `hdd35`, `ssd25`): distancias fijas e iguales para los tres**

| Distancia | Frontal (etiqueta) | 45° | Canto o lateral | Reverso |
|---|---|---|---|---|
| 20 cm | 1 | 1 | 1 | 1 |
| 35 cm | 1 | 1 | 1 | 1 |
| 50 cm | 1 | 1 | 1 | 1 |

Son 12 fotos, más **3 con oclusión parcial** (la mano tapando ~25 % de la pieza): 15 en total.

> **Por qué las distancias tienen que ser iguales.** Una cámara no mide tamaño absoluto: un objeto de ancho S a distancia Z ocupa s = f·S/Z píxeles. Si el disco de 3.5" se fotografía siempre de lejos para que entre en el cuadro, el modelo aprende "objeto chico en la imagen = 3.5"", que es una correlación espuria. Con las mismas distancias para los tres, el tamaño en píxeles deja de ser una pista y el modelo tiene que usar las proporciones reales: grosor y tamaño relativo del conector SATA.

**`ram_ddr3` y `psu`: encuadre relativo** (la fuente no entra en el cuadro a 20 cm)

| Encuadre | Frontal | 45° | Lateral | Reverso |
|---|---|---|---|---|
| La pieza ocupa ~80 % del cuadro | 1 | 1 | 1 | 1 |
| ~50 % | 1 | 1 | 1 | 1 |
| ~25 % | 1 | 1 | 1 | 1 |

Más 3 con oclusión: 15 en total.

**Negativos:** unas 25 fotos por sesión, repartidas entre al menos 6 objetos distintos, con ángulos y distancias variados.

## 4. Totales esperados

| | S1 | S2 | S3 | S4 | Total |
|---|---|---|---|---|---|
| Cada una de las 5 clases | 15 | 15 | 15 | 15 | 60 |
| Negativos | 25 | 25 | 25 | 25 | 100 |
| **Total** | 100 | 100 | 100 | 100 | **400** |

Esto da 30 imágenes por clase en entrenamiento (S1+S2), 15 en validación y 15 en prueba. Cumple el requisito orientativo de al menos 30 por producto.

## 5. Reglas generales

1. **Una pieza por foto**, centrada. La app recorta el cuadrado central, así que lo que quede en los bordes laterales se pierde.
2. Foto con la **app de cámara normal** del celular (no capturas de pantalla ni WhatsApp, que recomprime). Sin zoom digital ni filtros.
3. **No fotografiar rostros** ni pantallas con datos personales. Las manos sí pueden aparecer (oclusión).
4. Variar ligeramente la posición de la pieza en la mesa entre fotos, no solo la cámara.
5. Si una foto sale movida o desenfocada, **igual se guarda** (son condiciones reales). Solo se borra si la pieza no se ve.

## 6. Subida a Google Drive

**Opción recomendada: un solo .zip.** En la computadora, armar la estructura de abajo (carpeta `raw` con S1–S4 y las 6 carpetas de cada sesión), clic derecho sobre `raw` → *Comprimir* (o *Enviar a → Carpeta comprimida*), y subir ese único archivo a `Mi unidad/Final_Vision/`. El notebook lo encuentra y lo descomprime solo. No importa el nombre del zip ni si adentro está `raw/S1/...` o directamente `S1/...`.

**Alternativa: carpetas en Drive.** Crear esta estructura en `Mi unidad`:

```
Final_Vision/
└── raw/
    ├── S1/
    │   ├── hdd25/       ← fotos del disco 2.5" de la sesión 1
    │   ├── hdd35/
    │   ├── ssd25/
    │   ├── ram_ddr3/
    │   ├── psu/
    │   └── negativos/
    ├── S2/  (mismas 6 carpetas)
    ├── S3/  (mismas 6 carpetas)
    └── S4/  (mismas 6 carpetas)
```

Los nombres de archivo no importan: el notebook usa la carpeta para saber la sesión y la clase. Se aceptan JPG, PNG y HEIC (iPhone).

**Atajo:** tomar todas las fotos de una sesión pieza por pieza, en orden. Después, en la galería del celular, seleccionar las de una pieza y subirlas juntas a su carpeta.

## 7. Fotos de etiquetas (para las fichas)

Además, una foto nítida de la **etiqueta** de cada pieza (marca, modelo, capacidad, voltaje, potencia). Estas **no van al dataset**: sirven para completar `web/public/fichas.json`.
