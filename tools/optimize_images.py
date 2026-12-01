#!/usr/bin/env python3
"""Genera variantes WebP responsive en imgs/w/ y el manifiesto imgs/w/manifest.json.
Requiere Pillow (solo para ejecutar este script; la web NO lo necesita).
Uso:  python3 tools/optimize_images.py            (procesa las fotos de la lista PHOTOS)
Para añadir una foto nueva: copia el .jpg a imgs/, añade su nombre a PHOTOS y ejecuta el script."""
import json, os
from PIL import Image, ImageOps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, "imgs"), os.path.join(ROOT, "imgs", "w")
# nombre: anchura máxima útil (las verticales se muestran estrechas; las panorámicas, a ancho completo)
PHOTOS = {"australia_grupo":1200, "goldcoast_pool":1600, "biomec":800, "clinic_explicacion":800,
          "clinic_simone":800, "sergio":800, "tenerife":800, "reto_llegada":800,
          "clinic_grupo":1200, "reto_con_alberto":800}
WIDTHS = [480, 800, 1200, 1600]
os.makedirs(OUT, exist_ok=True)
manifest = {}
for name, cap in PHOTOS.items():
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name + ".jpg"))).convert("RGB")
    W, H = im.size
    variants = []
    sizes = sorted({min(w, W, cap) for w in WIDTHS if w <= cap} | {min(W, cap)})
    for w in sizes:                # nunca se amplía una foto
        h = round(H * w / W)
        f = f"{name}-{w}.webp"
        im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, f), "WEBP", quality=78, method=6)
        variants.append({"file": f, "w": w, "h": h})
    manifest[name] = variants
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
tot = sum(os.path.getsize(os.path.join(OUT, v["file"])) for vs in manifest.values() for v in vs)
print(f"{len(manifest)} fotos, {tot//1024} KB en WebP")
