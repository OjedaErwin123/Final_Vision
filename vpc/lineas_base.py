"""Líneas base para comparar con DINOv2 + coseno.

1. Sonda lineal softmax sobre los MISMOS embeddings DINOv2: aísla la
   pregunta "¿rechazar por similitud coseno o por probabilidad softmax?"
   con las características fijas.
2. MobileNetV3-Large con fine-tuning (transfer learning clásico, CNN).
3. CLIP zero-shot: sin ninguna foto propia, solo descripciones de texto.
   Mide cuánto aporta el dataset propio.

Para todas, el puntaje de confianza es la probabilidad máxima (MSP,
Hendrycks y Gimpel, 2017) y el rechazo usa el mismo umbral por FAR.
"""
from __future__ import annotations

import copy
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

from .config import SEMILLA, TAM
from .preproceso import cargar_imagen, normalizar, recorte_cuadrado


def _disp():
    return "cuda" if torch.cuda.is_available() else "cpu"


# ------------------------------------------------------------------ 1. sonda
def entrenar_sonda(Xtr, ytr, Xva, yva, K, lr=1e-2, wd=1e-4, epocas=300, paciencia=30):
    """Regresión logística multinomial (capa lineal + entropía cruzada).

    Devuelve (modelo, curvas). Parada temprana por pérdida de validación.
    """
    torch.manual_seed(SEMILLA)
    Xtr_t, ytr_t = torch.tensor(Xtr), torch.tensor(ytr, dtype=torch.long)
    Xva_t, yva_t = torch.tensor(Xva), torch.tensor(yva, dtype=torch.long)
    m = nn.Linear(Xtr.shape[1], K)
    opt = torch.optim.Adam(m.parameters(), lr=lr, weight_decay=wd)
    curvas = {k: [] for k in ("perdida_train", "perdida_val", "exact_train", "exact_val")}
    mejor, mejor_estado, sin_mejora = np.inf, None, 0
    for _ in range(epocas):
        m.train()
        opt.zero_grad()
        out = m(Xtr_t)
        loss = F.cross_entropy(out, ytr_t)
        loss.backward()
        opt.step()
        m.eval()
        with torch.no_grad():
            ova = m(Xva_t)
            lva = F.cross_entropy(ova, yva_t).item()
        curvas["perdida_train"].append(loss.item())
        curvas["perdida_val"].append(lva)
        curvas["exact_train"].append((out.argmax(1) == ytr_t).float().mean().item())
        curvas["exact_val"].append((ova.argmax(1) == yva_t).float().mean().item())
        if lva < mejor - 1e-4:
            mejor, mejor_estado, sin_mejora = lva, copy.deepcopy(m.state_dict()), 0
        else:
            sin_mejora += 1
            if sin_mejora >= paciencia:
                break
    m.load_state_dict(mejor_estado)
    return m.eval(), curvas


@torch.no_grad()
def predecir_softmax(modelo, X):
    p = F.softmax(modelo(torch.tensor(X)), dim=1).numpy()
    return p.argmax(1), p.max(1), p


# ---------------------------------------------------------- 2. MobileNetV3
class _DatasetImagenes(torch.utils.data.Dataset):
    """Precarga cada foto recortada a 256 px (rápido en Colab)."""

    def __init__(self, rutas, etiquetas, entrenamiento: bool):
        from torchvision.transforms import v2 as T

        self.imgs = [recorte_cuadrado(cargar_imagen(r)).resize((256, 256), Image.BOX) for r in rutas]
        self.y = list(etiquetas)
        self.entrenamiento = entrenamiento
        # Sin RandomResizedCrop: el zoom aleatorio borraría la pista de escala relativa
        self.aug = T.Compose([
            T.RandomHorizontalFlip(),
            T.RandomRotation(15, fill=128),
            T.ColorJitter(0.3, 0.3, 0.2, 0.02),
        ])

    def __len__(self):
        return len(self.imgs)

    def __getitem__(self, i):
        img = self.imgs[i]
        if self.entrenamiento:
            img = self.aug(img)
        img = img.resize((TAM, TAM), Image.BOX)
        return torch.from_numpy(normalizar(img)), self.y[i]


def crear_mobilenet(K: int, preentrenada: bool = True):
    from torchvision.models import MobileNet_V3_Large_Weights, mobilenet_v3_large

    m = mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.DEFAULT if preentrenada else None)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, K)
    return m


