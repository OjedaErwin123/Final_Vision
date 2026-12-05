# Protocolo de captura del dataset

Este documento describe cómo se tomaron las fotos y por qué. Cada decisión responde a un riesgo concreto de **fuga de datos** o de **correlación espuria** (criterio C4).

## 1. Clases y negativos

| Carpeta | Pieza | Nota |
|---|---|---|
| `hdd25` | Disco duro 2.5" (portátil) | trío de discos |
| `hdd35` | Disco duro 3.5" (escritorio) | trío de discos |
| `ssd25` | SSD 2.5" | trío de discos |
| `ram_ddr3` | Memoria RAM DDR3 | |
| `psu` | Fuente de poder ATX | |
| `negativos` | Objetos que **no** son ninguna de las 5 piezas | cables, DVD, pendrive, cargador, etc. |

Los negativos sirven para calibrar el umbral de rechazo ("producto no reconocido") y para medirlo. Son objetos del mismo entorno, porque son los que más se parecen a las clases y hacen exigente la prueba.

## 2. Sesiones

Una sesión es un bloque de fotos con un mismo fondo, luz y celular. Los conjuntos se separan **por sesión, nunca al azar**: dos fotos de la misma sesión son casi gemelas, y si una cayera en entrenamiento y otra en prueba la exactitud saldría inflada.

| Sesión | Uso | Fotos de piezas | Negativos |
|---|---|---|---|
| `s1` | **entrenamiento** (galería de referencia) | 459 | 0 |
| `s3` | **validación**: elección del método y calibración del umbral τ | 56 | 26 |
| `s2` | **prueba**: solo para el resultado final | 182 | 27 |

El mapeo está en la variable `SPLIT` al inicio del notebook. El detector de duplicados (dHash) no encontró ningún par casi idéntico entre sesiones distintas.

## 3. Variación dentro de cada sesión

- **Trío de discos:** distancias iguales para los tres discos (≈20, 35 y 50 cm) y ángulos frontal, 45°, canto y reverso. Las distancias tienen que ser iguales porque una cámara no mide tamaño absoluto: un objeto de ancho S a distancia Z ocupa s = f·S/Z píxeles. Si el disco de 3.5" se fotografiara siempre de lejos, el modelo aprendería "objeto chico en la imagen = 3.5"".
- **RAM y fuente:** encuadres en los que la pieza ocupa ~80 %, ~50 % y ~25 % del cuadro, con los mismos ángulos.
- **Oclusión parcial:** algunas fotos con la mano tapando parte de la pieza.

## 4. Reglas generales

1. Una pieza por foto, centrada: la app analiza el cuadrado central de la imagen.
2. Foto con la app de cámara normal, sin zoom digital ni filtros.
3. Sin rostros ni pantallas con datos personales; las manos sí pueden aparecer.
4. Fondo igual para todas las piezas **dentro** de una sesión, y distinto **entre** sesiones, para que el fondo no sirva como atajo.

## 5. Limitaciones del dataset real

- Las tres sesiones se tomaron el mismo día.
- Parte de las fotos de `s1` se tomaron en ráfaga (p. ej. 20 fotos de la fuente en 9 s). Por eso el número efectivo de vistas distintas es menor que el número de archivos.
- Hay 53 negativos en total: 26 en validación y 27 en prueba. Cada objeto ajeno aceptado en prueba equivale a 3.7 puntos de FAR.

## 6. Estructura en Google Drive

```
Mi unidad/Final_Vision/
├── s1/  hdd25/  hdd35/  ssd25/  ram_ddr3/  psu/
├── s2/  hdd25/  hdd35/  ssd25/  ram_ddr3/  psu/  negativos/
└── s3/  hdd25/  hdd35/  ssd25/  ram_ddr3/  psu/  negativos/
```

El notebook también acepta las sesiones dentro de una carpeta `raw/` o un único `.zip` con esta estructura. Los nombres de archivo no importan, y las mayúsculas en los nombres de carpeta tampoco.
