import numpy as np
import pytest
from PIL import Image

from vpc import config, datos, preproceso, sintetico


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    return sintetico.generar(tmp_path_factory.mktemp("ds") / "raw", por_clase=4, negativos=3)


def test_inventario_split_por_sesion(raw):
    df = datos.inventario(raw)
    assert len(df) == 4 * (5 * 4 + 3)
    # cada sesión cae entera en un único split
    assert df.groupby("sesion")["split"].nunique().max() == 1
    assert set(df[df.sesion == "S4"].split) == {"test"}
    assert df.negativo.sum() == 4 * 3


def test_tabla_conteo(raw):
    t = datos.tabla_conteo(datos.inventario(raw))
    assert t.loc["hdd25", "Total"] == 16
    assert t.loc["Total", "Total"] == 92


def test_ignora_carpetas_desconocidas(raw, capsys):
    (raw / "S1" / "mouse_mal_nombrado").mkdir(exist_ok=True)
    datos.inventario(raw)
    assert "ignoradas" in capsys.readouterr().out


def test_sin_duplicados_entre_splits(raw):
    assert datos.duplicados_entre_splits(datos.inventario(raw)).empty


def test_detecta_fuga(raw, tmp_path):
    df = datos.inventario(raw)
    origen = df[df.split == "train"].ruta.iloc[0]
    destino = raw / "S4" / "hdd25" / "copiada.jpg"
    Image.open(origen).resize((320, 240)).save(destino, quality=70)  # recomprimida y escalada
    try:
        dup = datos.duplicados_entre_splits(datos.inventario(raw))
        assert len(dup) >= 1
    finally:
        destino.unlink()


def test_recorte_cuadrado_central():
    img = Image.new("RGB", (101, 60))
    rc = preproceso.recorte_cuadrado(img)
    assert rc.size == (60, 60)
    img2 = Image.new("RGB", (40, 99))
    assert preproceso.recorte_cuadrado(img2).size == (40, 40)


def test_preprocesar_forma_y_normalizacion():
    img = Image.new("RGB", (800, 600), (124, 116, 104))  # ≈ media ImageNet*255
    x = preproceso.preprocesar(img)
    assert x.shape == (3, config.TAM, config.TAM) and x.dtype == np.float32
    assert np.abs(x).max() < 0.02


def test_respeta_orientacion_exif(tmp_path):
    # Imagen horizontal guardada con EXIF "rotar 90°": debe cargarse vertical
    img = Image.new("RGB", (300, 100), (255, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = 6
    ruta = tmp_path / "rotada.jpg"
    img.save(ruta, exif=exif)
    assert preproceso.cargar_imagen(ruta).size == (100, 300)


# ---------------- subida como .zip ----------------
import shutil
import zipfile


def _zip_de(carpeta, zip_path, prefijo):
    with zipfile.ZipFile(zip_path, "w") as zf:
        for f in carpeta.rglob("*"):
            if f.is_file():
                zf.write(f, prefijo + str(f.relative_to(carpeta)))


@pytest.mark.parametrize("prefijo", ["", "raw/", "Final_Vision/raw/"])
def test_localizar_raw_desde_zip(raw, tmp_path, prefijo):
    base = tmp_path / "drive"
    base.mkdir()
    _zip_de(raw, base / "fotos.zip", prefijo)
    c = datos.localizar_raw(base, destino_zip=tmp_path / "local")
    assert len(datos.inventario(c)) == 92


def test_localizar_raw_prefiere_carpetas(raw, tmp_path):
    base = tmp_path / "drive"
    shutil.copytree(raw, base / "raw")
    assert datos.localizar_raw(base, destino_zip=tmp_path / "nada") == base / "raw"


def test_mayusculas_en_carpetas(tmp_path):
    r = sintetico.generar(tmp_path / "raw", por_clase=1, negativos=1)
    (r / "S1" / "hdd25").rename(r / "S1" / "HDD25")
    (r / "S1" / "negativos").rename(r / "S1" / "Negativos")
    df = datos.inventario(r)
    assert {"hdd25", "negativos"} <= set(df[df.sesion == "S1"].clase)


def test_sin_fotos_error_claro(tmp_path):
    with pytest.raises(FileNotFoundError):
        datos.localizar_raw(tmp_path, destino_zip=tmp_path / "x")


def test_sesiones_directas_en_base_y_split_propio(tmp_path):
    base = tmp_path / "Final_Vision"
    sintetico.generar(base, por_clase=1, negativos=1)  # S1..S4 directamente en la base, sin raw/
    (base / "S1").rename(base / "s1")
    assert datos.localizar_raw(base, destino_zip=tmp_path / "z") == base
    df = datos.inventario(base, split={"s1": "train", "S2": "test", "S3": "val"})
    assert set(df.sesion) == {"S1", "S2", "S3"}  # S4 se ignora
    assert set(df[df.sesion == "S2"].split) == {"test"}
