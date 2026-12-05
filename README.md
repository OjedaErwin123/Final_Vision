# Final_Vision — Identificador visual de piezas de computadora

Proyecto Integrador · Visión por Computadora · Universidad Católica Boliviana (Santa Cruz)
Autor: **Erwin Alejandro Ojeda Justiniano**

Aplicación web que, a partir de una foto tomada con el celular, reconoce una pieza de computadora de un **taller de mantenimiento y soporte técnico** y despliega su ficha técnica: especificaciones, compatibilidad, instalación y precauciones. Si la imagen no se parece lo suficiente a ninguna pieza conocida, responde **"Producto no reconocido"** en lugar de mostrar una ficha equivocada.

| Clase | Pieza | Por qué está |
|---|---|---|
| `hdd25` | Disco duro 2.5" (portátil) | trío de discos: misma textura que el 3.5" y misma forma que el SSD |
| `hdd35` | Disco duro 3.5" (escritorio) | trío: solo difiere del 2.5" en escala relativa y grosor |
| `ssd25` | SSD 2.5" | trío: misma silueta que el HDD 2.5", distinta textura |
| `ram_ddr3` | Memoria RAM DDR3 | pieza plana y pequeña |
| `psu` | Fuente de poder ATX | pieza voluminosa |

**App:** https://final-vision-omega.vercel.app · **Entregables:** [informe técnico](entregables/Informe_tecnico.docx) · [informe ejecutivo](entregables/Informe_ejecutivo.docx) · [presentación](https://claude.ai/artifact/VjcdaQgJBtjhTFvbfcf8t1) · [resultados](resultados/resumen.md)

## Resultados (sesión de prueba `s2`, nunca usada para ajustar nada)

| Modelo | Exactitud | F1 macro | Conocidas aceptadas | FAR ajenos | AUROC |
|---|---|---|---|---|---|
| **DINOv2 + 1-NN coseno (int8, desplegado)** | **1.00** | **1.00** | **100 %** | **7.4 %** | **1.00** |
| DINOv2 + sonda softmax | 1.00 | 1.00 | 82 % | 37 % | 0.88 |
| MobileNetV3 fine-tuning | 0.90 | 0.88 | 15 % | 11 % | 0.70 |
| CLIP zero-shot | 0.82 | 0.81 | 34 % | 0 % | 0.88 |

Con las mismas características DINOv2, el rechazo por similitud coseno separa piezas y objetos ajenos de forma perfecta (AUROC 1.00), frente a 0.88 de la probabilidad softmax. Los dos objetos ajenos aceptados son fotos del mismo DVD-R, que el modelo confunde con el plato de un HDD 2.5". Detalle completo en [`resultados/resumen.md`](resultados/resumen.md).

**Latencia de inferencia** (modelo int8 desplegado, sin la descarga inicial):

| Dispositivo | Mediana | p95 |
|---|---|---|
| Teléfono Tecno Spark (Android 10, Chrome 158), modo `?diag=1` | 1 812 ms | 2 043 ms |
| Chrome de escritorio sin interfaz (2 núcleos) | 148 ms | 293 ms |
| Colab CPU (ONNX Runtime) | 103 ms | 121 ms |

En el teléfono se cumple la meta de 2 s de mediana, con poco margen.

## Cómo funciona

```mermaid
flowchart LR
    A[Cámara / foto] --> B[Recorte cuadrado central<br/>BOX a 224 px]
    B --> C[DINOv2 ViT-S/14<br/>ONNX int8 en el navegador]
    C --> D[Embedding L2-normalizado]
    D --> E{Similitud coseno con la galería<br/>k-NN o prototipo}
    G[(galeria.bin<br/>embeddings de referencia)] --> E
    E -->|s ≥ τ| F[Ficha técnica<br/>fichas.json]
    E -->|s < τ| H[Producto no reconocido]
    F --> I[Escanear otro producto]
    H --> I
    I --> A
```

- **Reconocimiento por similitud de embeddings** (R3): DINOv2 (auto-supervisado) convierte la imagen en un vector; la pieza se identifica por su vecino más cercano en coseno dentro de una galería de fotos propias. No hay que reentrenar la red para agregar una pieza: basta con agregar sus fotos a la galería.
- **Rechazo de lo desconocido** (R5): la similitud coseno es una medida geométrica. Un objeto ajeno queda lejos de *todas* las referencias, mientras que una probabilidad softmax siempre reparte el 100 % entre las clases conocidas. El umbral τ se calibra con fotos de objetos ajenos para que la tasa de aceptación falsa sea ≤ 5 %.
- **Todo corre en el teléfono**: el modelo cuantizado pesa unos 23 MB y la foto nunca sale del dispositivo.
- **Líneas base** para comparar: sonda lineal softmax sobre los mismos embeddings, MobileNetV3 con fine-tuning y CLIP zero-shot.

## Estructura

