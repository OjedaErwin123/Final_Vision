import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["mathtext.fontset"] = "cm"

EQ = {
 "atencion": r"\mathrm{Atención}(Q,K,V)=\mathrm{softmax}\left(\frac{QK^{\top}}{\sqrt{d_k}}\right)V",
 "softmax": r"p(y=k\mid x)=\frac{e^{z_k}}{\sum_{j=1}^{K} e^{z_j}}",
 "entropia": r"\mathcal{L}_{\mathrm{EC}}=-\frac{1}{N}\sum_{i=1}^{N}\log p(y_i\mid x_i)",
 "dino": r"\mathcal{L}_{\mathrm{DINO}}=-\sum_{x\in\{x_1^g,x_2^g\}}\ \sum_{x'\neq x} P_t(x)^{\top}\log P_s(x')",
 "coseno": r"\cos(\mathbf{a},\mathbf{b})=\frac{\mathbf{a}\cdot\mathbf{b}}{\Vert\mathbf{a}\Vert\,\Vert\mathbf{b}\Vert}=\mathbf{a}\cdot\mathbf{b}\quad\mathrm{si}\ \Vert\mathbf{a}\Vert=\Vert\mathbf{b}\Vert=1",
 "proto": r"s_c(\mathbf{q})=\mathbf{q}\cdot\frac{\mathbf{\mu}_c}{\Vert\mathbf{\mu}_c\Vert},\qquad \mathbf{\mu}_c=\frac{1}{N_c}\sum_{i:\,y_i=c} f(x_i)",
 "knn": r"s_c(\mathbf{q})=\frac{1}{k}\sum_{\mathbf{g}\in\mathcal{N}_k^{c}(\mathbf{q})}\mathbf{q}\cdot\mathbf{g}",
 "decision": r"\hat{y}(\mathbf{q})=\arg\max_c\ s_c(\mathbf{q})\ \ \mathrm{si}\ \ \max_c\, s_c(\mathbf{q})\geq\tau;\quad \mathrm{si\ no:\ no\ reconocido}",
 "tau": r"\tau^{*}=\min\left\{t:\ \frac{1}{|\mathcal{N}|}\sum_{n\in\mathcal{N}}\mathbf{1}\left[s(n)\geq t\right]\leq\alpha\right\},\quad \alpha=0.05",
 "proyeccion": r"s=f\,\frac{S}{Z}",
 "f1": r"F1_{\mathrm{macro}}=\frac{1}{K}\sum_{k=1}^{K}\frac{2\,P_k R_k}{P_k+R_k}",
 "cuantizacion": r"q=\mathrm{round}\left(\frac{w}{s}\right),\qquad \hat{w}=s\,q,\qquad q\in\{-128,\dots,127\}",
 "far": r"\mathrm{FAR}=\frac{|\{n\in\mathcal{N}_{\mathrm{prueba}}:\ \max_c s_c(n)\geq\tau\}|}{|\mathcal{N}_{\mathrm{prueba}}|}",
}
for k, tex in EQ.items():
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${tex}$", fontsize=15)
    fig.savefig(f"assets/eq_{k}.png", dpi=300, bbox_inches="tight", pad_inches=0.04, transparent=False, facecolor="white")
    plt.close(fig)

# ---- diagrama de arquitectura
fig, ax = plt.subplots(figsize=(11, 6.2)); ax.set_xlim(0, 110); ax.set_ylim(0, 62); ax.axis("off")
def caja(x, y, w, h, txt, fc="#e0f2fe", ec="#0369a1", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.5", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w/2, y + h/2, txt, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal", wrap=True)
def grupo(x, y, w, h, titulo, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=2", fc="none", ec=ec, lw=1.6, ls="--"))
    ax.text(x + 1.5, y + h - 1.5, titulo, ha="left", va="top", fontsize=10, weight="bold", color=ec)
def flecha(x1, y1, x2, y2, txt="", col="#334155"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.4))
    if txt: ax.text((x1+x2)/2, (y1+y2)/2 + 1.2, txt, ha="center", fontsize=7.5, color=col)

grupo(1, 30, 70, 31, "CLIENTE: navegador del teléfono (todo se ejecuta en el dispositivo)", "#0369a1")
caja(4, 46, 13, 8, "Cámara /\narchivo\n(R2)")
caja(21, 46, 15, 8, "Preproceso JS\nrecorte + BOX 224\n(bit a bit = Pillow)")
caja(40, 46, 15, 8, "ONNX Runtime Web\nDINOv2 ViT-S/14\nint8 (WASM)")
caja(40, 33, 15, 8, "Búsqueda coseno\nk-NN / prototipo\ns ≥ τ ? (R5)")
caja(21, 33, 15, 8, "Interfaz\nficha + confianza\no 'no reconocido'")
caja(4, 33, 13, 8, "Escanear\notro producto\n(R6)")
flecha(17, 50, 21, 50); flecha(36, 50, 40, 50); flecha(47.5, 46, 47.5, 41.6); ax.text(48.5, 43.6, "embedding", fontsize=7.5, color="#334155")
flecha(40, 37, 36, 37); flecha(21, 37, 17, 37); flecha(10.5, 41, 10.5, 46)

grupo(75, 30, 34, 31, "SERVIDOR: Vercel (HTTPS)", "#7c3aed")
caja(78, 49, 28, 6, "encoder.onnx (≈23 MB)", "#ede9fe", "#7c3aed")
caja(78, 41, 28, 6, "galeria.bin + galeria.json\n(embeddings de referencia, τ)", "#ede9fe", "#7c3aed")
caja(78, 33, 28, 6, "fichas.json (base de fichas, R4)", "#ede9fe", "#7c3aed")
flecha(78, 52, 55, 51, "descarga única", "#7c3aed"); flecha(78, 44, 55, 38, "", "#7c3aed"); ax.plot([77.6, 66, 28.5], [35.5, 31.4, 31.4], color="#7c3aed", lw=1.4); flecha(28.5, 31.4, 28.5, 32.6, "", "#7c3aed")

grupo(1, 1, 108, 25, "ENTRENAMIENTO (fuera de línea): Google Colab + Google Drive + GitHub", "#15803d")
caja(4, 6, 14, 12, "Fotos propias\nS1–S4 en Drive\n(R7)", "#dcfce7", "#15803d")
caja(22, 6, 17, 12, "Embeddings DINOv2\n+ selección en\nvalidación (S3)", "#dcfce7", "#15803d")
caja(43, 6, 17, 12, "Umbral τ con\nnegativos\n(FAR ≤ 5 %)", "#dcfce7", "#15803d")
caja(64, 6, 17, 12, "Exportar ONNX\n+ int8 + paridad\n+ prueba en S4", "#dcfce7", "#15803d")
caja(85, 6, 21, 12, "git push\nweb/public/modelo\n→ Vercel redespliega", "#dcfce7", "#15803d")
for a, b in [(18, 22), (39, 43), (60, 64), (81, 85)]: flecha(a, 12, b, 12, "", "#15803d")
flecha(95.5, 18, 92, 33, "", "#15803d")
fig.savefig("assets/arquitectura.png", dpi=220, bbox_inches="tight", facecolor="white"); plt.close(fig)
print("ok")