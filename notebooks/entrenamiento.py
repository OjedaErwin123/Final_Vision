# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     name: python3
#   accelerator: GPU
#   colab:
#     provenance: []
# ---

# %% [markdown]
# # Reconocimiento visual de piezas de computadora — entrenamiento y evaluación
#
# **Proyecto Integrador · Visión por Computadora · UCB** — Erwin Alejandro Ojeda Justiniano
#
# Este notebook hace todo el pipeline de punta a punta:
#
# 1. Inventario del dataset (tabla de conteo, control de fuga).
# 2. Embeddings DINOv2 ViT-S/14 y **selección en validación** del método (k-NN / prototipo, variante de embedding, aumento de galería).
# 3. **Umbral de rechazo τ** calibrado con negativos de validación (FAR ≤ 5 %).
# 4. Líneas base: sonda lineal softmax, MobileNetV3 con fine-tuning y CLIP zero-shot.
# 5. Exportación a ONNX + cuantización int8 + prueba de paridad.
# 6. Evaluación final en la sesión de prueba (nunca vista): exactitud, F1 macro, matrices de confusión, rechazo, robustez, latencia.
# 7. Archivos para la app web y (opcional) `git push` automático.
#
# **Antes de correr:** Entorno de ejecución → Cambiar tipo → **GPU T4**. Las fotos pueden estar en Drive de dos formas:
# carpetas `Mi unidad/Final_Vision/<s1,s2,s3>/<clase>/` (o dentro de `raw/`), o **un solo .zip** dentro de `Mi unidad/Final_Vision/`
# con esas carpetas adentro (se descomprime solo). Ver `docs/protocolo_captura.md`.
#
# Correr con **Entorno de ejecución → Ejecutar todas**. Tarda ~10–15 min con GPU.

# %%
import os
import sys

MODO_PRUEBA = os.environ.get("VPC_MODO_PRUEBA") == "1"  # True = datos sintéticos y pesos aleatorios (solo para probar el código)
RUTA_DRIVE = "/content/drive/MyDrive/Final_Vision"     # carpeta con raw/ o con un .zip de las fotos
REPO = "OjedaErwin123/Final_Vision"

# Qué sesión va a cada conjunto. Cada sesión entera va a UN solo conjunto (sin fuga).
# Necesitas al menos: una de entrenamiento, una de validación y una de prueba,
# y fotos de "negativos" en validación y en prueba.
SPLIT = {"S1": "train", "S3": "val", "S2": "test"}

FAR_OBJETIVO = 0.05      # aceptación falsa máxima sobre negativos de validación
VISTAS_AUMENTADAS = 2    # vistas aumentadas por foto de entrenamiento (para la variante +aug)
EPOCAS_MOBILENET = 15
USAR_CLIP = True
TOLERANCIA_F1_INT8 = 0.01  # pérdida máxima de F1 abierto (validación) aceptada por usar int8

# %% [markdown]
# ## 0. Entorno

# %%
import subprocess

EN_COLAB = "google.colab" in sys.modules
if EN_COLAB:
    destino_repo = "/content/Final_Vision"
    if not os.path.exists(destino_repo):
        token = None
        try:
            from google.colab import userdata

            token = userdata.get("GITHUB_TOKEN")
        except Exception:
            pass
        url = f"https://{token}@github.com/{REPO}.git" if token else f"https://github.com/{REPO}.git"
        subprocess.run(["git", "clone", "-q", url, destino_repo], check=True)
    else:
        subprocess.run(["git", "-C", destino_repo, "pull", "-q"], check=False)
    os.chdir(destino_repo)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow-heif", "onnx", "onnxruntime", "onnxscript"], check=True)
    from google.colab import drive

    drive.mount("/content/drive")
elif os.path.basename(os.getcwd()) == "notebooks":
    os.chdir("..")
sys.path.insert(0, os.getcwd())

import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from vpc import aumentos, config, datos, embeddings, exportar, figuras, galeria, lineas_base, metricas, sintetico

try:
    from IPython.display import display
except ImportError:  # ejecución como script
    display = print

torch.manual_seed(config.SEMILLA)
np.random.seed(config.SEMILLA)
DISP = "cuda" if torch.cuda.is_available() else "cpu"
print("Dispositivo:", DISP, "| torch", torch.__version__, "| modo prueba:", MODO_PRUEBA)

