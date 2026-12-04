"""Inventario del dataset y control de fuga de datos.

Estructura esperada (ver docs/protocolo_captura.md):
    raw/<SESION>/<clase o 'negativos'>/<foto>
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from .config import CARPETA_NEGATIVOS, CLASES, EXTENSIONES, SPLIT_POR_SESION
from .preproceso import cargar_imagen


def inventario(raw: str | Path) -> pd.DataFrame:
    """Una fila por foto: ruta, sesion, clase, split, negativo."""
    raw = Path(raw)
    filas, ignoradas = [], []
    for ses_dir in sorted(p for p in raw.iterdir() if p.is_dir()):
        sesion = ses_dir.name.upper()
        if sesion not in SPLIT_POR_SESION:
            ignoradas.append(str(ses_dir))
            continue
        for cls_dir in sorted(p for p in ses_dir.iterdir() if p.is_dir()):
            clase = cls_dir.name
            if clase not in CLASES and clase != CARPETA_NEGATIVOS:
                ignoradas.append(str(cls_dir))
                continue
            for f in sorted(cls_dir.rglob("*")):
                if f.is_file() and f.suffix.lower() in EXTENSIONES:
                    filas.append(
                        dict(
                            ruta=str(f),
                            sesion=sesion,
                            clase=clase,
                            split=SPLIT_POR_SESION[sesion],
                            negativo=clase == CARPETA_NEGATIVOS,
                        )
                    )
    if ignoradas:
        print("Aviso: carpetas ignoradas (nombre no reconocido):", *ignoradas, sep="\n  ")
    df = pd.DataFrame(filas, columns=["ruta", "sesion", "clase", "split", "negativo"])
    if df.empty:
        raise ValueError(f"No se encontraron imágenes en {raw}")
    return df


def tabla_conteo(df: pd.DataFrame) -> pd.DataFrame:
    """Conteo por clase x sesión, con totales (tabla del criterio C4)."""
    orden = CLASES + [CARPETA_NEGATIVOS]
    t = pd.crosstab(df["clase"], df["sesion"]).reindex(orden).fillna(0).astype(int)
    t["Total"] = t.sum(axis=1)
    t.loc["Total"] = t.sum(axis=0)
    return t


def advertencias_conteo(df: pd.DataFrame, minimo_train: int = 30) -> list[str]:
    avisos = []
    for c in CLASES:
        for split in ("train", "val", "test"):
            n = int(((df.clase == c) & (df.split == split)).sum())
            if n == 0:
                avisos.append(f"{c}: no hay fotos en {split}")
        n_tr = int(((df.clase == c) & (df.split == "train")).sum())
        if 0 < n_tr < minimo_train:
            avisos.append(f"{c}: solo {n_tr} fotos de entrenamiento (< {minimo_train})")
    for split in ("val", "test"):
        if not ((df.negativo) & (df.split == split)).any():
            avisos.append(f"negativos: no hay fotos en {split} (no se podrá calibrar/medir el rechazo)")
    return avisos


# --- Fuga de datos: duplicados casi idénticos entre splits ---------------

def dhash(img: Image.Image, tam: int = 8) -> int:
    """Hash perceptual por diferencias (64 bits): robusto a recompresión y escala."""
    g = img.convert("L").resize((tam + 1, tam), Image.BOX)
    a = np.asarray(g, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def duplicados_entre_splits(df: pd.DataFrame, umbral_hamming: int = 4) -> pd.DataFrame:
    """Pares de fotos de splits DISTINTOS cuyo dHash difiere en <= umbral bits.

    Si aparece alguno, es probable que la misma foto (o una ráfaga) se haya
    copiado en dos sesiones: eso sería fuga de datos.
    """
    hashes = np.array([dhash(cargar_imagen(r)) for r in df["ruta"]], dtype=np.uint64)
    splits = df["split"].to_numpy()
    rutas = df["ruta"].to_numpy()
    pares = []
    for i in range(len(hashes)):
        x = np.bitwise_xor(hashes[i], hashes[i + 1 :])
        dist = np.array([bin(int(v)).count("1") for v in x])
        for j in np.nonzero(dist <= umbral_hamming)[0]:
            j = i + 1 + j
            if splits[i] != splits[j]:
                pares.append((rutas[i], rutas[j], splits[i], splits[j], int(dist[j - i - 1])))
    return pd.DataFrame(pares, columns=["ruta_a", "ruta_b", "split_a", "split_b", "hamming"])
