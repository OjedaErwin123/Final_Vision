"""Constantes compartidas por el pipeline de Python y la app web.

Todo lo que afecte al preprocesamiento debe coincidir EXACTAMENTE con
web/src/preproceso.js; si cambias algo aquí, cámbialo allá y vuelve a correr
la prueba de paridad.
"""

CLASES = ["hdd25", "hdd35", "ssd25", "ram_ddr3", "psu"]
NOMBRES = {
    "hdd25": 'HDD 2.5"',
    "hdd35": 'HDD 3.5"',
    "ssd25": 'SSD 2.5"',
    "ram_ddr3": "RAM DDR3",
    "psu": "Fuente ATX",
}
CARPETA_NEGATIVOS = "negativos"
DESCONOCIDO = "no_reconocido"

# Split por sesión (nunca aleatorio: evita fuga entre fotos casi gemelas).
# Sesiones posibles; el notebook puede redefinir qué sesión va a cada conjunto.
SPLIT_POR_SESION = {"S1": "train", "S2": "train", "S3": "val", "S4": "test"}

# Entrada del modelo
TAM = 224                      # 224 = 16 parches de 14 px (ViT-S/14)
MEDIA = (0.485, 0.456, 0.406)  # normalización ImageNet (la usó DINOv2)
DESV = (0.229, 0.224, 0.225)

# Rechazo: tasa de aceptación falsa objetivo sobre negativos de validación
FAR_OBJETIVO = 0.05

EXTENSIONES = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
SEMILLA = 42