if MODO_PRUEBA:
    RUTA_DRIVE = "/tmp/vpc_prueba"
    sintetico.generar(Path(RUTA_DRIVE) / "raw", por_clase=6, negativos=6)
    EPOCAS_MOBILENET, USAR_CLIP = 1, False

RAW = datos.localizar_raw(RUTA_DRIVE, destino_zip="/content/raw_local" if EN_COLAB else "/tmp/raw_local")
print("Fotos en:", RAW)
SAL = Path(RUTA_DRIVE) / "salidas"
FIG = SAL / "figuras"
FIG.mkdir(parents=True, exist_ok=True)
R = {}  # todos los resultados numéricos -> salidas/resultados.json
CLASES, K = config.CLASES, len(config.CLASES)
NOMBRES = [config.NOMBRES[c] for c in CLASES]

# %% [markdown]
# ## 1. Inventario del dataset

# %%
df = datos.inventario(RAW, split=SPLIT if not MODO_PRUEBA else None)
tabla = datos.tabla_conteo(df)
display(tabla)
tabla.to_csv(SAL / "conteo_por_clase.csv")
R["conteo"] = tabla.to_dict()
for a in datos.advertencias_conteo(df):
    print("⚠", a)

dup = datos.duplicados_entre_splits(df)
R["duplicados_entre_splits"] = len(dup)
print(f"Pares casi idénticos entre splits distintos (posible fuga): {len(dup)}")
if len(dup):
    display(dup)

# Índices por rol
conoc = df[~df.negativo].copy()
conoc["y"] = conoc.clase.map(CLASES.index)
tr = conoc[conoc.split == "train"].reset_index(drop=True)
va = conoc[conoc.split == "val"].reset_index(drop=True)
te = conoc[conoc.split == "test"].reset_index(drop=True)
neg_va = df[df.negativo & (df.split != "test")].reset_index(drop=True)  # negativos S1-S3: no se usan para entrenar
neg_te = df[df.negativo & (df.split == "test")].reset_index(drop=True)
SES_VAL = "+".join(sorted(va.sesion.unique())) or "val"
SES_TEST = "+".join(sorted(te.sesion.unique())) or "test"
print(f"train {len(tr)} | val {len(va)} | test {len(te)} | negativos val {len(neg_va)} | negativos test {len(neg_te)}")
faltan = [n for n, d in [("entrenamiento", tr), ("validación", va), ("prueba", te),
                         ("negativos de validación", neg_va), ("negativos de prueba", neg_te)] if len(d) == 0]
if faltan:
    raise SystemExit("Faltan fotos para: " + ", ".join(faltan) + ". Revisa SPLIT y las carpetas (tabla de arriba).")

# %% [markdown]
# ## 2. Embeddings DINOv2
#
# Se calculan una vez para todas las fotos (ambas variantes) y, para la galería, `VISTAS_AUMENTADAS` vistas aumentadas
# por foto de entrenamiento.

# %%
hf = embeddings.cargar_dinov2(aleatorio=MODO_PRUEBA)
enc = embeddings.EncoderDinov2(hf, "cls")


def emb(rutas, transform=None):
    return embeddings.extraer(enc, list(rutas), transform=transform, dispositivo=DISP)


E = {nombre: emb(d.ruta) for nombre, d in [("tr", tr), ("va", va), ("te", te), ("neg_va", neg_va), ("neg_te", neg_te)]}
E_aug = [emb(tr.ruta, aumentos.aumento_galeria(config.SEMILLA + i)) for i in range(VISTAS_AUMENTADAS)]
print({k: v["cls"].shape for k, v in E.items()})

# %% [markdown]
# ## 3. Selección del método en validación
#
# Para cada combinación se ajusta la galería con S1+S2, se calibra τ con los negativos de validación y se mide el
# **F1 macro de conjunto abierto** (5 clases + "desconocido") en S3. Gana el mayor F1; desempata el AUROC.

# %%
def evaluar_galeria(g, Q_conoc, y_conoc, Q_neg, tau=None):
    pc, cc, _ = g.predecir(Q_conoc)
    pn, cn, _ = g.predecir(Q_neg)
    if tau is None:
        tau = galeria.umbral_por_far(cn, FAR_OBJETIVO)
    m = metricas.abierto(y_conoc, galeria.aplicar_rechazo(pc, cc, tau, K), galeria.aplicar_rechazo(pn, cn, tau, K), K)
    return tau, m, metricas.auroc(cc, cn), (pc, cc, pn, cn)