def entrenar_mobilenet(rutas_tr, ytr, rutas_va, yva, K, epocas=15, lr=3e-4, lote=32, preentrenada=True):
    """Fine-tuning completo con AdamW + coseno; guarda el mejor por exactitud de validación."""
    torch.manual_seed(SEMILLA)
    disp = _disp()
    dl_tr = torch.utils.data.DataLoader(_DatasetImagenes(rutas_tr, ytr, True), batch_size=lote, shuffle=True)
    dl_va = torch.utils.data.DataLoader(_DatasetImagenes(rutas_va, yva, False), batch_size=lote)
    m = crear_mobilenet(K, preentrenada).to(disp)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epocas)
    curvas = {k: [] for k in ("perdida_train", "perdida_val", "exact_train", "exact_val")}
    mejor, mejor_estado = -1.0, None
    for _ in range(epocas):
        m.train()
        tot, ok, n = 0.0, 0, 0
        for x, y in dl_tr:
            x, y = x.to(disp), y.to(disp)
            opt.zero_grad()
            out = m(x)
            loss = F.cross_entropy(out, y)
            loss.backward()
            opt.step()
            tot += loss.item() * len(y)
            ok += (out.argmax(1) == y).sum().item()
            n += len(y)
        sched.step()
        lva, ova, nva = _evaluar(m, dl_va, disp)
        curvas["perdida_train"].append(tot / n)
        curvas["exact_train"].append(ok / n)
        curvas["perdida_val"].append(lva)
        curvas["exact_val"].append(ova)
        if ova > mejor:
            mejor, mejor_estado = ova, copy.deepcopy(m.state_dict())
    m.load_state_dict(mejor_estado)
    return m.eval(), curvas


@torch.no_grad()
def _evaluar(m, dl, disp):
    m.eval()
    tot, ok, n = 0.0, 0, 0
    for x, y in dl:
        x, y = x.to(disp), y.to(disp)
        out = m(x)
        tot += F.cross_entropy(out, y, reduction="sum").item()
        ok += (out.argmax(1) == y).sum().item()
        n += len(y)
    return tot / max(n, 1), ok / max(n, 1), n


@torch.no_grad()
def predecir_mobilenet(m, rutas, transform=None, lote=32):
    disp = _disp()
    m = m.to(disp).eval()
    probs = []
    for i in range(0, len(rutas), lote):
        xs = []
        for r in rutas[i : i + lote]:
            img = cargar_imagen(r)
            if transform is not None:
                img = transform(img)
            xs.append(normalizar(recorte_cuadrado(img).resize((TAM, TAM), Image.BOX)))
        probs.append(F.softmax(m(torch.from_numpy(np.stack(xs)).to(disp)), 1).cpu().numpy())
    p = np.concatenate(probs)
    return p.argmax(1), p.max(1), p


def latencia_torch_cpu(m, repeticiones=30):
    m = copy.deepcopy(m).cpu().eval()
    x = torch.randn(1, 3, TAM, TAM)
    t = []
    with torch.no_grad():
        for i in range(repeticiones + 5):
            t0 = time.perf_counter()
            m(x)
            if i >= 5:
                t.append((time.perf_counter() - t0) * 1000)
    return t


# -------------------------------------------------------------- 3. CLIP
PROMPTS = {
    "hdd25": ["a photo of a 2.5 inch laptop hard disk drive", "a small silver laptop HDD"],
    "hdd35": ["a photo of a 3.5 inch desktop hard disk drive", "a large silver desktop HDD"],
    "ssd25": ["a photo of a 2.5 inch SATA solid state drive", "a black SSD drive"],
    "ram_ddr3": ["a photo of a DDR3 RAM memory module", "a computer memory stick"],
    "psu": ["a photo of an ATX computer power supply unit", "a PC power supply"],
}
CLIP_MEDIA = (0.48145466, 0.4578275, 0.40821073)
CLIP_DESV = (0.26862954, 0.26130258, 0.27577711)
MODELO_CLIP = "openai/clip-vit-base-patch32"


def cargar_clip(nombre=MODELO_CLIP):
    from transformers import CLIPModel, CLIPTokenizer

    return CLIPModel.from_pretrained(nombre).eval(), CLIPTokenizer.from_pretrained(nombre)


def _proyeccion(salida):
    """transformers 4.x devuelve un tensor; 5.x un objeto con pooler_output proyectado."""
    return salida if isinstance(salida, torch.Tensor) else salida.pooler_output


@torch.no_grad()
def clip_texto(modelo, tokenizador, clases):
    """Un vector de texto por clase: promedio normalizado de sus prompts."""
    filas = []
    for c in clases:
        tok = tokenizador(PROMPTS[c], padding=True, return_tensors="pt")
        t = F.normalize(_proyeccion(modelo.get_text_features(**tok)), dim=-1).mean(0)
        filas.append(F.normalize(t, dim=-1))
    return torch.stack(filas)


@torch.no_grad()
def clip_predecir(modelo, T, rutas, lote=32):
    disp = _disp()
    modelo = modelo.to(disp)
    T = T.to(disp)
    probs = []
    for i in range(0, len(rutas), lote):
        xs = [normalizar(recorte_cuadrado(cargar_imagen(r)).resize((TAM, TAM), Image.BOX), CLIP_MEDIA, CLIP_DESV)
              for r in rutas[i : i + lote]]
        im = F.normalize(_proyeccion(modelo.get_image_features(pixel_values=torch.from_numpy(np.stack(xs)).to(disp))), dim=-1)
        escala = modelo.logit_scale.exp()
        probs.append(F.softmax(escala * im @ T.T, 1).cpu().numpy())
    p = np.concatenate(probs)
    return p.argmax(1), p.max(1), p
