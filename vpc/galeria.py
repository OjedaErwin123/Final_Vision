"""Clasificación por similitud coseno contra una galería, y umbral de rechazo.

Con embeddings L2-normalizados, cos(a, b) = a·b. Para una consulta q:
  - prototipo: s_c(q) = q · μ_c / ||μ_c||, con μ_c la media de la clase c.
  - k-NN:      s_c(q) = promedio de las k mayores similitudes q·g, g ∈ clase c.
Predicción: ĉ = argmax_c s_c(q); puntaje de confianza s(q) = max_c s_c(q).

Rechazo: si s(q) < τ, la app responde "producto no reconocido". A
diferencia de la probabilidad softmax (que siempre reparte 1 entre las
clases conocidas), s(q) es una distancia geométrica: un objeto ajeno cae
lejos de TODAS las referencias y su puntaje baja.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class GaleriaCoseno:
    metodo: str = "knn"     # "knn" | "proto"
    k: int = 1
    clases: list[str] = field(default_factory=list)

    def ajustar(self, X: np.ndarray, y: np.ndarray, clases: list[str]):
        self.clases = list(clases)
        self.X = np.asarray(X, np.float32)
        self.y = np.asarray(y)
        protos = np.stack([self.X[self.y == i].mean(0) for i in range(len(clases))])
        self.protos = protos / np.linalg.norm(protos, axis=1, keepdims=True)
        return self

    def puntajes(self, Q: np.ndarray) -> np.ndarray:
        """(n_consultas, n_clases) de similitudes coseno."""
        Q = np.asarray(Q, np.float32)
        if self.metodo == "proto":
            return Q @ self.protos.T
        S = Q @ self.X.T
        out = np.empty((len(Q), len(self.clases)), np.float32)
        for i in range(len(self.clases)):
            Si = S[:, self.y == i]
            k = min(self.k, Si.shape[1])
            out[:, i] = -np.sort(-Si, axis=1)[:, :k].mean(1)
        return out

    def predecir(self, Q: np.ndarray):
        P = self.puntajes(Q)
        return P.argmax(1), P.max(1), P

    def nombre(self) -> str:
        return "prototipo" if self.metodo == "proto" else f"{self.k}-NN"


def umbral_por_far(puntajes_negativos: np.ndarray, far: float) -> float:
    """τ más bajo tal que la fracción de negativos con puntaje >= τ sea <= far.

    Se aceptan floor(far·n) negativos: τ queda justo por encima del
    siguiente puntaje más alto. Con n negativos, la resolución de la FAR es
    1/n (con 75 negativos, 1.3 puntos porcentuales).
    """
    # Se trabaja en float32 (la precisión de los puntajes): si τ se subiera en
    # float64, al compararlo contra un array float32 numpy lo redondearía de
    # vuelta al valor del negativo y lo aceptaría.
    s = np.sort(np.asarray(puntajes_negativos, np.float32))[::-1]
    if len(s) == 0:
        raise ValueError("Se necesitan negativos para calibrar el umbral")
    permitidos = int(np.floor(far * len(s) + 1e-9))
    if permitidos >= len(s):
        return float(s[-1])
    return float(np.nextafter(s[permitidos], np.float32(np.inf)))


def aplicar_rechazo(pred: np.ndarray, conf: np.ndarray, tau: float, desconocido: int) -> np.ndarray:
    pred = np.asarray(pred).copy()
    pred[np.asarray(conf) < tau] = desconocido
    return pred