candidatos = []
for variante in embeddings.VARIANTES:
    for metodo, k in [("proto", 1), ("knn", 1), ("knn", 3), ("knn", 5)]:
        for aug in (False, True):
            Xg = np.concatenate([E["tr"][variante]] + ([a[variante] for a in E_aug] if aug else []))
            yg = np.concatenate([tr.y.to_numpy()] * (1 + (VISTAS_AUMENTADAS if aug else 0)))
            g = galeria.GaleriaCoseno(metodo, k).ajustar(Xg, yg, CLASES)
            tau, m, au, _ = evaluar_galeria(g, E["va"][variante], va.y, E["neg_va"][variante])
            candidatos.append(dict(variante=variante, metodo=g.nombre(), k=k, metodo_id=metodo, aug=aug, tau=tau,
                                   f1_abierto_val=m["f1_macro_abierto"], auroc_val=au,
                                   aceptadas_correctas_val=m["aceptadas_correctas"], far_val=m["far_negativos"]))
cand = pd.DataFrame(candidatos).sort_values(["f1_abierto_val", "auroc_val"], ascending=False).reset_index(drop=True)
display(cand)
cand.to_csv(SAL / "seleccion_validacion.csv", index=False)
figuras.seleccion_k(candidatos, f"Selección del método en validación ({SES_VAL})", FIG / "seleccion_validacion.png")
mejor = cand.iloc[0].to_dict()
R["seleccion"] = dict(mejor=mejor, candidatos=candidatos)
print("Elegido:", mejor)

# %% [markdown]
# ## 4. Línea base 1 — sonda lineal softmax sobre los mismos embeddings
#
# Mismas características que el modelo elegido; solo cambia la "cabeza": softmax + entropía cruzada en lugar de
# similitud coseno. Responde la pregunta central del rechazo: ¿la probabilidad softmax sirve para detectar objetos ajenos?

# %%
V = mejor["variante"]
sonda, curvas_sonda = lineas_base.entrenar_sonda(E["tr"][V], tr.y.to_numpy(), E["va"][V], va.y.to_numpy(), K)
figuras.curvas_entrenamiento(curvas_sonda, "Sonda lineal softmax sobre DINOv2", FIG / "curvas_sonda.png")
R["sonda"] = dict(epocas=len(curvas_sonda["perdida_val"]))

# %% [markdown]
# ## 5. Línea base 2 — MobileNetV3-Large con fine-tuning

# %%
mnet, curvas_mnet = lineas_base.entrenar_mobilenet(
    tr.ruta.tolist(), tr.y.to_numpy(), va.ruta.tolist(), va.y.to_numpy(), K,
    epocas=EPOCAS_MOBILENET, preentrenada=not MODO_PRUEBA,
)
figuras.curvas_entrenamiento(curvas_mnet, "MobileNetV3-Large (fine-tuning)", FIG / "curvas_mobilenet.png")
R["mobilenet"] = dict(hiperparametros=dict(epocas=EPOCAS_MOBILENET, lr=3e-4, lote=32, optimizador="AdamW", wd=1e-4, scheduler="coseno"))

# %% [markdown]
# ## 6. Línea base 3 — CLIP zero-shot (sin fotos propias)

# %%
if USAR_CLIP:
    clip_m, clip_tok = lineas_base.cargar_clip()
    T_clip = lineas_base.clip_texto(clip_m, clip_tok, CLASES)

# %% [markdown]
# ## 7. Exportación a ONNX, cuantización y elección del modelo desplegado
#
# Se exportan tres versiones: fp32 (≈87 MB), int8 por tensor y int8 por canal (≈22 MB). La paridad con PyTorch se
# reporta, pero **la decisión se toma en validación**: se elige el modelo más chico cuyo F1 abierto en validación no
# empeore más de `TOLERANCIA_F1_INT8` frente a fp32, con galería y τ recalculados con ESE modelo. A partir de aquí todo
# se evalúa con el mismo archivo ONNX que corre en la app.

