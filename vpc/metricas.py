"""Métricas de conjunto cerrado y abierto.

Convención de índices: clases conocidas 0..K-1, "desconocido" = K.
  - Conjunto cerrado: solo imágenes de las K clases, sin rechazo (argmax).
  - Conjunto abierto: conocidas + negativos, con rechazo por umbral; los
    negativos tienen etiqueta verdadera K.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, roc_auc_score


def cerrado(y_true, y_pred, K: int) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return dict(
        exactitud=float(accuracy_score(y_true, y_pred)),
        f1_macro=float(f1_score(y_true, y_pred, labels=list(range(K)), average="macro", zero_division=0)),
        matriz=confusion_matrix(y_true, y_pred, labels=list(range(K))).tolist(),
    )


def abierto(y_true_conocidas, pred_conocidas, pred_negativos, K: int) -> dict:
    """pred_* ya con rechazo aplicado (K = 'no reconocido')."""
    yc, pc, pn = map(np.asarray, (y_true_conocidas, pred_conocidas, pred_negativos))
    y_all = np.concatenate([yc, np.full(len(pn), K)])
    p_all = np.concatenate([pc, pn])
    return dict(
        aceptadas_correctas=float(np.mean(pc == yc)) if len(yc) else float("nan"),
        rechazo_conocidas=float(np.mean(pc == K)) if len(yc) else float("nan"),
        error_aceptado=float(np.mean((pc != K) & (pc != yc))) if len(yc) else float("nan"),
        far_negativos=float(np.mean(pn != K)) if len(pn) else float("nan"),
        f1_macro_abierto=float(f1_score(y_all, p_all, labels=list(range(K + 1)), average="macro", zero_division=0)),
        matriz=confusion_matrix(y_all, p_all, labels=list(range(K + 1))).tolist(),
    )


def auroc(conf_conocidas, conf_negativos) -> float:
    """Separabilidad conocidas vs. negativos por el puntaje (independiente de τ)."""
    s = np.concatenate([conf_conocidas, conf_negativos])
    y = np.concatenate([np.ones(len(conf_conocidas)), np.zeros(len(conf_negativos))])
    if len(np.unique(y)) < 2:
        return float("nan")
    return float(roc_auc_score(y, s))


def latencia(tiempos_ms) -> dict:
    t = np.asarray(tiempos_ms, np.float64)
    return dict(media_ms=float(t.mean()), mediana_ms=float(np.median(t)), p95_ms=float(np.percentile(t, 95)), n=int(len(t)))
