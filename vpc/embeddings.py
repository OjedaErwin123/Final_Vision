"""Codificador DINOv2 y extracción de embeddings.

El modelo principal NO se entrena: DINOv2 (auto-supervisado) ya produce
representaciones donde imágenes del mismo objeto quedan cerca en coseno.
Lo que "aprendemos" es la galería de referencia y el umbral de rechazo.

Variantes de embedding (se elige en validación):
  - "cls":      token CLS de la última capa (384-d)
  - "cls_mean": [CLS ; promedio de tokens de parche] (768-d), la misma
                representación que usa el protocolo de evaluación lineal
                de DINOv2; el promedio de parches conserva más detalle local.
"""
from __future__ import annotations

from typing import Callable, Iterable

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import TAM
from .preproceso import a_cuadrado, cargar_imagen, normalizar

VARIANTES = ("cls", "cls_mean")
MODELO_HF = "facebook/dinov2-small"


def cargar_dinov2(nombre: str = MODELO_HF, aleatorio: bool = False):
    """Carga DINOv2 ViT-S/14 de Hugging Face (o con pesos aleatorios para tests)."""
    from transformers import Dinov2Config, Dinov2Model

    if aleatorio:
        cfg = Dinov2Config(
            hidden_size=384, num_hidden_layers=12, num_attention_heads=6,
            intermediate_size=1536, image_size=518, patch_size=14,
        )
        cfg._attn_implementation = "eager"
        return Dinov2Model(cfg).eval()
    return Dinov2Model.from_pretrained(nombre, attn_implementation="eager").eval()


class EncoderDinov2(nn.Module):
    """Imagen normalizada (B,3,224,224) -> embedding L2-normalizado.

    Fija las posiciones para 224x224: DINOv2 se entrenó a 518 px (37x37
    parches) y transformers las interpola con bicúbica en cada llamada; al
    exportar a ONNX eso agrega un Resize cúbico innecesario al grafo. Aquí se
    interpolan UNA vez y se guardan como constante.
    """

    def __init__(self, hf_model, variante: str = "cls", tam: int = TAM):
        super().__init__()
        if variante not in VARIANTES:
            raise ValueError(f"variante debe ser una de {VARIANTES}")
        self.m = hf_model
        self.variante = variante
        emb = self.m.embeddings
        n = (tam // 14) ** 2
        with torch.no_grad():
            dummy = torch.zeros(1, n + 1, emb.position_embeddings.shape[-1])
            fijas = emb.interpolate_pos_encoding(dummy, tam, tam).detach().clone()
        self.register_buffer("pos_fijas", fijas)
        emb.interpolate_pos_encoding = lambda e, h, w: self.pos_fijas

    def tokens(self, x: torch.Tensor) -> torch.Tensor:
        return self.m(pixel_values=x).last_hidden_state  # (B, 1+N, D), ya con LayerNorm

    @staticmethod
    def agrupar(h: torch.Tensor, variante: str) -> torch.Tensor:
        cls = h[:, 0]
        f = cls if variante == "cls" else torch.cat([cls, h[:, 1:].mean(1)], dim=-1)
        return F.normalize(f, dim=-1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.agrupar(self.tokens(x), self.variante)


def _lotes(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i : i + n]


@torch.no_grad()
def extraer(
    encoder: EncoderDinov2,
    rutas: Iterable[str],
    transform: Callable | None = None,
    lote: int = 32,
    dispositivo: str | None = None,
) -> dict[str, np.ndarray]:
    """Devuelve {'cls': (N,384), 'cls_mean': (N,768)} en una sola pasada.

    transform: función opcional PIL->PIL aplicada ANTES del recorte (para
    aumentos o perturbaciones de robustez).
    """
    dispositivo = dispositivo or ("cuda" if torch.cuda.is_available() else "cpu")
    encoder = encoder.to(dispositivo).eval()
    salida = {v: [] for v in VARIANTES}
    rutas = list(rutas)
    for grupo in _lotes(rutas, lote):
        xs = []
        for r in grupo:
            img = cargar_imagen(r) if isinstance(r, str) else r
            if transform is not None:
                img = transform(img)
            xs.append(normalizar(a_cuadrado(img)))
        h = encoder.tokens(torch.from_numpy(np.stack(xs)).to(dispositivo))
        for v in VARIANTES:
            salida[v].append(EncoderDinov2.agrupar(h, v).float().cpu().numpy())
    return {v: np.concatenate(s) if s else np.zeros((0, 1), np.float32) for v, s in salida.items()}
