"""Aumentos (entrenamiento) y perturbaciones (pruebas de robustez).

Todas son funciones PIL -> PIL aplicadas ANTES del recorte cuadrado.
Ninguna cambia la escala de la pieza: el tamaño relativo es la pista del
par HDD 2.5"/3.5", y un zoom aleatorio la destruiría.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def aumento_galeria(semilla: int):
    """Vista aumentada para enriquecer la galería: espejo, color, rotación leve."""
    rng = np.random.default_rng(semilla)

    def f(img: Image.Image) -> Image.Image:
        if rng.random() < 0.5:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        img = ImageEnhance.Brightness(img).enhance(rng.uniform(0.7, 1.3))
        img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.8, 1.2))
        img = ImageEnhance.Color(img).enhance(rng.uniform(0.8, 1.2))
        return img.rotate(rng.uniform(-15, 15), resample=Image.BILINEAR, fillcolor=(128, 128, 128))

    return f


def _oclusion(frac: float):
    def f(img):
        img = img.copy()
        w, h = img.size
        lado = int(min(w, h) * np.sqrt(frac))
        x0 = (w - lado) // 2 + lado // 3
        y0 = (h - lado) // 2
        img.paste((90, 90, 90), (x0, y0, x0 + lado, y0 + lado))
        return img

    return f


def _ruido(sigma: float):
    def f(img):
        rng = np.random.default_rng(0)
        a = np.asarray(img, np.float32) + rng.normal(0, sigma, (img.size[1], img.size[0], 3))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    return f


PERTURBACIONES = {
    "original": lambda im: im,
    "oscura (brillo 40 %)": lambda im: ImageEnhance.Brightness(im).enhance(0.4),
    "sobreexpuesta (brillo 160 %)": lambda im: ImageEnhance.Brightness(im).enhance(1.6),
    "desenfoque (gauss r=4 a 1000 px)": lambda im: im.filter(ImageFilter.GaussianBlur(4 * max(im.size) / 1000)),
    "rotación 30°": lambda im: im.rotate(30, resample=Image.BILINEAR, fillcolor=(128, 128, 128)),
    "oclusión 30 %": _oclusion(0.30),
    "ruido (σ=20)": _ruido(20),
}
