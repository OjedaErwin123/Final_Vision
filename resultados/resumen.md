# Resumen de resultados

Modelo desplegado: **DINOv2 + 1-NN coseno (cls) [int8]**, τ = 0.3881

## Comparación en prueba (S2)

| Modelo                                  |   Exactitud (cerrado) |   F1 macro (cerrado) |   Aceptadas correctas |   Rechazo de conocidas |   FAR negativos |   F1 macro (abierto) |   AUROC |
|:----------------------------------------|----------------------:|---------------------:|----------------------:|-----------------------:|----------------:|---------------------:|--------:|
| DINOv2 + 1-NN coseno (cls) [int8]       |                 1     |                1     |                 1     |                  0     |           0.074 |                0.987 |   1     |
| DINOv2 + sonda lineal softmax           |                 1     |                1     |                 0.824 |                  0.176 |           0.37  |                0.8   |   0.877 |
| MobileNetV3-Large fine-tuning (softmax) |                 0.896 |                0.883 |                 0.148 |                  0.852 |           0.111 |                0.217 |   0.704 |
| CLIP ViT-B/32 zero-shot                 |                 0.819 |                0.814 |                 0.341 |                  0.659 |           0     |                0.396 |   0.883 |

## Conteo

sesion      S1   S2  S3  Total
clase                         
hdd25       95   25  12    132
hdd35      118   46  13    177
ssd25       76   39  11    126
ram_ddr3    60   35   6    101
psu        110   37  14    161
negativos    0   27  26     53
Total      459  209  82    750

## Trío de discos (confusiones, ambos sentidos)

                                               principal  sonda  mobilenet  clip
hdd25<->hdd35 (escala)                                 0      0          0    21
hdd25<->ssd25 (forma igual, textura distinta)          0      0          0     0
hdd35<->ssd25 (control)                                0      0          0     3

## Robustez

                                  DINOv2 + coseno  MobileNetV3
original                                      1.0        0.148
oscura (brillo 40 %)                          1.0        0.099
sobreexpuesta (brillo 160 %)                  1.0        0.137
desenfoque (gauss r=4 a 1000 px)              1.0        0.170
rotación 30°                                  1.0        0.066
oclusión 30 %                                 1.0        0.000
ruido (σ=20)                                  1.0        0.159

## Latencia CPU

                            media_ms  mediana_ms  p95_ms     n
DINOv2 ONNX fp32               150.1       156.9   191.8  30.0
DINOv2 ONNX int8               105.3       102.8   120.6  30.0
DINOv2 ONNX int8_por_canal     103.8       103.2   112.6  30.0
MobileNetV3 PyTorch             19.4        19.3    20.9  30.0