# %%
ONNX_DIR = SAL / "onnx"
enc_final = embeddings.EncoderDinov2(hf, V)  # mismo backbone, variante elegida
fp32 = exportar.exportar_onnx(enc_final, ONNX_DIR / "encoder_fp32.onnx")
modelos_onnx = {
    "fp32": fp32,
    "int8": exportar.cuantizar(fp32, ONNX_DIR / "encoder_int8.onnx"),
    "int8_por_canal": exportar.cuantizar(fp32, ONNX_DIR / "encoder_int8_por_canal.onnx", por_canal=True),
}
sesiones = {k: exportar.sesion_ort(v) for k, v in modelos_onnx.items()}
tamanos = {k: v.stat().st_size / 1e6 for k, v in modelos_onnx.items()}

muestra = va.ruta.tolist()[:40]
ref = embeddings.extraer(enc_final, muestra, dispositivo=DISP)[V]
paridades = {k: exportar.paridad(ref, exportar.embeddings_onnx(s, muestra)) for k, s in sesiones.items()}

cache, val_onnx = {}, {}
for k, s in sesiones.items():
    c = dict(tr=exportar.embeddings_onnx(s, tr.ruta.tolist()),
             va=exportar.embeddings_onnx(s, va.ruta.tolist()),
             neg_va=exportar.embeddings_onnx(s, neg_va.ruta.tolist()))
    c["aug"] = [exportar.embeddings_onnx(s, tr.ruta.tolist(), aumentos.aumento_galeria(config.SEMILLA + i))
                for i in range(VISTAS_AUMENTADAS)] if mejor["aug"] else []
    cache[k] = c
    Xk = np.concatenate([c["tr"]] + c["aug"])
    yk = np.concatenate([tr.y.to_numpy()] * (1 + len(c["aug"])))
    gk = galeria.GaleriaCoseno(mejor["metodo_id"], int(mejor["k"])).ajustar(Xk, yk, CLASES)
    tau_k, m_k, au_k, _ = evaluar_galeria(gk, c["va"], va.y, c["neg_va"])
    val_onnx[k] = dict(f1_abierto_val=m_k["f1_macro_abierto"], auroc_val=au_k, tau=tau_k,
                       far_val=m_k["far_negativos"], aceptadas_correctas_val=m_k["aceptadas_correctas"], mb=tamanos[k])

ref_f1 = val_onnx["fp32"]["f1_abierto_val"]
admisibles = [k for k in modelos_onnx if val_onnx[k]["f1_abierto_val"] >= ref_f1 - TOLERANCIA_F1_INT8]
ELEGIDO = min(admisibles, key=lambda k: tamanos[k])
sesion, ruta_modelo = sesiones[ELEGIDO], modelos_onnx[ELEGIDO]
R["exportacion"] = dict(paridad=paridades, validacion=val_onnx, elegido=ELEGIDO, tamanos_mb=tamanos,
                        tolerancia_f1=TOLERANCIA_F1_INT8)
display(pd.DataFrame({k: {**val_onnx[k], "coseno_min_vs_pytorch": paridades[k]["coseno_min"]} for k in modelos_onnx}).T.round(4))
print("Modelo desplegado:", ELEGIDO, f"({tamanos[ELEGIDO]:.1f} MB)")

# %% [markdown]
# ### Recalibración con el modelo desplegado

# %%
def emb_onnx(rutas, transform=None):
    return exportar.embeddings_onnx(sesion, list(rutas), transform=transform)


F_tr, F_aug = cache[ELEGIDO]["tr"], cache[ELEGIDO]["aug"]
F_va, F_neg_va = cache[ELEGIDO]["va"], cache[ELEGIDO]["neg_va"]
F_te, F_neg_te = emb_onnx(te.ruta), emb_onnx(neg_te.ruta)

Xg = np.concatenate([F_tr] + F_aug)
yg = np.concatenate([tr.y.to_numpy()] * (1 + len(F_aug)))
G = galeria.GaleriaCoseno(mejor["metodo_id"], int(mejor["k"])).ajustar(Xg, yg, CLASES)
TAU, m_val, auroc_val, (pc_va, cc_va, pn_va, cn_va) = evaluar_galeria(G, F_va, va.y, F_neg_va)
print(f"τ = {TAU:.4f} | validación: {m_val['aceptadas_correctas']:.1%} aceptadas correctas, FAR {m_val['far_negativos']:.1%}, AUROC {auroc_val:.3f}")
figuras.rechazo(cc_va, cn_va, TAU, f"Calibración del umbral (validación, {SES_VAL})", FIG / "rechazo_validacion.png")

