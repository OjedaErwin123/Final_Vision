"""Carga y preprocesamiento de imágenes.

Contrato (idéntico en web/src/preproceso.js):
  1. Decodificar respetando la orientación EXIF y convertir a sRGB.
  2. Recortar el cuadrado central: lado = min(w, h),
     x0 = floor((w - lado) / 2), y0 = floor((h - lado) / 2).
  3. Redimensionar a 224x224 con filtro BOX (promedio de área), que es
     antialiasing exacto al reducir y fácil de replicar en JavaScript.
  4. x = (pixel/255 - media) / desv, en orden CHW.

¿Por qué recorte cuadrado y no estirar la imagen a 224x224? Porque estirar
deforma la proporción de la pieza, y la proporción (grosor, tamaño relativo
del conector) es justo la pista que separa el HDD 2.5" del 3.5".
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps

from .config import DESV, MEDIA, TAM

try:  # fotos de iPhone
    from pillow_heif import register_heif_opener

    register_heif_opener()
except ImportError:  # pragma: no cover
    pass

try:
    from PIL import ImageCms

    _SRGB = ImageCms.createProfile("sRGB")
except Exception:  # pragma: no cover
    ImageCms = None
    _SRGB = None


def cargar_imagen(ruta) -> Image.Image:
    """Abre una imagen como el navegador: EXIF aplicado y colores en sRGB."""
    img = Image.open(ruta)
    img = ImageOps.exif_transpose(img)
    icc = img.info.get("icc_profile")
    if icc and ImageCms is not None:
        try:  # p. ej. Display P3 de iPhone -> sRGB, como hace Chrome
            origen = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            img = ImageCms.profileToProfile(img.convert("RGB"), origen, _SRGB, outputMode="RGB")
        except Exception:
            pass
    return img.convert("RGB")


def recorte_cuadrado(img: Image.Image) -> Image.Image:
    w, h = img.size
    lado = min(w, h)
    x0 = (w - lado) // 2
    y0 = (h - lado) // 2
    return img.crop((x0, y0, x0 + lado, y0 + lado))


def a_cuadrado(img: Image.Image, tam: int = TAM) -> Image.Image:
    """Pasos 2 y 3 del contrato: devuelve una imagen RGB tam x tam."""
    return recorte_cuadrado(img).resize((tam, tam), Image.BOX)


def normalizar(img_cuadrada: Image.Image, media=MEDIA, desv=DESV) -> np.ndarray:
    """Paso 4: devuelve float32 (3, H, W)."""
    x = np.asarray(img_cuadrada, dtype=np.float32) / 255.0
    x = (x - np.asarray(media, np.float32)) / np.asarray(desv, np.float32)
    return np.ascontiguousarray(x.transpose(2, 0, 1))


def preprocesar(ruta_o_img, media=MEDIA, desv=DESV) -> np.ndarray:
    img = ruta_o_img if isinstance(ruta_o_img, Image.Image) else cargar_imagen(ruta_o_img)
    return normalizar(a_cuadrado(img), media, desv)
