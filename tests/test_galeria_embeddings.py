import copy

import numpy as np
import pytest
import torch

from vpc import embeddings, galeria, metricas


def _norm(a):
    a = np.asarray(a, np.float32)
    return a / np.linalg.norm(a, axis=1, keepdims=True)


# ---------------- galería ----------------

@pytest.fixture
def datos_juguete():
    rng = np.random.default_rng(0)
    centros = _norm(rng.normal(size=(3, 16)))
    X = _norm(np.repeat(centros, 10, 0) + 0.1 * rng.normal(size=(30, 16)))
    y = np.repeat(np.arange(3), 10)
    return centros, X, y


@pytest.mark.parametrize("metodo,k", [("knn", 1), ("knn", 3), ("proto", 1)])
def test_galeria_clasifica_centros(datos_juguete, metodo, k):
    centros, X, y = datos_juguete
    g = galeria.GaleriaCoseno(metodo, k).ajustar(X, y, ["a", "b", "c"])
    pred, conf, P = g.predecir(centros)
    assert list(pred) == [0, 1, 2]
    assert P.shape == (3, 3) and np.all(conf <= 1.0 + 1e-5)


def test_knn_k_mayor_que_clase(datos_juguete):
    _, X, y = datos_juguete
    g = galeria.GaleriaCoseno("knn", 50).ajustar(X, y, ["a", "b", "c"])
    assert np.isfinite(g.puntajes(X[:2])).all()


def test_objeto_ajeno_puntua_bajo(datos_juguete):
    centros, X, y = datos_juguete
    g = galeria.GaleriaCoseno("knn", 1).ajustar(X, y, ["a", "b", "c"])
    rng = np.random.default_rng(1)
    ajeno = _norm(rng.normal(size=(200, 16)))
    _, conf_ajeno, _ = g.predecir(ajeno)
    _, conf_conocido, _ = g.predecir(centros)
    assert conf_conocido.min() > np.median(conf_ajeno)


@pytest.mark.parametrize("far", [0.0, 0.05, 0.1, 0.5])
def test_umbral_garantiza_far(far):
    rng = np.random.default_rng(2)
    neg = rng.uniform(0, 1, 80)
    tau = galeria.umbral_por_far(neg, far)
    assert np.mean(neg >= tau) <= far + 1e-12
    # y es el más bajo posible: bajar un poco el umbral excede la FAR (si far < 1)
    assert np.mean(neg >= tau - 1e-6) > far or far == 0 and np.mean(neg >= tau - 1e-6) > 0


@pytest.mark.parametrize("far", [0.0, 0.05, 0.1])
def test_umbral_con_puntajes_float32(far):
    neg = np.random.default_rng(3).uniform(0.9, 1.0, 18).astype(np.float32)
    tau = galeria.umbral_por_far(neg, far)
    assert np.mean(neg >= tau) <= far  # comparación float32 vs escalar (NEP 50)
    assert np.mean(neg.astype(np.float64) >= tau) <= far


def test_aplicar_rechazo():
    p = galeria.aplicar_rechazo(np.array([0, 1, 2]), np.array([0.9, 0.2, 0.5]), 0.5, desconocido=5)
    assert list(p) == [0, 5, 2]


# ---------------- métricas ----------------

def test_metricas_abierto():
    K = 2
    m = metricas.abierto([0, 1, 1, 0], [0, 1, K, 1], [K, 0], K)
    assert m["aceptadas_correctas"] == 0.5
    assert m["rechazo_conocidas"] == 0.25
    assert m["error_aceptado"] == 0.25
    assert m["far_negativos"] == 0.5
    assert np.array(m["matriz"]).sum() == 6


def test_auroc_perfecto():
    assert metricas.auroc([0.9, 0.8], [0.1, 0.2]) == 1.0


# ---------------- encoder ----------------

@pytest.fixture(scope="module")
def hf():
    torch.manual_seed(0)
    return embeddings.cargar_dinov2(aleatorio=True)


def test_posiciones_fijas_equivalen_a_interpolar(hf):
    referencia = copy.deepcopy(hf)  # sin parche: interpola en cada llamada
    enc = embeddings.EncoderDinov2(copy.deepcopy(hf), "cls")
    x = torch.randn(2, 3, 224, 224)
    with torch.no_grad():
        h_ref = referencia(pixel_values=x).last_hidden_state
        h_enc = enc.tokens(x)
    assert torch.allclose(h_ref, h_enc, atol=1e-4)


def test_salida_normalizada_y_dimensiones(hf):
    x = torch.randn(2, 3, 224, 224)
    for v, d in [("cls", 384), ("cls_mean", 768)]:
        e = embeddings.EncoderDinov2(copy.deepcopy(hf), v)
        with torch.no_grad():
            z = e(x)
        assert z.shape == (2, d)
        assert torch.allclose(z.norm(dim=1), torch.ones(2), atol=1e-5)


def test_extraer_desde_rutas(hf, tmp_path):
    from PIL import Image

    rutas = []
    for i in range(3):
        p = tmp_path / f"{i}.jpg"
        Image.new("RGB", (300 + 50 * i, 200), (40 * i, 100, 200)).save(p)
        rutas.append(str(p))
    enc = embeddings.EncoderDinov2(copy.deepcopy(hf), "cls")
    out = embeddings.extraer(enc, rutas, lote=2, dispositivo="cpu")
    assert out["cls"].shape == (3, 384) and out["cls_mean"].shape == (3, 768)
