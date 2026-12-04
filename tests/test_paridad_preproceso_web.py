"""El recorte + BOX de la app (JS, ejecutado en Node) debe ser idéntico a Pillow."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from vpc.preproceso import a_cuadrado

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "web/scripts/recorte_node.mjs"


@pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node.js")
@pytest.mark.parametrize("ancho,alto", [(4032, 3024), (3024, 4032), (1920, 1080), (1001, 777), (225, 300), (150, 120), (224, 224)])
def test_box_bit_a_bit(tmp_path, ancho, alto):
    rng = np.random.default_rng(ancho * 7 + alto)
    # imagen con estructura (gradientes + ruido) para que el filtro importe
    yy, xx = np.mgrid[0:alto, 0:ancho]
    base = np.stack([(xx * 255 // max(ancho - 1, 1)), (yy * 255 // max(alto - 1, 1)), ((xx + yy) % 256)], -1)
    rgb = np.clip(base + rng.integers(-40, 41, base.shape), 0, 255).astype(np.uint8)
    img = Image.fromarray(rgb)
    esperado = np.asarray(a_cuadrado(img), np.uint8)

    rgba = np.concatenate([rgb, np.full((alto, ancho, 1), 255, np.uint8)], -1)
    (tmp_path / "in.rgba").write_bytes(rgba.tobytes())
    subprocess.run(["node", str(SCRIPT), str(tmp_path / "in.rgba"), str(ancho), str(alto), str(tmp_path / "out.rgb")], check=True)
    obtenido = np.frombuffer((tmp_path / "out.rgb").read_bytes(), np.uint8).reshape(224, 224, 3)
    diff = np.abs(obtenido.astype(int) - esperado.astype(int))
    assert diff.max() == 0, f"máx diferencia {diff.max()}, píxeles distintos {np.count_nonzero(diff)}"