# %% [markdown]
# ## 8. Evaluación final en la sesión de prueba

# %%
def resumen_modelo(nombre, pred_te, conf_te, pred_neg, conf_neg, tau):
    """Métricas cerradas (sin rechazo) y abiertas (con τ) en la sesión de prueba."""
    cer = metricas.cerrado(te.y, pred_te, K)
    abi = metricas.abierto(te.y, galeria.aplicar_rechazo(pred_te, conf_te, tau, K),
                           galeria.aplicar_rechazo(pred_neg, conf_neg, tau, K), K)
    return dict(modelo=nombre, tau=float(tau), auroc=metricas.auroc(conf_te, conf_neg), cerrado=cer, abierto=abi)


res = {}
# Principal
pt, ct, P_te = G.predecir(F_te)
pn, cn, _ = G.predecir(F_neg_te)
res["principal"] = resumen_modelo(f"DINOv2 + {G.nombre()} coseno ({V}{', +aug' if mejor['aug'] else ''}) [{ELEGIDO}]", pt, ct, pn, cn, TAU)

# Sonda softmax (τ calibrado igual, sobre su propia probabilidad)
_, cs_va_neg, _ = lineas_base.predecir_softmax(sonda, E["neg_va"][V])
tau_s = galeria.umbral_por_far(cs_va_neg, FAR_OBJETIVO)
ps, cs, _ = lineas_base.predecir_softmax(sonda, E["te"][V])
psn, csn, _ = lineas_base.predecir_softmax(sonda, E["neg_te"][V])
res["sonda"] = resumen_modelo("DINOv2 + sonda lineal softmax", ps, cs, psn, csn, tau_s)

# MobileNetV3
_, cm_va_neg, _ = lineas_base.predecir_mobilenet(mnet, neg_va.ruta.tolist())
tau_m = galeria.umbral_por_far(cm_va_neg, FAR_OBJETIVO)
pm, cm, _ = lineas_base.predecir_mobilenet(mnet, te.ruta.tolist())
pmn, cmn, _ = lineas_base.predecir_mobilenet(mnet, neg_te.ruta.tolist())
res["mobilenet"] = resumen_modelo("MobileNetV3-Large fine-tuning (softmax)", pm, cm, pmn, cmn, tau_m)

# CLIP
if USAR_CLIP:
    _, cc_neg_va, _ = lineas_base.clip_predecir(clip_m, T_clip, neg_va.ruta.tolist())
    tau_c = galeria.umbral_por_far(cc_neg_va, FAR_OBJETIVO)
    pcl, ccl, _ = lineas_base.clip_predecir(clip_m, T_clip, te.ruta.tolist())
    pcln, ccln, _ = lineas_base.clip_predecir(clip_m, T_clip, neg_te.ruta.tolist())
    res["clip"] = resumen_modelo("CLIP ViT-B/32 zero-shot", pcl, ccl, pcln, ccln, tau_c)

R["prueba"] = res
comp = pd.DataFrame([
    {
        "Modelo": r["modelo"],
        "Exactitud (cerrado)": r["cerrado"]["exactitud"],
        "F1 macro (cerrado)": r["cerrado"]["f1_macro"],
        "Aceptadas correctas": r["abierto"]["aceptadas_correctas"],
        "Rechazo de conocidas": r["abierto"]["rechazo_conocidas"],
        "FAR negativos": r["abierto"]["far_negativos"],
        "F1 macro (abierto)": r["abierto"]["f1_macro_abierto"],
        "AUROC": r["auroc"],
    }
    for r in res.values()
])
display(comp.round(3))
comp.to_csv(SAL / "comparacion_prueba.csv", index=False)

# %% [markdown]
# ### Matrices de confusión y análisis del trío de discos

# %%
figuras.matriz_confusion(res["principal"]["cerrado"]["matriz"], NOMBRES, NOMBRES,
                         f"Modelo principal — conjunto cerrado ({SES_TEST})", FIG / "confusion_cerrado_principal.png")
figuras.matriz_confusion(res["principal"]["abierto"]["matriz"], NOMBRES + ["objeto ajeno"], NOMBRES + ["no reconocido"],
                         f"Modelo principal — conjunto abierto, τ = {TAU:.3f} ({SES_TEST})", FIG / "confusion_abierto_principal.png")