```
docs/
  protocolo_captura.md     cómo tomar las fotos (sesiones, distancias, ángulos)
  fichas.schema.json       esquema formal de la base de fichas
notebooks/
  entrenamiento.ipynb      pipeline completo en Colab (fuente editable: entrenamiento.py)
vpc/                       paquete de Python usado por el notebook
  config.py                clases, split por sesión, contrato de entrada
  preproceso.py            EXIF + sRGB, recorte cuadrado, BOX 224, normalización
  datos.py                 inventario, tabla de conteo, detector de fuga (dHash)
  embeddings.py            codificador DINOv2 (posiciones fijas para 224 px)
  galeria.py               clasificación por coseno y umbral por FAR
  lineas_base.py           sonda softmax, MobileNetV3, CLIP zero-shot
  aumentos.py              aumentos de galería y perturbaciones de robustez
  metricas.py              métricas de conjunto cerrado y abierto, AUROC, latencia
  exportar.py              ONNX, cuantización int8, paridad, archivos de la app
  figuras.py               figuras del informe
  sintetico.py             dataset sintético para probar el código
web/                       app (Vite + ONNX Runtime Web) — se despliega en Vercel
  public/fichas.json       base de fichas (5 piezas, características típicas por categoría)
  public/modelo/           modelo y galería (los genera el notebook)
  src/preproceso.js        réplica bit a bit del preprocesamiento de Python
  src/modelo.js            carga del modelo y clasificación
  src/main.js              interfaz
tests/                     pytest (datos, preprocesamiento, galería, exportación, paridad JS↔Python)
resultados/                métricas y figuras (las sube el notebook)
```

## Paso a paso para reproducir

### 1. Fotos

Seguir [`docs/protocolo_captura.md`](docs/protocolo_captura.md) y subirlas a Google Drive con esta estructura:

```
Mi unidad/Final_Vision/s1/hdd25/*.jpg   ...   s3/negativos/*.jpg
```

Sesiones: **s1** entrenamiento (galería), **s3** validación (elección del método y de τ), **s2** prueba (solo para el resultado final). El split es **por sesión**, nunca aleatorio, para que no haya fuga entre fotos casi idénticas. Se configura con la variable `SPLIT` al inicio del notebook.

### 2. Entrenamiento y evaluación (Google Colab)

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/OjedaErwin123/Final_Vision/blob/main/notebooks/entrenamiento.ipynb)

1. Entorno de ejecución → Cambiar tipo → **GPU T4**.
2. *(Opcional, para que suba el modelo al repo solo)*: en Colab, panel 🔑 **Secretos** → agregar `GITHUB_TOKEN` con un token *fine-grained* de GitHub que tenga **Contents: Read and write** sobre este repo, y activar "Acceso del notebook".
3. **Entorno de ejecución → Ejecutar todas** (~10–15 min).

El notebook deja en `Mi unidad/Final_Vision/salidas/`:
- `resumen.md` y `resultados.json`: todas las métricas;
- `figuras/`: matrices de confusión, curvas, umbral, errores, robustez;
- `web_modelo/`: los archivos de la app.

Con el token, además hace commit de `web/public/modelo/` y `resultados/`. Si el repo es privado y no hay token, no puede clonarlo: en ese caso hacer el repo público o configurar el token.

### 3. Despliegue en Vercel (una sola vez)

1. En [vercel.com](https://vercel.com) → **Add New → Project** → importar `OjedaErwin123/Final_Vision`.
2. **Root Directory: `web`** (Framework: Vite, detectado solo). **Deploy**.
3. Cada `git push` vuelve a desplegar automáticamente.

Vercel da HTTPS, que el navegador exige para usar la cámara. Las cabeceras COOP/COEP de `web/vercel.json` habilitan el multihilo de ONNX Runtime.

### 4. Verificación en el celular

Abrir `https://<tu-app>.vercel.app/?diag=1` → **Ejecutar pruebas**. Reporta:
- la **paridad** entre el embedding calculado en el navegador y el de Python (debe ser > 0.999);
- la **latencia de inferencia** en ese dispositivo (media, mediana, p95), que es el dato que va al informe.

### Desarrollo local

```bash
pip install -r requirements.txt
pytest                                   # 62 tests; la prueba lenta del notebook: VPC_LENTO=1 pytest tests/test_notebook.py
VPC_MODO_PRUEBA=1 python notebooks/entrenamiento.py   # pipeline completo con datos sintéticos

cd web && npm install && npm run dev     # app en http://localhost:5173
```

## Decisiones técnicas clave

| Decisión | Motivo |
|---|---|
| DINOv2 + coseno en vez de softmax | rechazo geométrico de objetos ajenos; no requiere reentrenar; pocas fotos por clase |
| Recorte cuadrado (no estirar) | estirar deforma la proporción, que es la pista que separa HDD 2.5" de 3.5" |
| Sin zoom aleatorio en los aumentos | el zoom borraría la pista de escala relativa |
| Distancias iguales para el trío de discos | evita que el tamaño en píxeles sea una correlación espuria |
| Split por sesión | evita fuga entre fotos de la misma ráfaga |
| τ calibrado en validación con negativos | el umbral es un hiperparámetro: no se ajusta con la prueba |
| Métricas con el ONNX desplegado | lo reportado es lo que corre en el teléfono, no el modelo en PyTorch |
| Preprocesamiento JS idéntico a Pillow | verificado bit a bit; si no, τ dejaría de valer en el navegador |

## Privacidad, ética y licencias

- **Privacidad:** las fotos del dataset no muestran rostros ni pantallas con datos personales; pueden aparecer manos. La app procesa la imagen **en el dispositivo**, sin enviarla a ningún servidor ni guardarla.
- **Datos:** las fotos son propias del autor. No se publican en el repositorio, que solo contiene los embeddings de la galería.
- **Licencias de terceros:**

  | Componente | Licencia |
  |---|---|
  | DINOv2 (Meta AI) | Apache 2.0 |
  | CLIP (OpenAI) | MIT |
  | MobileNetV3 / torchvision | BSD-3-Clause |
  | ONNX Runtime | MIT |
  | Vite | MIT |
  | Hugging Face Transformers | Apache 2.0 |
