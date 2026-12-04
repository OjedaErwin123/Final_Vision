import numpy as np
import pytest
import torch
from PIL import Image

from vpc import aumentos, lineas_base, sintetico, datos, config


@pytest.fixture(scope="module")
def df(tmp_path_factory):
    raw = sintetico.generar(tmp_path_factory.mktemp("lb") / "raw", por_clase=4, negativos=2)
    d = datos.inventario(raw)
    return d[~d.negativo].reset_index(drop=True)


def test_sonda_aprende_y_registra_curvas():
    rng = np.random.default_rng(0)
    C = rng.normal(size=(3, 8)).astype(np.float32)
    X = np.repeat(C, 20, 0) + 0.1 * rng.normal(size=(60, 8)).astype(np.float32)
    y = np.repeat(np.arange(3), 20)
    m, curvas = lineas_base.entrenar_sonda(X, y, X, y, 3, epocas=200)
    pred, conf, P = lineas_base.predecir_softmax(m, X)
    assert (pred == y).mean() > 0.95
    assert np.allclose(P.sum(1), 1, atol=1e-5)
    assert len(curvas["perdida_val"]) == len(curvas["exact_train"]) > 0


def test_mobilenet_entrena_una_epoca(df):
    clases = config.CLASES
    y = df.clase.map(clases.index).to_numpy()
    tr, va = df.split == "train", df.split == "val"
    m, curvas = lineas_base.entrenar_mobilenet(
        df.ruta[tr].tolist(), y[tr], df.ruta[va].tolist(), y[va], len(clases),
        epocas=1, lote=8, preentrenada=False,
    )
    pred, conf, P = lineas_base.predecir_mobilenet(m, df.ruta[va].tolist(), lote=8)
    assert P.shape == (va.sum(), 5) and len(curvas["exact_val"]) == 1
    assert len(lineas_base.latencia_torch_cpu(m, repeticiones=2)) == 2


def test_clip_con_pesos_aleatorios(df):
    from transformers import CLIPConfig, CLIPModel

    cfg = CLIPConfig(
        text_config=dict(hidden_size=32, intermediate_size=64, num_hidden_layers=1, num_attention_heads=2, vocab_size=100),
        vision_config=dict(hidden_size=32, intermediate_size=64, num_hidden_layers=1, num_attention_heads=2, image_size=224, patch_size=32),
        projection_dim=16,
    )
    modelo = CLIPModel(cfg).eval()

    def tokenizador(textos, padding=True, return_tensors="pt"):
        ids = torch.randint(1, 99, (len(textos), 6))
        return dict(input_ids=ids, attention_mask=torch.ones_like(ids))

    T = lineas_base.clip_texto(modelo, tokenizador, config.CLASES)
    assert T.shape == (5, 16)
    pred, conf, P = lineas_base.clip_predecir(modelo, T, df.ruta[:3].tolist())
    assert P.shape == (3, 5) and np.allclose(P.sum(1), 1, atol=1e-5)


@pytest.mark.parametrize("nombre", list(aumentos.PERTURBACIONES))
def test_perturbaciones_conservan_tamano(nombre):
    img = Image.new("RGB", (640, 480), (100, 150, 200))
    out = aumentos.PERTURBACIONES[nombre](img)
    assert out.size == img.size and out.mode == "RGB"


def test_aumento_galeria_reproducible():
    img = Image.new("RGB", (64, 48), (100, 150, 200))
    a = np.asarray(aumentos.aumento_galeria(3)(img))
    b = np.asarray(aumentos.aumento_galeria(3)(img))
    assert np.array_equal(a, b)
