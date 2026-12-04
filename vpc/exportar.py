"""Exportación del codificador a ONNX, cuantización y artefactos para la app.

Flujo:
  1. exportar_onnx: EncoderDinov2 -> encoder_fp32.onnx (entrada fija 224).
  2. cuantizar: cuantización dinámica int8 de los pesos (MatMul/Gemm).
     Reduce ~4x el tamaño (≈88 MB -> ≈23 MB) y acelera en CPU/WASM.
  3. paridad: coseno entre embeddings de PyTorch y de ONNX; si int8 se
     aleja (< 0.99), se usa fp32.
  4. Se recalcula TODO (galería, τ, prueba) con el ONNX elegido: las
     métricas reportadas son las del modelo que realmente corre en la app.
  5. escribir_web: encoder.onnx, galeria.bin, galeria.json, paridad.*
"""
from __future__ import annotations

import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

from .config import DESV, MEDIA, TAM
from .preproceso import cargar_imagen, normalizar, a_cuadrado


def exportar_onnx(encoder, ruta: str | Path, opset: int = 17) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    encoder = encoder.cpu().eval()
    x = torch.randn(1, 3, TAM, TAM)
    kw = dict(
        input_names=["pixel_values"], output_names=["embedding"], opset_version=opset,
        dynamic_axes={"pixel_values": {0: "lote"}, "embedding": {0: "lote"}}, do_constant_folding=True,
    )
    try:
        torch.onnx.export(encoder, (x,), str(ruta), dynamo=False, **kw)
    except TypeError:  # torch < 2.5 no tiene el argumento dynamo
        torch.onnx.export(encoder, (x,), str(ruta), **kw)
    _unificar_pesos(ruta)
    return ruta


def _unificar_pesos(ruta: Path):
    """Garantiza un único archivo .onnx (sin .data externo) para servirlo en la web."""
    import onnx

    m = onnx.load(str(ruta), load_external_data=True)
    for extra in ruta.parent.glob(ruta.name + "*.data"):
        extra.unlink()
    onnx.save_model(m, str(ruta), save_as_external_data=False)


def cuantizar(ruta_fp32: str | Path, ruta_int8: str | Path, por_canal: bool = False) -> Path:
    """Cuantización dinámica int8 de pesos.

    por_canal=True usa una escala por fila de cada matriz de pesos en lugar de
    una por tensor: en un ViT las filas tienen rangos muy distintos y una sola
    escala desperdicia resolución en las de rango chico.
    """
    from onnxruntime.quantization import QuantType, quantize_dynamic

    quantize_dynamic(str(ruta_fp32), str(ruta_int8), weight_type=QuantType.QInt8, per_channel=por_canal)
    return Path(ruta_int8)


def sesion_ort(ruta):
    import onnxruntime as ort

    opciones = ort.SessionOptions()
    opciones.log_severity_level = 3
    return ort.InferenceSession(str(ruta), opciones, providers=["CPUExecutionProvider"])


def embeddings_onnx(sesion, rutas, transform=None, lote: int = 16) -> np.ndarray:
    salida = []
    rutas = list(rutas)
    for i in range(0, len(rutas), lote):
        xs = []
        for r in rutas[i : i + lote]:
            img = cargar_imagen(r)
            if transform is not None:
                img = transform(img)
            xs.append(normalizar(a_cuadrado(img)))
        salida.append(sesion.run(None, {"pixel_values": np.stack(xs)})[0])
    return np.concatenate(salida).astype(np.float32)


def paridad(emb_a: np.ndarray, emb_b: np.ndarray) -> dict:
    cos = np.sum(emb_a * emb_b, axis=1) / (np.linalg.norm(emb_a, axis=1) * np.linalg.norm(emb_b, axis=1))
    return dict(coseno_min=float(cos.min()), coseno_medio=float(cos.mean()), n=int(len(cos)))


def latencia_ort(sesion, repeticiones: int = 30) -> list[float]:
    x = np.random.default_rng(0).normal(size=(1, 3, TAM, TAM)).astype(np.float32)
    t = []
    for i in range(repeticiones + 5):
        t0 = time.perf_counter()
        sesion.run(None, {"pixel_values": x})
        if i >= 5:
            t.append((time.perf_counter() - t0) * 1000)
    return t


def escribir_web(
    destino: str | Path,
    ruta_onnx: str | Path,
    galeria_X: np.ndarray,
    galeria_y: np.ndarray,
    clases: list[str],
    metodo: str,
    k: int,
    tau: float,
    variante: str,
    ruta_paridad: str,
    emb_paridad: np.ndarray,
    extra: dict | None = None,
) -> dict:
    """Escribe los archivos que consume web/src (ver web/README de la carpeta modelo)."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ruta_onnx, destino / "encoder.onnx")
    X = np.ascontiguousarray(galeria_X, dtype="<f4")
    (destino / "galeria.bin").write_bytes(X.tobytes())

    # Imagen de paridad: se re-codifica como JPEG <= 1024 px y el embedding
    # esperado se calcula sobre ESE archivo, que es el que leerá el navegador.
    img = cargar_imagen(ruta_paridad)
    img.thumbnail((1024, 1024))
    img.save(destino / "paridad.jpg", quality=92)

    meta = dict(
        version=1,
        fecha=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        clases=list(clases),
        etiquetas=[int(v) for v in galeria_y],
        n=int(X.shape[0]),
        dim=int(X.shape[1]),
        metodo=metodo,
        k=int(k),
        tau=float(tau),
        variante=variante,
        entrada=dict(tam=TAM, media=list(MEDIA), desv=list(DESV), recorte="cuadrado_central", filtro="box"),
        archivo_modelo="encoder.onnx",
        **(extra or {}),
    )
    (destino / "galeria.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta


def escribir_paridad(destino: str | Path, emb: np.ndarray):
    (Path(destino) / "paridad.json").write_text(
        json.dumps(dict(archivo="paridad.jpg", embedding=[float(v) for v in emb]), indent=0), encoding="utf-8"
    )
