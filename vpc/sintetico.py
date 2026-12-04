"""Dataset sintético con la misma estructura de carpetas que el real.

Solo sirve para probar el pipeline de punta a punta sin fotos (tests y
MODO_PRUEBA del notebook). Cada clase es un rectángulo con color y
proporción propios; cada sesión cambia el fondo y el brillo.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .config import CARPETA_NEGATIVOS, CLASES, SPLIT_POR_SESION

_COLORES = {
    "hdd25": (170, 170, 175),
    "hdd35": (150, 150, 160),
    "ssd25": (25, 25, 30),
    "ram_ddr3": (20, 120, 40),
    "psu": (60, 60, 60),
}
_PROPORCION = {"hdd25": 1.43, "hdd35": 1.45, "ssd25": 1.43, "ram_ddr3": 4.0, "psu": 1.07}
_FONDOS = {"S1": (150, 110, 70), "S2": (235, 235, 235), "S3": (90, 80, 70), "S4": (60, 90, 120)}


def _foto(rng, color, proporcion, fondo, tam=(640, 480)):
    img = Image.new("RGB", tam, fondo)
    d = ImageDraw.Draw(img)
    for _ in range(12):  # desorden de fondo: hace que cada foto sea única
        x0, y0 = rng.integers(0, tam[0]), rng.integers(0, tam[1])
        col = tuple(int(v) for v in rng.integers(0, 256, 3))
        d.ellipse([x0, y0, x0 + rng.integers(10, 90), y0 + rng.integers(10, 90)], fill=col)
    ancho = rng.integers(150, 380)
    alto = int(ancho / proporcion)
    cx, cy = rng.integers(260, 380), rng.integers(200, 280)
    jitter = tuple(int(np.clip(c + rng.integers(-15, 16), 0, 255)) for c in color)
    d.rectangle([cx - ancho // 2, cy - alto // 2, cx + ancho // 2, cy + alto // 2], fill=jitter)
    ruido = rng.normal(0, 6, (tam[1], tam[0], 3))
    arr = np.clip(np.asarray(img, np.float32) + ruido, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def generar(raw: str | Path, por_clase: int = 8, negativos: int = 8, semilla: int = 0) -> Path:
    raw = Path(raw)
    rng = np.random.default_rng(semilla)
    for ses in SPLIT_POR_SESION:
        for c in CLASES + [CARPETA_NEGATIVOS]:
            carpeta = raw / ses / c
            carpeta.mkdir(parents=True, exist_ok=True)
            n = negativos if c == CARPETA_NEGATIVOS else por_clase
            for i in range(n):
                if c == CARPETA_NEGATIVOS:
                    color = tuple(int(v) for v in rng.integers(0, 256, 3))
                    prop = float(rng.uniform(0.5, 3))
                else:
                    color, prop = _COLORES[c], _PROPORCION[c]
                _foto(rng, color, prop, _FONDOS[ses]).save(carpeta / f"{c}_{ses}_{i:02d}.jpg", quality=92)
    return raw
