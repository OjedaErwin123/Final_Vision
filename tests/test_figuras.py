import numpy as np
from PIL import Image

from vpc import figuras


def test_todas_las_figuras(tmp_path):
    rng = np.random.default_rng(0)
    M = rng.integers(0, 10, (6, 6))
    assert figuras.matriz_confusion(M, list("abcdef"), list("abcdef"), "t", tmp_path / "m.png")
    c = dict(perdida_train=[1, .5], perdida_val=[1.1, .7], exact_train=[.5, .9], exact_val=[.4, .8])
    assert figuras.curvas_entrenamiento(c, "t", tmp_path / "c.png")
    assert figuras.rechazo(rng.uniform(.8, 1, 30), rng.uniform(.5, .9, 20), .85, "t", tmp_path / "r.png")
    p = tmp_path / "i.jpg"
    Image.new("RGB", (300, 200)).save(p)
    assert figuras.galeria_errores([str(p)] * 5, ["a"] * 5, ["b"] * 5, [0.5] * 5, "t", tmp_path / "g.png")
    assert figuras.galeria_errores([], [], [], [], "t", tmp_path / "vacia.png") is None
    assert figuras.barras_robustez({"x": {"m1": .9, "m2": .8}, "y": {"m1": .7, "m2": .6}}, "t", tmp_path / "b.png")
    cand = [dict(variante="cls", metodo="1-NN", aug=False, f1_abierto_val=.8)]
    assert figuras.seleccion_k(cand, "t", tmp_path / "s.png")
    assert len(list(tmp_path.glob("*.png"))) == 6
