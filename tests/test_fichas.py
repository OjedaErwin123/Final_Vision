"""Valida la base de fichas contra su JSON Schema y contra las clases del modelo."""
import json
from pathlib import Path

import jsonschema

RAIZ = Path(__file__).resolve().parents[1]
CLASES = ["hdd25", "hdd35", "ssd25", "ram_ddr3", "psu"]


def cargar():
    fichas = json.loads((RAIZ / "web/public/fichas.json").read_text(encoding="utf-8"))
    esquema = json.loads((RAIZ / "docs/fichas.schema.json").read_text(encoding="utf-8"))
    return fichas, esquema


def test_cumple_esquema():
    fichas, esquema = cargar()
    jsonschema.validate(fichas, esquema)


def test_ids_coinciden_con_clases():
    fichas, _ = cargar()
    ids = [p["id"] for p in fichas["productos"]]
    assert sorted(ids) == sorted(CLASES)
    assert len(ids) == len(set(ids)), "ids duplicados"


def test_referencias_como_distinguir_validas():
    fichas, _ = cargar()
    ids = {p["id"] for p in fichas["productos"]}
    for p in fichas["productos"]:
        for ref in p.get("como_distinguir", []):
            assert ref["id"] in ids and ref["id"] != p["id"]


def test_sin_marcadores_pendientes_ni_marca_fija():
    """La app se muestra al usuario: no puede quedar ningún [COMPLETAR]."""
    texto = (RAIZ / "web/public/fichas.json").read_text(encoding="utf-8")
    assert "COMPLETAR" not in texto
    fichas, _ = cargar()
    for p in fichas["productos"]:
        assert p.get("revisar_etiqueta"), f"{p['id']}: falta revisar_etiqueta"
