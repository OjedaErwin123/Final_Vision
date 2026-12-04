"""Corre el notebook completo con datos sintéticos y pesos aleatorios (~1-2 min).

Se activa con:  VPC_LENTO=1 pytest tests/test_notebook.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.environ.get("VPC_LENTO") != "1", reason="prueba lenta; usar VPC_LENTO=1")
def test_notebook_de_punta_a_punta():
    env = dict(os.environ, VPC_MODO_PRUEBA="1")
    r = subprocess.run([sys.executable, "notebooks/entrenamiento.py"], cwd=RAIZ, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-3000:]
    sal = Path("/tmp/vpc_prueba/salidas")
    R = json.loads((sal / "resultados.json").read_text())
    assert {"principal", "sonda", "mobilenet"} <= set(R["prueba"])
    web = sal / "web_modelo"
    for f in ("encoder.onnx", "galeria.bin", "galeria.json", "paridad.jpg", "paridad.json"):
        assert (web / f).exists(), f
    meta = json.loads((web / "galeria.json").read_text())
    assert meta["n"] * meta["dim"] * 4 == (web / "galeria.bin").stat().st_size
