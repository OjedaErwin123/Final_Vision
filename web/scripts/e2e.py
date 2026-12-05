"""Prueba de punta a punta de la app en Chrome headless (Playwright).

Uso:  python web/scripts/e2e.py foto_conocida.jpg foto_ajena.jpg [carpeta_capturas] [video.y4m para la cámara]
Requiere el modelo en web/public/modelo/ y el servidor de vista previa corriendo.
Verifica: paridad con Python, latencia, ficha, retorno, rechazo y captura de cámara.
"""
import json, sys, glob
from playwright.sync_api import sync_playwright

URL = "http://localhost:4173/"  # npm run build && npx vite preview --port 4173
tr = sys.argv[1]   # foto de una pieza conocida
neg = sys.argv[2]  # foto de un objeto ajeno
SHOTS = sys.argv[3] if len(sys.argv) > 3 else "."
errores = []

with sync_playwright() as p:
    b = p.chromium.launch(args=[
        "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
        + ([f"--use-file-for-fake-video-capture={sys.argv[4]}"] if len(sys.argv) > 4 else []))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, permissions=["camera"])
    pg = ctx.new_page()
    pg.on("console", lambda m: m.type == "error" and errores.append(m.text))
    pg.on("pageerror", lambda e: errores.append(str(e)))

    # 1) diagnóstico: paridad y latencia
    pg.goto(URL + "?diag=1")
    pg.wait_for_selector("body[data-listo='1']", timeout=120000)
    pg.click("#b-diag")
    pg.wait_for_selector("body[data-diag]", timeout=180000)
    diag = json.loads(pg.text_content("#diag-salida"))
    print("DIAG:", json.dumps({k: diag[k] for k in ("hilos", "aislado", "paridad_coseno", "paridad_ok", "inferencia_ms", "preproceso_ms")}))
    pg.screenshot(path=f"{SHOTS}/diag.png", full_page=True)

    # 2) app: foto conocida -> ficha
    pg.goto(URL)
    pg.wait_for_selector("#v-camara.activa", timeout=120000)
    pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{SHOTS}/camara.png")
    pg.set_input_files("#i-subir", tr)
    pg.wait_for_selector("#v-resultado.activa, #v-no.activa", timeout=60000)
    vista = pg.evaluate("document.querySelector('.vista.activa').id")
    print("conocida ->", vista, "|", pg.text_content("#r-nombre"), "| conf", pg.text_content("#r-confianza"))
    pg.wait_for_timeout(400); pg.screenshot(path=f"{SHOTS}/resultado.png", full_page=True)

    # 3) retorno
    pg.click("#b-otro")
    pg.wait_for_selector("#v-camara.activa")
    assert pg.inner_html("#r-ficha").strip() == "", "la ficha no se limpió"
    print("retorno OK, ficha limpia")

    # 4) objeto ajeno -> no reconocido
    pg.set_input_files("#i-subir", neg)
    pg.wait_for_selector("#v-resultado.activa, #v-no.activa", timeout=60000)
    vista = pg.evaluate("document.querySelector('.vista.activa').id")
    print("ajeno ->", vista, "|", pg.text_content("#n-detalle")[:120])
    pg.wait_for_timeout(400); pg.screenshot(path=f"{SHOTS}/no_reconocido.png", full_page=True)
    pg.click("#b-reintentar")
    pg.wait_for_selector("#v-camara.activa")

    # 5) captura desde la cámara (simulada)
    pg.wait_for_timeout(1500)
    pg.click("#b-capturar")
    pg.wait_for_selector("#v-resultado.activa, #v-no.activa", timeout=60000)
    vista = pg.evaluate("document.querySelector('.vista.activa').id")
    # El recorte analizado no puede ser una imagen negra (bug de capturar con la cámara apagada)
    media = pg.evaluate("""(id) => { const c = document.getElementById(id);
        const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let s = 0;
        for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s / (d.length / 4) / 3; }""",
        "miniatura" if vista == "v-resultado" else "miniatura-no")
    print("captura de cámara ->", vista, f"| brillo medio del recorte {media:.0f}")
    assert media > 10, "la captura de la cámara salió negra"
    b.close()

print("errores de consola:", errores or "ninguno")