figuras.matriz_confusion(res["mobilenet"]["cerrado"]["matriz"], NOMBRES, NOMBRES,
                         f"MobileNetV3 — conjunto cerrado ({SES_TEST})", FIG / "confusion_cerrado_mobilenet.png")
if USAR_CLIP:
    figuras.matriz_confusion(res["clip"]["cerrado"]["matriz"], NOMBRES, NOMBRES,
                             f"CLIP zero-shot — conjunto cerrado ({SES_TEST})", FIG / "confusion_cerrado_clip.png")
figuras.rechazo(ct, cn, TAU, f"Rechazo en prueba ({SES_TEST})", FIG / "rechazo_prueba.png")

trio = [CLASES.index(c) for c in ("hdd25", "hdd35", "ssd25")]
R["trio"] = {}
for nombre, r in res.items():
    M = np.array(r["cerrado"]["matriz"])
    R["trio"][nombre] = {
        "hdd25<->hdd35 (escala)": int(M[trio[0], trio[1]] + M[trio[1], trio[0]]),
        "hdd25<->ssd25 (forma igual, textura distinta)": int(M[trio[0], trio[2]] + M[trio[2], trio[0]]),
        "hdd35<->ssd25 (control)": int(M[trio[1], trio[2]] + M[trio[2], trio[1]]),
    }
display(pd.DataFrame(R["trio"]))

# Galería de errores del modelo principal
pt_rech = galeria.aplicar_rechazo(pt, ct, TAU, K)
mal = np.nonzero(pt_rech != te.y.to_numpy())[0]
etq = NOMBRES + ["no reconocido"]
figuras.galeria_errores(te.ruta.iloc[mal].tolist(), [NOMBRES[i] for i in te.y.iloc[mal]], [etq[i] for i in pt_rech[mal]],
                        ct[mal], f"Errores del modelo principal en {SES_TEST}", FIG / "errores_prueba.png")
fa = np.nonzero(galeria.aplicar_rechazo(pn, cn, TAU, K) != K)[0]
figuras.galeria_errores(neg_te.ruta.iloc[fa].tolist(), ["ajeno"] * len(fa), [NOMBRES[i] for i in pn[fa]], cn[fa],
                        f"Objetos ajenos aceptados por error ({SES_TEST})", FIG / "falsos_aceptados.png")
R["errores"] = dict(conocidas_mal=[te.ruta.iloc[i] for i in mal], ajenos_aceptados=[neg_te.ruta.iloc[i] for i in fa])

# %% [markdown]
# ## 9. Robustez: perturbaciones sintéticas sobre la sesión de prueba
#
# Complementa las condiciones reales de la prueba con perturbaciones controladas de luz, foco, ángulo y oclusión.

# %%
rob = {}
for nombre, f in aumentos.PERTURBACIONES.items():
    Fp = emb_onnx(te.ruta, f)
    p, c, _ = G.predecir(Fp)
    acc_p = float(np.mean(galeria.aplicar_rechazo(p, c, TAU, K) == te.y.to_numpy()))
    pmn_, cmn_, _ = lineas_base.predecir_mobilenet(mnet, te.ruta.tolist(), transform=f)
    acc_m = float(np.mean(galeria.aplicar_rechazo(pmn_, cmn_, tau_m, K) == te.y.to_numpy()))
    rob[nombre] = {"DINOv2 + coseno": acc_p, "MobileNetV3": acc_m}
R["robustez"] = rob
display(pd.DataFrame(rob).T.round(3))
figuras.barras_robustez(rob, f"Robustez en {SES_TEST} (aceptadas y correctas)", FIG / "robustez.png")

# %% [markdown]
# ## 10. Latencia (CPU de Colab)
#
# La latencia en el celular se mide en la app (`?diag=1`); esto es la referencia en servidor.

# %%
R["latencia_cpu"] = {
    **{f"DINOv2 ONNX {k}": metricas.latencia(exportar.latencia_ort(s)) for k, s in sesiones.items()},
    "MobileNetV3 PyTorch": metricas.latencia(lineas_base.latencia_torch_cpu(mnet)),
}
display(pd.DataFrame(R["latencia_cpu"]).T.round(1))

# %% [markdown]
# ## 11. Guardar resultados y archivos de la app

