"""Exporta el DINOv2 ViT-S/14 real (pesos aleatorios) y verifica el ONNX."""
import json

import numpy as np
import pytest
import torch
from PIL import Image

from vpc import embeddings, exportar


@pytest.fixture(scope="module")
def modelos(tmp_path_factory):
    torch.manual_seed(0)
    d = tmp_path_factory.mktemp("onnx")
    enc = embeddings.EncoderDinov2(embeddings.cargar_dinov2(aleatorio=True), "cls_mean")
    fp32 = exportar.exportar_onnx(enc, d / "encoder_fp32.onnx")
    int8 = exportar.cuantizar(fp32, d / "encoder_int8.onnx")
    rutas = []
    rng = np.random.default_rng(0)
    for i in range(4):
        p = d / f"img{i}.jpg"
        Image.fromarray(rng.integers(0, 255, (300, 400, 3), dtype=np.uint8)).save(p)
        rutas.append(str(p))
    return enc, fp32, int8, rutas, d


def test_un_solo_archivo_sin_resize_cubico(modelos):
    import onnx

    _, fp32, int8, _, d = modelos
    assert not list(d.glob("*.data"))
    ops = {n.op_type for n in onnx.load(str(fp32)).graph.node}
    assert "Resize" not in ops, "las posiciones deberían estar precalculadas"
    assert fp32.stat().st_size > 3.5 * int8.stat().st_size


def test_paridad_torch_vs_onnx(modelos):
    enc, fp32, int8, rutas, _ = modelos
    ref = embeddings.extraer(enc, rutas, dispositivo="cpu")["cls_mean"]
    e32 = exportar.embeddings_onnx(exportar.sesion_ort(fp32), rutas)
    assert exportar.paridad(ref, e32)["coseno_min"] > 0.9999
    e8 = exportar.embeddings_onnx(exportar.sesion_ort(int8), rutas)
    assert e8.shape == ref.shape
    print("paridad int8 (pesos aleatorios):", exportar.paridad(ref, e8))


def test_lote_dinamico(modelos):
    _, fp32, _, _, _ = modelos
    s = exportar.sesion_ort(fp32)
    out = s.run(None, {"pixel_values": np.zeros((3, 3, 224, 224), np.float32)})[0]
    assert out.shape == (3, 768)


def test_escribir_web(modelos, tmp_path):
    _, _, int8, rutas, _ = modelos
    X = np.random.default_rng(1).normal(size=(10, 768)).astype(np.float32)
    meta = exportar.escribir_web(tmp_path, int8, X, np.arange(10) % 5, list("abcde"), "knn", 3, 0.5, "cls_mean", rutas[0], X[0])
    assert (tmp_path / "encoder.onnx").exists() and (tmp_path / "paridad.jpg").exists()
    raw = np.frombuffer((tmp_path / "galeria.bin").read_bytes(), dtype="<f4").reshape(meta["n"], meta["dim"])
    assert np.array_equal(raw, X)
    meta2 = json.loads((tmp_path / "galeria.json").read_text())
    assert meta2["k"] == 3 and len(meta2["etiquetas"]) == 10
    exportar.escribir_paridad(tmp_path, X[0])
    assert len(json.loads((tmp_path / "paridad.json").read_text())["embedding"]) == 768


def test_cuantizacion_por_canal(modelos):
    enc, fp32, _, rutas, d = modelos
    pc = exportar.cuantizar(fp32, d / "encoder_int8_pc.onnx", por_canal=True)
    assert pc.stat().st_size < fp32.stat().st_size / 3.5
    ref = embeddings.extraer(enc, rutas, dispositivo="cpu")["cls_mean"]
    e = exportar.embeddings_onnx(exportar.sesion_ort(pc), rutas)
    assert exportar.paridad(ref, e)["coseno_min"] > 0.9


def test_latencia_ort(modelos):
    _, _, int8, _, _ = modelos
    t = exportar.latencia_ort(exportar.sesion_ort(int8), repeticiones=3)
    assert len(t) == 3 and all(v > 0 for v in t)
