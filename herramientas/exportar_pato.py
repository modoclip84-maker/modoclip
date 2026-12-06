"""Exporta las poses de Pato Clip a PNG transparentes para Remotion (estudio/public/personaje/).
Usa duck_layer del motor original: el pato NO se redibuja, es identico al de los Shorts.
Uso: python3 herramientas/exportar_pato.py [escala]   (escala por defecto 2 = 1200x1800 px, nitido en 1080p)"""
import os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
escala = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
sys.argv = sys.argv[:1]  # anim.py lee sys.argv[1] al importarse
from anim import duck_layer
from PIL import Image
out = os.path.join(RAIZ, "estudio", "public", "personaje"); os.makedirs(out, exist_ok=True)
POSES = ["stand", "press", "thumbs", "float", "cling", "sit", "flat", "run", "point", "jump"]
GESTOS = {"neutral": dict(mouth=0.0, brow=0.2), "habla": dict(mouth=0.7, brow=0.6), "enojado": dict(mouth=0.3, brow=1.0), "triste": dict(mouth=0.0, brow=-0.5)}
n = 0
for p in POSES:
    for g, kw in GESTOS.items():
        im = duck_layer(p, t=0.0, **kw)
        if escala != 1: im = im.resize((int(im.width * escala), int(im.height * escala)), Image.LANCZOS)
        im.save(os.path.join(out, f"pato_{p}_{g}.png"), optimize=True); n += 1
print(f"ok {n} poses en {out} (cadera en x=50%, y={620/900:.4f} del alto)")