# %%
WEB = SAL / "web_modelo"
paridad_ruta = va.ruta.iloc[0]
meta = exportar.escribir_web(
    WEB, ruta_modelo, Xg, yg, CLASES, mejor["metodo_id"], int(mejor["k"]), TAU, V, paridad_ruta, None,
    extra=dict(metricas_prueba=dict(
        exactitud=res["principal"]["cerrado"]["exactitud"], f1_macro=res["principal"]["cerrado"]["f1_macro"],
        far=res["principal"]["abierto"]["far_negativos"])),
)
emb_par = exportar.embeddings_onnx(sesion, [str(WEB / "paridad.jpg")])[0]
exportar.escribir_paridad(WEB, emb_par)


def _json(o):
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


R["tau"] = TAU
R["metodo_desplegado"] = dict(variante=V, metodo=G.nombre(), aug=bool(mejor["aug"]), galeria=int(len(Xg)))
(SAL / "resultados.json").write_text(json.dumps(R, indent=1, default=_json, ensure_ascii=False), encoding="utf-8")

def _md(d):
    try:
        return d.to_markdown(index=False)
    except ImportError:
        return d.to_string(index=False)


lineas = ["# Resumen de resultados", "", f"Modelo desplegado: **{res['principal']['modelo']}**, τ = {TAU:.4f}", "",
          f"## Comparación en prueba ({SES_TEST})", "", _md(comp.round(3)), "",
          "## Conteo", "", tabla.to_string(), "",
          "## Trío de discos (confusiones, ambos sentidos)", "", pd.DataFrame(R["trio"]).to_string(), "",
          "## Robustez", "", pd.DataFrame(rob).T.round(3).to_string(), "",
          "## Latencia CPU", "", pd.DataFrame(R["latencia_cpu"]).T.round(1).to_string(), ""]
(SAL / "resumen.md").write_text("\n".join(lineas), encoding="utf-8")
print("\n".join(lineas))
print("Archivos de la app en:", WEB, "->", sorted(p.name for p in WEB.iterdir()))

# %% [markdown]
# ## 12. Subir el modelo al repo (opcional)
#
# Requiere un secreto de Colab llamado `GITHUB_TOKEN` (token *fine-grained* con permiso **Contents: Read and write**
# sobre el repo). Copia los archivos de la app a `web/public/modelo/` y los resultados a `resultados/`, hace commit y push;
# Vercel vuelve a desplegar solo. Si no tienes token: descarga `salidas/web_modelo/` de Drive y cópialo a mano.

# %%
SUBIR = EN_COLAB and not MODO_PRUEBA
if SUBIR:
    import shutil

    try:
        from google.colab import userdata

        token = userdata.get("GITHUB_TOKEN")
    except Exception as e:
        token = None
        print("Sin GITHUB_TOKEN:", e)
    if token:
        repo_dir = Path("/content/repo_push")
        if repo_dir.exists():
            shutil.rmtree(repo_dir)
        subprocess.run(["git", "clone", "-q", f"https://{token}@github.com/{REPO}.git", str(repo_dir)], check=True)
        dst = repo_dir / "web/public/modelo"
        dst.mkdir(parents=True, exist_ok=True)
        for f in WEB.iterdir():
            shutil.copy(f, dst / f.name)
        res_dir = repo_dir / "resultados"
        if res_dir.exists():
            shutil.rmtree(res_dir)
        shutil.copytree(FIG, res_dir / "figuras")
        for f in ("resultados.json", "resumen.md", "comparacion_prueba.csv", "conteo_por_clase.csv", "seleccion_validacion.csv"):
            shutil.copy(SAL / f, res_dir / f)
        cmds = [
            ["git", "-C", str(repo_dir), "config", "user.name", "Erwin Alejandro Ojeda Justiniano"],
            ["git", "-C", str(repo_dir), "config", "user.email", "OjedaErwin123@users.noreply.github.com"],
            ["git", "-C", str(repo_dir), "add", "-A"],
            ["git", "-C", str(repo_dir), "commit", "-q", "-m",
             f"Actualiza modelo entrenado y resultados (τ={TAU:.4f}, exactitud {SES_TEST}={res['principal']['cerrado']['exactitud']:.3f})"],
            ["git", "-C", str(repo_dir), "push", "-q"],
        ]
        for c in cmds:
            subprocess.run(c, check=True)
        print("Modelo y resultados subidos al repo.")
