"""Hoja de control: gestos de manos, emociones de cuerpo completo y fases del salto."""
import sys, os, math
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/hoja.png"; sys.argv = ["x", "nosubs"]; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "motor"))
from PIL import Image, ImageDraw, ImageFont
from anim import duck_layer, ANTON
from acciones import GESTOS, EMOCIONES, emocion, Salto
F = ImageFont.truetype(ANTON, 34)
def celda(lay, txt):
    c = Image.new("RGBA", (360, 520), (235, 240, 245, 255)); lay = lay.resize((300, 450))
    c.alpha_composite(lay, (30, 30)); ImageDraw.Draw(c).text((12, 470), txt, font=F, fill=(20, 20, 24)); return c
celdas = []
for g in ("abierta", "puno", "senalar", "pulgar", "uno", "dos", "tres", "garra"):
    ang = 0.0 if g == "pulgar" else -0.5
    rig = {"brazos": {"der": {"mano": (450, 430), "ang": ang, "dedos": GESTOS[g]}}}
    lay = duck_layer("stand", t=0.4, rig=rig).crop((150, 280, 600, 730)).resize((600, 600))
    c = Image.new("RGBA", (360, 520), (235, 240, 245, 255)); c.alpha_composite(lay.resize((360, 360)), (0, 60))
    ImageDraw.Draw(c).text((12, 470), g, font=F, fill=(20, 20, 24)); celdas.append(c)
for e in EMOCIONES:
    r = emocion(e, 0.8); brow = r.pop("brow"); r.pop("temblor", None); r.pop("ritmo", None)
    celdas.append(celda(duck_layer("stand", brow=brow, t=0.8, mouth=0.5 if e in ("alegria", "sorpresa", "entusiasmo") else 0, rig=r), e))
s = Salto(0.0)
for tt in (0.11, 0.22, 0.3, 0.5, 0.77, 0.82, 0.95):
    st = s.estado(tt)
    celdas.append(celda(duck_layer("stand", t=tt, rig=dict(baja=st["baja"], squash=st["squash"], recoger=st["recoger"])), f"salto {tt:.2f}"))
cols = 7; rows = math.ceil(len(celdas) / cols)
hoja = Image.new("RGB", (cols * 360, rows * 520), "white")
for i, c in enumerate(celdas): hoja.paste(c.convert("RGB"), ((i % cols) * 360, (i // cols) * 520))
hoja.save(OUT)
