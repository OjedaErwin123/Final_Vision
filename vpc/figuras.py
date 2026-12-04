"""Figuras para el informe (PNG, 200 dpi, etiquetas en español)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import roc_curve

from .preproceso import a_cuadrado, cargar_imagen

plt.rcParams.update({
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 10, "axes.titlesize": 11,
})
AZUL, NARANJA, GRIS = "#2a6fdb", "#e07a1f", "#8a8a8a"


def _guardar(fig, ruta):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta)
    plt.close(fig)
    return str(ruta)


def matriz_confusion(m, filas, columnas, titulo, ruta):
    """Normalizada por fila (recall), con el conteo absoluto anotado."""
    m = np.asarray(m, float)
    norm = m / np.clip(m.sum(1, keepdims=True), 1, None)
    fig, ax = plt.subplots(figsize=(1.0 + 0.85 * len(columnas), 0.8 + 0.7 * len(filas)))
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            ax.text(j, i, f"{int(m[i, j])}\n{norm[i, j]:.0%}", ha="center", va="center", fontsize=8,
                    color="white" if norm[i, j] > 0.55 else "black")
    ax.set_xticks(range(len(columnas)), columnas, rotation=35, ha="right")
    ax.set_yticks(range(len(filas)), filas)
    ax.set_xlabel("Predicción")
    ax.set_ylabel("Clase verdadera")
    ax.set_title(titulo)
    for s in ax.spines.values():
        s.set_visible(False)
    return _guardar(fig, ruta)


def curvas_entrenamiento(curvas, titulo, ruta):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
    ep = np.arange(1, len(curvas["perdida_train"]) + 1)
    a1.plot(ep, curvas["perdida_train"], color=AZUL, label="entrenamiento")
    a1.plot(ep, curvas["perdida_val"], color=NARANJA, label="validación")
    a1.set_xlabel("Época")
    a1.set_ylabel("Entropía cruzada")
    a1.legend(frameon=False)
    a2.plot(ep, curvas["exact_train"], color=AZUL, label="entrenamiento")
    a2.plot(ep, curvas["exact_val"], color=NARANJA, label="validación")
    a2.set_xlabel("Época")
    a2.set_ylabel("Exactitud")
    a2.set_ylim(0, 1.02)
    fig.suptitle(titulo)
    return _guardar(fig, ruta)


def rechazo(conf_conocidas, conf_negativos, tau, titulo, ruta, etiqueta_puntaje="similitud coseno máxima"):
    """Histograma de puntajes conocidas vs. negativos con τ, y curva ROC."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
    bins = np.linspace(min(np.min(conf_conocidas), np.min(conf_negativos)), max(np.max(conf_conocidas), np.max(conf_negativos)), 30)
    a1.hist(conf_conocidas, bins=bins, alpha=0.7, color=AZUL, label="piezas conocidas")
    a1.hist(conf_negativos, bins=bins, alpha=0.7, color=NARANJA, label="objetos ajenos")
    a1.axvline(tau, color="black", ls="--", lw=1)
    a1.text(tau, a1.get_ylim()[1] * 0.95, f"τ = {tau:.3f} ", va="top", ha="right", fontsize=9)
    a1.set_xlabel(etiqueta_puntaje)
    a1.set_ylabel("Imágenes")
    a1.legend(frameon=False, fontsize=8)
    y = np.r_[np.ones(len(conf_conocidas)), np.zeros(len(conf_negativos))]
    fpr, tpr, _ = roc_curve(y, np.r_[conf_conocidas, conf_negativos])
    a2.plot(fpr, tpr, color=AZUL)
    a2.plot([0, 1], [0, 1], color=GRIS, ls=":", lw=1)
    far = np.mean(np.asarray(conf_negativos) >= tau)
    tar = np.mean(np.asarray(conf_conocidas) >= tau)
    a2.scatter([far], [tar], color="black", zorder=3)
    a2.annotate(f"τ: FAR {far:.0%}, aceptación {tar:.0%}", (far, tar), xytext=(12, -4), textcoords="offset points", fontsize=8,
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
    a2.set_xlabel("Tasa de aceptación falsa (negativos)")
    a2.set_ylabel("Tasa de aceptación (conocidas)")
    fig.suptitle(titulo)
    return _guardar(fig, ruta)


def galeria_errores(rutas, verdaderas, predichas, confs, titulo, ruta, max_n=12):
    n = min(len(rutas), max_n)
    if n == 0:
        return None
    cols = min(4, n)
    filas = int(np.ceil(n / cols))
    fig, axs = plt.subplots(filas, cols, figsize=(2.6 * cols, 2.9 * filas), squeeze=False)
    for ax in axs.flat:
        ax.axis("off")
    for ax, r, v, p, c in zip(axs.flat, rutas[:n], verdaderas, predichas, confs):
        ax.imshow(a_cuadrado(cargar_imagen(r), 256))
        ax.set_title(f"real: {v}\npred: {p} ({c:.2f})", fontsize=8)
    fig.suptitle(titulo)
    return _guardar(fig, ruta)


def barras_robustez(tabla, titulo, ruta):
    """tabla: {condición: {modelo: exactitud}}"""
    conds = list(tabla)
    modelos = list(next(iter(tabla.values())))
    x = np.arange(len(conds))
    w = 0.8 / len(modelos)
    fig, ax = plt.subplots(figsize=(9, 3.4))
    colores = [AZUL, NARANJA, GRIS, "#3a9d5d"]
    for i, m in enumerate(modelos):
        ax.bar(x + i * w - 0.4 + w / 2, [tabla[c][m] for c in conds], w, label=m, color=colores[i % 4])
    ax.set_xticks(x, conds, rotation=20, ha="right")
    ax.set_ylabel("Aceptadas y correctas")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title(titulo)
    return _guardar(fig, ruta)


def seleccion_k(resultados, titulo, ruta):
    """resultados: lista de dicts con variante, metodo, aug, f1_val."""
    fig, ax = plt.subplots(figsize=(7, 3.2))
    etiquetas = [f"{r['variante']}\n{r['metodo']}{' +aug' if r['aug'] else ''}" for r in resultados]
    ax.bar(range(len(resultados)), [r["f1_abierto_val"] for r in resultados], color=AZUL)
    ax.set_xticks(range(len(resultados)), etiquetas, fontsize=7, rotation=60, ha="right")
    ax.set_ylabel("F1 macro abierto (validación)")
    ax.set_ylim(0, 1.05)
    ax.set_title(titulo)
    return _guardar(fig, ruta)
