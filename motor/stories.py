"""3 historias nuevas de Pato Clip stickman, animadas por codigo (gratis), narradas en subtitulos."""
import math, random, subprocess, sys, wave
import numpy as np
ARGS = sys.argv[1:]
sys.argv = ["anim.py", "nosubs"]
import anim
from anim import (W, H, FPS, BLACK, WHITE, ORANGE, CYAN, duck_layer, paste, stick, car, dog, grad, camera, ease, lerp, BG)
from PIL import Image, ImageDraw, ImageFont

from anim import ANTON
AF = ANTON
def F(sz): return ImageFont.truetype(AF, sz)
YEL = (255, 230, 40)

def ctext(d, txt, y, sz, fill=WHITE, stroke=10, x=None):
    f = F(sz); bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    tw = bb[2] - bb[0]
    if tw > W - 60:
        f = F(int(sz * (W - 60) / tw)); bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke); tw = bb[2] - bb[0]
    d.text(((W - tw) / 2 if x is None else x, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLACK)

def space_bg(t):
    im = grad((5, 8, 25), (20, 15, 50)); d = ImageDraw.Draw(im)
    rng = random.Random(9)
    for _ in range(160):
        x, y = rng.randint(0, W), rng.randint(0, H); r = rng.choice([2, 3, 4])
        tw = 0.6 + 0.4 * math.sin(t * 3 + x)
        c = int(255 * tw); d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, c))
    return im

def earth(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, 110, 210), outline=BLACK, width=10)
    for (ox, oy, rx, ry) in [(-0.35, -0.3, 0.32, 0.22), (0.25, 0.1, 0.28, 0.35), (-0.2, 0.45, 0.2, 0.12), (0.45, -0.45, 0.15, 0.1)]:
        d.ellipse([cx + (ox - rx) * r, cy + (oy - ry) * r, cx + (ox + rx) * r, cy + (oy + ry) * r], fill=(70, 170, 80), outline=BLACK, width=6)

def crowd(d, t, rows=5, top=1000, s=0.45, jump=0.0, angry=False, seed=1, xoff=0.0):
    rng = random.Random(seed)
    for r in range(rows):
        y = top + r * 150
        for k in range(9):
            x = 60 + k * 120 + (r % 2) * 60 + xoff * (1 + r * 0.1)
            jy = -abs(math.sin(t * 6 + k + r)) * 120 * jump
            col = (200, 40, 40) if angry else BLACK
            stick(d, x, y + jy, s + r * 0.05, color=col, t=t, arms_up=angry or jump > 0, phase=rng.random() * 6)

def megaphone(d, x, y):
    d.polygon([(x, y - 18), (x + 90, y - 55), (x + 90, y + 55), (x, y + 18)], fill=(240, 240, 240), outline=BLACK, width=7)
    for k in range(3):
        d.arc([x + 100 + k * 30, y - 40 - k * 20, x + 140 + k * 40, y + 40 + k * 20], start=-50, end=50, fill=BLACK, width=7)

def mate(d, x, y, s=1.0):
    d.ellipse([x - 40 * s, y - 50 * s, x + 40 * s, y + 45 * s], fill=(150, 95, 45), outline=BLACK, width=6)
    d.rectangle([x - 32 * s, y - 52 * s, x + 32 * s, y - 40 * s], fill=(200, 160, 60), outline=BLACK, width=4)
    d.line([(x + 5 * s, y - 50 * s), (x + 30 * s, y - 120 * s)], fill=(190, 190, 200), width=int(9 * s))

def cow(d, x, y, s=1.0):
    d.rounded_rectangle([x - 90 * s, y - 50 * s, x + 90 * s, y + 40 * s], radius=int(30 * s), fill=WHITE, outline=BLACK, width=6)
    for (a, b) in [(-40, -20), (30, 5), (-5, 20)]:
        d.ellipse([x + (a - 22) * s, y + (b - 16) * s, x + (a + 22) * s, y + (b + 16) * s], fill=BLACK)
    d.ellipse([x + 70 * s, y - 85 * s, x + 140 * s, y - 20 * s], fill=WHITE, outline=BLACK, width=6)
    d.ellipse([x + 100 * s, y - 50 * s, x + 145 * s, y - 20 * s], fill=(240, 170, 170), outline=BLACK, width=4)
    for lx in (-65, -30, 30, 65):
        d.line([(x + lx * s, y + 35 * s), (x + lx * s, y + 90 * s)], fill=BLACK, width=10)

URUGUAY = [(0.30, 0.10), (0.55, 0.05), (0.75, 0.20), (0.92, 0.42), (0.88, 0.62), (0.70, 0.80), (0.52, 0.90),
           (0.32, 0.88), (0.18, 0.80), (0.10, 0.60), (0.14, 0.35)]
def uru(d, cx, cy, w, h, fill=(120, 200, 120)):
    pts = [(cx - w / 2 + px * w, cy - h / 2 + py * h) for px, py in URUGUAY]
    d.polygon(pts, fill=fill, outline=BLACK, width=10)
    return pts

def zz(d, x, y, t):
    for k in range(3):
        ph = (t * 1.5 + k * 0.33) % 1
        ctext(d, "Z", y - ph * 160 - k * 10, 60 + k * 20, fill=WHITE, stroke=6, x=x + ph * 80 + k * 30)

# ---------------------------------------------------------------- historias
def S(text, fn, ev=(), quiet=False, dur=None):
    """text: palabras entre *asteriscos* salen en amarillo. quiet=True corta la base ritmica (silencio antes de un giro).
    dur: duracion minima de la escena en s (actuacion despues de la frase); si la frase es mas corta se agrega silencio."""
    return {"text": text, "fn": fn, "ev": ev, "quiet": quiet, "dur": dur}

ESCENA = {"i": 0, "palabras": None}   # escena en curso: indice y tiempos por palabra (para sincronizar la actuacion)

SUB_Y = 1395   # banda de subtitulos: debajo del pato (cadera ~1200) y arriba de la interfaz de Shorts
def draw_sub(im, t):
    for a, b, words, hots in anim.CHUNKS:
        if a <= t < b:
            d = ImageDraw.Draw(im)
            pop = 1.0 + 0.15 * max(0, 1 - (t - a) / 0.12)
            sz = int(112 * pop); f = F(sz); sp = d.textlength(" ", font=f)
            ws = [d.textbbox((0, 0), w, font=f, stroke_width=11)[2] for w in words]
            tw = sum(ws) + sp * (len(words) - 1)
            if tw > W - 80:
                k = (W - 80) / tw; f = F(int(sz * k)); sp *= k
                ws = [d.textbbox((0, 0), w, font=f, stroke_width=11)[2] for w in words]; tw = sum(ws) + sp * (len(words) - 1)
            x = (W - tw) / 2
            for w, h, wd in zip(words, hots, ws):
                d.text((x, SUB_Y), w, font=f, fill=YEL if h else WHITE, stroke_width=11, stroke_fill=BLACK); x += wd + sp
            return

# ---- 1. TODOS SALTAMOS
def j1(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    crowd(d, t, rows=3, top=1500, s=0.5, seed=2)
    d.rectangle([250, 1180, 830, 1260], fill=(150, 90, 50), outline=BLACK, width=10)
    paste(im, duck_layer("point", mouth=0.5 + 0.5 * math.sin(t * 14), brow=1, t=t), 540, 1180, 1.1)
    megaphone(ImageDraw.Draw(im), 600, 820)
    return 1.0 + 0.1 * ease(t / D), 0.5, 0.5, 0
def j2(im, d, t, D):
    im.alpha_composite(space_bg(t)); d = ImageDraw.Draw(im)
    earth(d, 540, 1150, 380)
    paste(im, duck_layer("thumbs", brow=1, t=t), 540, 790, 0.45)
    for k in range(5):
        d.line([(820 + k * 30, 600 - k * 40), (840 + k * 30, 580 - k * 40)], fill=YEL, width=10)
    ctext(d, "PLAN: MOVER LA TIERRA", 260, 90, fill=YEL)
    return 1.05, 0.5, 0.5, 0
def j3(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (210, 235, 255))); d = ImageDraw.Draw(im)
    crowd(d, t * 0.3, rows=6, top=900, s=0.42, seed=3)
    n = ["8.000.000.000", "3", "2", "1"][min(3, int(t / (D / 4)))]
    ctext(d, n, 230, 260 if len(n) < 3 else 140, fill=YEL, stroke=14)
    return 1.0 + 0.15 * ease(t / D), 0.5, 0.4, 0
def j4(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (210, 235, 255))); d = ImageDraw.Draw(im)
    crowd(d, t, rows=6, top=900, s=0.42, seed=3, jump=1.0)
    paste(im, duck_layer("jump", mouth=0.9, brow=1, t=t), 540, 760 - abs(math.sin(t * 6)) * 150, 0.8)
    ctext(ImageDraw.Draw(im), "¡BOOM!", 200, 230, fill=CYAN, stroke=14)
    return 1.05, 0.5, 0.5, 26 if t < 0.6 else 6
def j5(im, d, t, D):
    im.alpha_composite(space_bg(t)); d = ImageDraw.Draw(im)
    earth(d, 540, 1100, 360)
    # atomo
    ax, ay = 540, 560
    for a in (0, 60, 120):
        ov = Image.new("RGBA", (420, 160), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.ellipse([10, 10, 410, 150], outline=CYAN, width=8)
        ov = ov.rotate(a + t * 40, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(ov, (int(ax - ov.width / 2), int(ay - ov.height / 2)))
    d = ImageDraw.Draw(im); d.ellipse([ax - 35, ay - 35, ax + 35, ay + 35], fill=(240, 80, 80), outline=BLACK, width=6)
    ctext(d, "MENOS QUE UN ÁTOMO", 220, 110, fill=YEL)
    return 1.0 + 0.1 * ease(t / D), 0.5, 0.4, 0
def j6(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    paste(im, duck_layer("stand", brow=-0.6, t=t), 540, 1500, 1.4)
    tx = lerp(-200, 1300, t / D)
    d = ImageDraw.Draw(im)
    d.ellipse([tx - 70, 1480, tx + 70, 1600], outline=(150, 110, 60), width=10)   # planta rodadora
    d.ellipse([tx - 40, 1510, tx + 40, 1570], outline=(150, 110, 60), width=6)
    ctext(d, "...", 300, 220, fill=WHITE, stroke=12)
    return 1.15 - 0.1 * ease(t / D), 0.5, 0.6, 0
def j7(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    paste(im, duck_layer("run", mouth=0.9, brow=1, t=t), 300 + t * 60, 1560, 1.0)
    crowd(d, t * 2, rows=2, top=1520, s=0.55, angry=True, seed=4, xoff=-500 + t * 180)
    return 1.1, 0.4, 0.6, 5

SALTO = [
    S("Un pato convenció a todo el planeta de saltar al mismo tiempo.", j1, [("whoosh", 0)]),
    S("Su plan: mover la Tierra con un saltito.", j2, [("ding", 0.6)]),
    S("Ocho mil millones de personas. Tres... dos... uno...", j3, [("tick", 0.25), ("tick", 0.5), ("tick", 0.75)]),
    S("¡SALTARON!", j4, [("boom", 0.05)]),
    S("¿Y la Tierra? Se movió menos que el ancho de un átomo.", j5, [("ding", 0.4)]),
    S("O sea... nada. Absolutamente nada.", j6, [("cricket", 0.1)]),
    S("Y ahora hay ocho mil millones de personas enojadas... con un pato.", j7, [("crowd", 0.1)]),
]

# ---- 2. TODOS A URUGUAY
def u1(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (190, 225, 255))); d = ImageDraw.Draw(im)
    uru(d, 540, 760, 820, 720)
    ctext(d, "URUGUAY", 620, 130, fill=WHITE)
    paste(im, duck_layer("stand", brow=1, t=t), 400, 1650, 1.0)
    d = ImageDraw.Draw(im); mate(d, 505, 1600, 0.85)
    d.rounded_rectangle([560, 1500, 760, 1640], radius=20, fill=(180, 60, 60), outline=BLACK, width=8)  # valija
    return 1.0 + 0.1 * ease(t / D), 0.5, 0.5, 0
def u2(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (190, 225, 255))); d = ImageDraw.Draw(im)
    pts = uru(d, 540, 900, 900, 800)
    rng = random.Random(5); n = int(1400 * ease(t / D))
    for _ in range(n):
        x = rng.uniform(150, 930); y = rng.uniform(540, 1260)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=BLACK)
    ctext(d, "8.000 MILLONES", 230, 120, fill=YEL)
    ctext(d, "vs 3,5 MILLONES", 1380, 90, fill=WHITE)
    return 1.0, 0.5, 0.5, 0
def u3(im, d, t, D):
    im.alpha_composite(Image.new("RGBA", (W, H), (110, 180, 100, 255))); d = ImageDraw.Draw(im)
    for gx in range(0, W, 216):
        for gy in range(250, H, 216):
            d.rectangle([gx + 6, gy + 6, gx + 210, gy + 210], outline=WHITE, width=6)
            if (gx // 216 + gy // 216) % 3: stick(d, gx + 108, gy + 190, 0.5, t=t, phase=gx + gy)
    paste(im, duck_layer("stand", brow=0.2, t=t), 540 - 108 + 108, 1100, 0.55)
    ctext(d, "21 m² POR PERSONA", 200, 120, fill=YEL)
    return 1.25 - 0.2 * ease(t / D), 0.5, 0.5, 0
def u4(im, d, t, D):
    im.alpha_composite(Image.new("RGBA", (W, H), (110, 180, 100, 255))); d = ImageDraw.Draw(im)
    d.rectangle([140, 700, 940, 1500], outline=WHITE, width=10)
    d.rounded_rectangle([220, 1080, 860, 1300], radius=30, fill=(80, 120, 200), outline=BLACK, width=8)  # cama
    d.rounded_rectangle([240, 1040, 420, 1120], radius=20, fill=WHITE, outline=BLACK, width=6)
    paste(im, duck_layer("stand", brow=-0.4, t=t), 560, 1240, 0.8, rot=-90)
    d = ImageDraw.Draw(im)
    for sx in (80, 1000):
        stick(d, sx, 1350, 0.9, t=t)
    ctext(d, "SIN PAREDES", 260, 120, fill=YEL)
    return 1.1, 0.5, 0.5, 0
def u5(im, d, t, D):
    im.alpha_composite(grad((140, 200, 250), (200, 230, 255))); d = ImageDraw.Draw(im)
    d.rectangle([0, 1250, W, H], fill=(110, 180, 90))
    for k, x in enumerate((220, 560, 880)):
        cow(d, x + math.sin(t * 2 + k) * 10, 1350 + k * 60, 0.9)
    ctext(d, "COMIDA PARA ~20 MILLONES", 250, 95, fill=WHITE)
    ctext(d, "SOMOS 8.000 MILLONES", 400, 95, fill=YEL)
    return 1.05, 0.5, 0.5, 0
def u6(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    for k in range(10):
        x = 1000 - k * 110 + (t * 30 % 110)
        stick(d, x, 1560, 0.55, t=t * 0.3, phase=k)
        d.ellipse([x + 15, 1430, x + 75, 1450], fill=WHITE, outline=BLACK, width=4)
    paste(im, duck_layer("stand", brow=-0.5, t=t), 120, 1620, 0.6)
    ctext(ImageDraw.Draw(im), "LA FILA DEL ALMUERZO", 260, 100, fill=YEL)
    return 1.05, 0.3, 0.6, 0
def u7(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (210, 235, 255))); d = ImageDraw.Draw(im)
    d.rectangle([250, 300, 830, 1700], fill=(200, 190, 175), outline=BLACK, width=10)
    d.rectangle([300, 900, 780, 1020], fill=(150, 150, 160), outline=BLACK, width=8)  # balcon
    paste(im, duck_layer("point", mouth=0.5 + 0.5 * math.sin(t * 12), brow=1, t=t), 540, 960, 0.6)
    d = ImageDraw.Draw(im)
    d.rectangle([600, 760, 820, 880], fill=WHITE, outline=BLACK, width=6)
    ctext(d, "SE ALQUILA", 770, 40, fill=(200, 40, 40), stroke=0, x=620)
    ctext(d, "$$$$$", 820, 40, fill=(40, 150, 40), stroke=0, x=640)
    crowd(d, t, rows=2, top=1700, s=0.5, seed=6, jump=0.4)
    return 1.15 - 0.1 * ease(t / D), 0.5, 0.45, 0

URUGUAYS = [
    S("¿Qué pasaría si toda la humanidad se mudara a Uruguay?", u1, [("whoosh", 0)]),
    S("Ocho mil millones de personas... en un país de tres millones y medio.", u2, [("pop", 0.3), ("pop", 0.6)]),
    S("Tocaríamos a unos 21 metros cuadrados por persona.", u3, [("ding", 0.3)]),
    S("O sea: un monoambiente... sin paredes.", u4, [("boing", 0.5)]),
    S("Uruguay produce comida para unos 20 millones de personas.", u5, [("moo", 0.3)]),
    S("Faltarían casi ocho mil millones de platos.", u6, [("sad", 0.3)]),
    S("Y el pato... ya alquilaba su balcón a precio de oro.", u7, [("cash", 0.4)]),
]

# ---- 3. NUNCA DORMIR
def bedroom(t, night=True):
    im = Image.new("RGBA", (W, H), (60, 60, 110, 255) if night else (230, 210, 180, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 1450, W, H], fill=(110, 80, 60))
    d.rectangle([650, 300, 950, 600], fill=(20, 25, 60) if night else (150, 205, 245), outline=BLACK, width=10)
    if night: d.ellipse([820, 340, 900, 420], fill=(250, 240, 180))
    return im
def n1(im, d, t, D):
    im.alpha_composite(bedroom(t)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 1250, 560, 1480], radius=30, fill=(80, 120, 200), outline=BLACK, width=8)
    d.rectangle([600, 820, 980, 1000], fill=WHITE, outline=BLACK, width=8)
    ctext(d, "NUNCA DUERMO", 860, 62, fill=(200, 40, 40), stroke=0, x=625)
    paste(im, duck_layer("point", mouth=0.4 + 0.4 * math.sin(t * 12), brow=1, t=t), 700, 1560, 1.0)
    for k in range(3):
        x = 150 + k * 110; ImageDraw.Draw(im).rounded_rectangle([x, 1130, x + 80, 1240], radius=10, fill=WHITE, outline=BLACK, width=6)
    return 1.0 + 0.1 * ease(t / D), 0.5, 0.6, 0
def n2(im, d, t, D):
    im.alpha_composite(bedroom(t, night=False)); d = ImageDraw.Draw(im)
    paste(im, duck_layer("stand", mouth=0.3, brow=0.5, t=t), 540, 1550, 1.2, rot=math.sin(t * 3) * 18)
    d = ImageDraw.Draw(im)
    for k in range(3):
        a = t * 5 + k * 2.1
        d.ellipse([540 + math.cos(a) * 160 - 18, 760 + math.sin(a) * 40 - 18, 540 + math.cos(a) * 160 + 18, 760 + math.sin(a) * 40 + 18], fill=YEL, outline=BLACK, width=5)
    ctext(d, "24 HORAS", 220, 160, fill=YEL)
    return 1.05, 0.5, 0.5, 0
def n3(im, d, t, D):
    im.alpha_composite(BG["office"]); d = ImageDraw.Draw(im)
    nod = (t % 1.6) > 1.0
    paste(im, duck_layer("stand", brow=-0.8 if nod else 0.8, t=t), 540, 1600, 1.15, rot=35 if nod else 0)
    if nod: zz(ImageDraw.Draw(im), 700, 900, t)
    ctext(ImageDraw.Draw(im), "DÍA 2", 220, 160, fill=YEL)
    return 1.05, 0.5, 0.55, 0
def n4(im, d, t, D):
    hue = (t * 120) % 360
    c1 = tuple(int(127 + 127 * math.sin(math.radians(hue + k * 120))) for k in range(3))
    im.alpha_composite(grad(c1, (40, 20, 70))); d = ImageDraw.Draw(im)
    gx = 760 + math.sin(t * 2) * 40; gs = 0.6 + 0.6 * ease(t / D)
    by = 1150; hx, hy = gx + 90 * gs, by - 230 * gs
    d.ellipse([gx - 230 * gs, by - 150 * gs, gx + 230 * gs, by + 150 * gs], fill=(255, 220, 40), outline=BLACK, width=10)
    d.ellipse([hx - 120 * gs, hy - 120 * gs, hx + 120 * gs, hy + 120 * gs], fill=(255, 220, 40), outline=BLACK, width=10)
    d.ellipse([hx + 10 * gs, hy - 50 * gs, hx + 50 * gs, hy - 10 * gs], fill=BLACK)
    d.polygon([(hx + 100 * gs, hy), (hx + 210 * gs, hy + 25 * gs), (hx + 100 * gs, hy + 55 * gs)], fill=ORANGE, outline=BLACK, width=6)
    paste(im, duck_layer("cling", mouth=0.9, brow=1, glasses=False, t=t), 260, 1550, 0.9)
    ctext(ImageDraw.Draw(im), "DÍA 3", 220, 160, fill=WHITE)
    return 1.1 + 0.06 * math.sin(t * 4), 0.5, 0.5, 4
def n5(im, d, t, D):
    im.alpha_composite(grad((240, 235, 220), (220, 210, 190))); d = ImageDraw.Draw(im)
    day = min(11, 1 + int(10 * ease(t / (D * 0.8))))
    d.rectangle([340, 360, 740, 820], fill=WHITE, outline=BLACK, width=10)
    d.rectangle([340, 360, 740, 470], fill=(200, 50, 50), outline=BLACK, width=10)
    ctext(d, str(day), 480, 260, fill=BLACK, stroke=0)
    stick(d, 540, 1600, 1.4, t=t, arms_up=True)
    d.polygon([(570, 1150), (690, 1150), (670, 1250), (590, 1250)], fill=(230, 190, 50), outline=BLACK, width=6)  # trofeo
    ctext(d, "RÉCORD: 11 DÍAS", 230, 110, fill=(200, 40, 40), stroke=8)
    return 1.05, 0.5, 0.45, 0
def n6(im, d, t, D):
    im.alpha_composite(Image.new("RGBA", (W, H), (225, 240, 245, 255))); d = ImageDraw.Draw(im)
    stick(d, 540, 1600, 1.5, t=0)
    d.rectangle([470, 1100, 610, 1380], fill=WHITE, outline=BLACK, width=6)   # tunica
    d.arc([480, 1160, 600, 1300], start=0, end=180, fill=(60, 60, 60), width=8)  # estetoscopio
    fx = 640 + math.sin(t * 10) * 40
    d.line([(540, 1240), (fx, 1050)], fill=BLACK, width=16)
    ctext(d, "NO LO INTENTES", 230, 130, fill=(220, 40, 40))
    return 1.05, 0.5, 0.5, 0
def n7(im, d, t, D):
    im.alpha_composite(bedroom(t)); d = ImageDraw.Draw(im)
    d.rectangle([180, 1300, 900, 1480], fill=WHITE, outline=BLACK, width=8)
    ctext(d, "NUNCA DUERMO", 1340, 110, fill=(200, 40, 40), stroke=0)
    paste(im, duck_layer("stand", brow=-0.6, t=t), 540, 1260, 1.0, rot=-90)
    zz(ImageDraw.Draw(im), 640, 1050, t)
    return 1.25 - 0.2 * ease(t / D), 0.5, 0.6, 0

DORMIR = [
    S("¿Qué pasaría si un pato decidiera no volver a dormir nunca más?", n1, [("whoosh", 0)]),
    S("A las 24 horas, su cerebro funcionaba como si hubiera tomado alcohol.", n2, [("boing", 0.4)]),
    S("Al segundo día: microsueños. Se dormía unos segundos sin darse cuenta.", n3, [("snore", 0.4), ("snore", 0.8)]),
    S("Al tercer día... empezaron las alucinaciones.", n4, [("weird", 0.1)]),
    S("El récord humano: un estudiante aguantó 11 días despierto.", n5, [("tick", 0.2), ("tick", 0.4), ("ding", 0.8)]),
    S("Y los expertos dicen: no lo intentes en tu casa.", n6, [("pop", 0.2)]),
    S("El pato duró tres días... y se durmió arriba de su cartel.", n7, [("snore", 0.5), ("sad", 0.2)]),
]

# ---- 4. 100 MILLONES EN 24 HORAS  (formato nuevo: entretenimiento, giro y remate)
GREEN = (60, 170, 80); RED = (220, 40, 40); GOLD = (240, 195, 50)
FLOOR = 1370
def room(c1, c2, floor=(120, 90, 70)):
    im = grad(c1, c2); d = ImageDraw.Draw(im)
    d.rectangle([0, FLOOR, W, H], fill=floor); d.line([(0, FLOOR), (W, FLOOR)], fill=BLACK, width=8)
    return im
def bill(d, x, y, s=1.0, rot=0):
    ov = Image.new("RGBA", (int(170 * s) + 8, int(80 * s) + 8), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle([4, 4, 4 + 170 * s, 4 + 80 * s], radius=8, fill=(120, 200, 120), outline=BLACK, width=5)
    od.ellipse([4 + 60 * s, 4 + 15 * s, 4 + 110 * s, 4 + 65 * s], outline=(40, 110, 40), width=5)
    return ov.rotate(rot, expand=True, resample=Image.BICUBIC)
def rain_bills(im, t, n=14, seed=3, speed=500):
    rng = random.Random(seed)
    for k in range(n):
        x = rng.uniform(0, W); y = (rng.uniform(-400, H) + t * speed) % (H + 300) - 200
        b = bill(None, 0, 0, 0.8, rot=(t * 90 + k * 40) % 360); im.alpha_composite(b, (int(x), int(y)))
def mansion(d, cx, base, s=1.0):
    d.rectangle([cx - 380 * s, base - 520 * s, cx + 380 * s, base], fill=(245, 235, 215), outline=BLACK, width=9)
    d.polygon([(cx - 430 * s, base - 520 * s), (cx, base - 760 * s), (cx + 430 * s, base - 520 * s)], fill=(170, 60, 50), outline=BLACK, width=9)
    for col in range(-3, 4):
        d.rectangle([cx + col * 100 * s - 12 * s, base - 500 * s, cx + col * 100 * s + 12 * s, base], fill=WHITE, outline=BLACK, width=4)
    for wx in (-260, -130, 130, 260):
        d.rectangle([cx + (wx - 40) * s, base - 430 * s, cx + (wx + 40) * s, base - 330 * s], fill=(150, 205, 245), outline=BLACK, width=6)
    d.rectangle([cx - 60 * s, base - 200 * s, cx + 60 * s, base], fill=(120, 70, 40), outline=BLACK, width=7)
def lawyer(d, x, y, s=1.2, t=0):
    stick(d, x, y, s, t=t, tie=True)
    d.rectangle([x - 40 * s, y - 175 * s, x + 40 * s, y - 70 * s], outline=BLACK, width=5)
    d.rounded_rectangle([x + 45 * s, y - 120 * s, x + 125 * s, y - 60 * s], radius=6, fill=(110, 70, 40), outline=BLACK, width=5)  # maletin

def h1(im, d, t, D):
    im.alpha_composite(room((40, 25, 70), (90, 50, 110), floor=(70, 40, 60))); d = ImageDraw.Draw(im)
    # cofre que se abre y escupe billetes
    d.rectangle([600, 1170, 960, FLOOR], fill=(150, 95, 45), outline=BLACK, width=9)
    op = ease(min(1, t / 0.8)); d.polygon([(600, 1170), (960, 1170), (960 - 40 * op, 1170 - 150 * op), (600 + 40 * op, 1170 - 150 * op)], fill=(170, 110, 55), outline=BLACK, width=9)
    rng = random.Random(1)
    for k in range(int(10 * op)):
        im.alpha_composite(bill(None, 0, 0, 0.7, rot=rng.uniform(-40, 40)), (int(620 + rng.uniform(0, 260) + math.sin(t * 3 + k) * 15), int(1080 - rng.uniform(0, 420) * op)))
    paste(im, duck_layer("jump", mouth=0.6 + 0.4 * math.sin(t * 12), brow=1, t=t), 320, 1200 - abs(math.sin(t * 5)) * 60, 1.0)
    ctext(ImageDraw.Draw(im), "$100.000.000", 330, 170, fill=GOLD, stroke=14)
    return 1.12 - 0.1 * ease(t / D), 0.5, 0.5, 10 if t < 0.25 else 0
def h2(im, d, t, D):
    im.alpha_composite(room((25, 25, 35), (60, 60, 80), floor=(50, 50, 60))); d = ImageDraw.Draw(im)
    # reloj gigante
    cx, cy, r = 540, 690, 270
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=BLACK, width=16)
    for k in range(12):
        a = k * math.pi / 6; d.line([(cx + math.cos(a) * (r - 40), cy + math.sin(a) * (r - 40)), (cx + math.cos(a) * (r - 10), cy + math.sin(a) * (r - 10))], fill=BLACK, width=10)
    a = -math.pi / 2 + t * 4; d.line([(cx, cy), (cx + math.cos(a) * 210, cy + math.sin(a) * 210)], fill=RED, width=12)
    d.line([(cx, cy), (cx + math.cos(a / 12) * 140, cy + math.sin(a / 12) * 140)], fill=BLACK, width=18)
    paste(im, duck_layer("stand", mouth=0.3, brow=-0.5, t=t), 540, 1260, 0.62)
    return 1.0 + 0.12 * ease(t / D), 0.5, 0.45, 3 if t > D - 0.6 else 0
def h3(im, d, t, D):
    im.alpha_composite(grad((120, 190, 245), (210, 235, 255))); d = ImageDraw.Draw(im)
    d.rectangle([0, FLOOR, W, H], fill=(110, 180, 90)); d.line([(0, FLOOR), (W, FLOOR)], fill=BLACK, width=8)
    mansion(d, 540, FLOOR, 1.05)
    d.rectangle([380, 440, 700, 530], fill=RED, outline=BLACK, width=7); ctext(d, "VENDIDA", 446, 64, fill=WHITE, stroke=0)
    paste(im, duck_layer("thumbs", brow=1, t=t), 860, 1230, 0.75)
    return 1.15 - 0.12 * ease(t / D), 0.5, 0.55, 0
def h4(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    cols = [(220, 60, 60), (240, 150, 30), (240, 220, 40), (60, 170, 80), (40, 120, 220), (140, 70, 200), (240, 110, 180), (30, 30, 30), (250, 250, 250), (80, 210, 220)]
    n = min(10, 1 + int(10 * t / (D * 0.7)))
    for k in range(n):
        row, col = divmod(k, 2)
        car(d, 300 + col * 480 - row * 15, 520 + row * 175, 0.95, color=cols[k])
    paste(im, duck_layer("point", mouth=0.4 + 0.4 * math.sin(t * 12), brow=1, t=t), 140, 1360, 0.5)
    return 1.0 + 0.06 * ease(t / D), 0.5, 0.4, 0
def h5(im, d, t, D):
    im.alpha_composite(grad((90, 190, 250), (170, 230, 255))); d = ImageDraw.Draw(im)
    d.rectangle([0, 1000, W, H], fill=(40, 140, 210))
    for k in range(6): d.arc([k * 200 - 60 + (t * 60) % 200, 1040 + k % 2 * 40, k * 200 + 80 + (t * 60) % 200, 1090 + k % 2 * 40], 200, 340, fill=WHITE, width=6)
    d.ellipse([200, 1080, 880, 1330], fill=(240, 215, 140), outline=BLACK, width=9)
    d.line([(700, 1170), (740, 830)], fill=(130, 85, 40), width=24)
    for a in (-160, -120, -60, -20):
        r = math.radians(a); d.line([(740, 830), (740 + math.cos(r) * 190, 830 + math.sin(r) * 120 + 60)], fill=GREEN, width=28)
    paste(im, duck_layer("sit", brow=0.6, t=t), 440, 1170, 0.6)
    d = ImageDraw.Draw(im); d.rectangle([420, 300, 660, 380], fill=WHITE, outline=BLACK, width=6); ctext(d, "MÍA", 303, 62, fill=BLACK, stroke=0)
    return 1.05 + 0.05 * math.sin(t * 1.5), 0.5, 0.55, 0
def h6(im, d, t, D):
    im.alpha_composite(room((30, 30, 40), (55, 55, 70), floor=(45, 45, 55))); d = ImageDraw.Draw(im)
    # celular gigante con la cuenta
    d.rounded_rectangle([250, 300, 830, 1080], radius=50, fill=(20, 20, 26), outline=BLACK, width=12)
    d.rounded_rectangle([280, 360, 800, 1030], radius=24, fill=(240, 245, 250))
    ctext(d, "SALDO", 420, 70, fill=(90, 90, 100), stroke=0)
    v = "$80.000.000" if t > 0.5 else "$??.???.???"
    ctext(d, v, 540, 92, fill=RED if t > 0.5 else BLACK, stroke=0)
    ctext(d, "QUEDAN 3 HORAS", 760, 64, fill=RED if (t * 3) % 1 < 0.6 else BLACK, stroke=0)
    paste(im, duck_layer("stand", mouth=0.0, brow=-1.0, glasses=False, t=0), 540, 1290, 0.5)
    return 1.0 + 0.25 * ease(t / D), 0.5, 0.42, 0
def h7(im, d, t, D):
    k = min(2, int(3 * t / D))
    bgs = [((250, 220, 120), (240, 180, 60)), ((120, 170, 120), (60, 110, 70)), ((60, 120, 200), (30, 60, 120))]
    im.alpha_composite(room(*bgs[k])); d = ImageDraw.Draw(im)
    if k == 0:   # banera de oro
        d.rounded_rectangle([180, 1060, 900, FLOOR - 10], radius=90, fill=GOLD, outline=BLACK, width=10)
        for fx in (260, 820): d.rectangle([fx - 25, FLOOR - 20, fx + 25, FLOOR + 30], fill=GOLD, outline=BLACK, width=6)
        ctext(d, "BAÑERA DE ORO", 300, 110, fill=WHITE)
    elif k == 1:  # dinosaurio
        for i in range(6): d.line([(230 + i * 90, 900), (230 + i * 90, 1120)], fill=WHITE, width=18)
        d.line([(160, 900), (800, 880)], fill=WHITE, width=24); d.line([(800, 880), (900, 640)], fill=WHITE, width=22)
        d.ellipse([850, 540, 1020, 660], fill=WHITE, outline=BLACK, width=6)
        for lx in (300, 640): d.line([(lx, 1110), (lx - 20, FLOOR)], fill=WHITE, width=22)
        ctext(d, "UN DINOSAURIO", 300, 110, fill=WHITE)
    else:         # estadio
        d.ellipse([60, 560, 1020, 1240], fill=(90, 90, 100), outline=BLACK, width=10)
        d.ellipse([200, 700, 880, 1100], fill=(70, 170, 70), outline=BLACK, width=8)
        d.line([(540, 700), (540, 1100)], fill=WHITE, width=6); d.ellipse([480, 840, 600, 960], outline=WHITE, width=6)
        ctext(d, "UN ESTADIO", 300, 120, fill=GOLD)
    rain_bills(im, t, n=10, seed=k)
    paste(im, duck_layer("run", mouth=0.9, brow=1, glasses=False, t=t), 200 + (t * 300) % 700, 1240, 0.6)
    return 1.06 + 0.04 * math.sin(t * 9), 0.5, 0.5, 9
def h8(im, d, t, D):
    im.alpha_composite(room((60, 10, 10), (120, 25, 25), floor=(50, 15, 15))); d = ImageDraw.Draw(im)
    n = max(1, 10 - int(t / D * 3))
    ctext(d, str(n), 260, 420, fill=WHITE, stroke=16)
    paste(im, duck_layer("point", mouth=0.2, brow=-1.0, glasses=False, t=t), 400, 1240, 0.8)
    im.alpha_composite(bill(None, 0, 0, 1.1, rot=10 + math.sin(t * 20) * 4), (600, 950))
    return 1.0 + 0.3 * ease(t / D), 0.45, 0.6, 4 + 6 * (t / D)
def h9(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    dog(d, 760, 1260, 1.9)
    paste(im, duck_layer("jump" if t > D * 0.45 else "point", mouth=0.9 if t > D * 0.45 else 0.3, brow=1, t=t), 330, 1230 - (abs(math.sin(t * 7)) * 110 if t > D * 0.45 else 0), 0.85)
    bx = lerp(470, 860, ease(min(1, t / (D * 0.4))))
    im.alpha_composite(bill(None, 0, 0, 0.7, rot=-15), (int(bx), 1010))
    if t > D * 0.45:
        d = ImageDraw.Draw(im); ctext(d, "$0", 300, 330, fill=GREEN, stroke=16)
    return 1.05, 0.5, 0.55, 14 if abs(t - D * 0.45) < 0.25 else 0
def h10(im, d, t, D):
    im.alpha_composite(BG["city"]); d = ImageDraw.Draw(im)
    lx = lerp(1250, 790, ease(min(1, t / (D * 0.35))))
    lawyer(d, lx, FLOOR - 10, 1.6, t=t if t < D * 0.35 else 0)
    dog(d, 1000, 1330, 0.9)
    paste(im, duck_layer("stand", mouth=0.0, brow=1.0 if t < D * 0.6 else -1.0, glasses=t < D * 0.6, t=0), 330, 1230, 0.85)
    if t > D * 0.4:
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([170, 330, 910, 560], radius=40, fill=WHITE, outline=BLACK, width=8)
        d.polygon([(700, 552), (780, 552), (800, 680)], fill=WHITE, outline=BLACK, width=8); d.line([(704, 552), (776, 552)], fill=WHITE, width=12)
        ctext(d, "¿PATO EQUIVOCADO?", 400, 76, fill=BLACK, stroke=0)
    zoom = 1.0 if t < D * 0.6 else 1.0 + 0.6 * ease(min(1, (t - D * 0.6) / 0.5))
    return zoom, 0.3 if t > D * 0.6 else 0.5, 0.55, 18 if abs(t - D * 0.6) < 0.2 else 0
def h11(im, d, t, D):
    im.alpha_composite(grad((250, 160, 80), (200, 90, 120))); d = ImageDraw.Draw(im)
    d.rectangle([0, FLOOR, W, H], fill=(90, 70, 60)); d.line([(0, FLOOR), (W, FLOOR)], fill=BLACK, width=8)
    # perro con corona en el trono, pato sentado en el piso
    d.rectangle([560, 560, 940, 900], fill=(150, 30, 50), outline=BLACK, width=8)   # respaldo
    d.rectangle([520, 880, 980, FLOOR], fill=(170, 40, 60), outline=BLACK, width=8)  # asiento
    dog(d, 720, 840, 1.6)
    cx, cy = 852, 700; d.polygon([(cx - 55, cy + 40), (cx - 55, cy - 25), (cx - 27, cy + 5), (cx, cy - 45), (cx + 27, cy + 5), (cx + 55, cy - 25), (cx + 55, cy + 40)], fill=GOLD, outline=BLACK, width=6)
    paste(im, duck_layer("sit", mouth=0.0, brow=-0.8, t=t), 270, 1250, 0.75)
    rain_bills(im, t * 0.4, n=6, seed=9, speed=200)
    return 1.12 - 0.12 * ease(t / D), 0.5, 0.55, 0

def herencia_hud(im, t, i, tl, D):
    """Marcador fijo: saldo y cuenta regresiva (tension constante)."""
    if i == 0 or i >= 9: return
    M = [None, (100, 100), (100, 97), (97, 90), (90, 80), (80, 80), (80, 0.000001), (0.000001, 0.000001), (0.000001, 0)]
    C = [None, (86400, 86400), (86400, 64800), (64800, 43200), (43200, 21600), (10800, 10800), (10800, 30), (10, 7), (7, 1)]
    k = ease(min(1, tl / max(0.1, D * 0.85)))
    m = lerp(*M[i], k) * 1e6; secs = int(lerp(*C[i], k))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 140, 1040, 250], radius=30, fill=(15, 15, 20, 255), outline=BLACK, width=6)
    money = "${:,.0f}".format(m).replace(",", ".")
    d.text((70, 160), money, font=F(66), fill=GREEN if m > 1 else RED)
    clock = "%02d:%02d:%02d" % (secs // 3600, secs // 60 % 60, secs % 60)
    f = F(66); tw = d.textbbox((0, 0), clock, font=f)[2]
    d.line([(640, 160), (640, 232)], fill=(80, 80, 90), width=4)
    d.text((1010 - tw, 160), clock, font=f, fill=RED if secs < 11000 and (t * 3) % 1 < 0.7 else WHITE)

HERENCIA = [
    S("Este pato acaba de heredar *100 millones* de dólares... pero hay *una trampa.*", h1, [("cash", 0.1), ("boom", 0.75)]),
    S("Tiene *24 horas* para gastarlos todos. Si le sobra un dólar... *pierde todo.*", h2, [("tick", 0.2), ("tick", 0.4), ("tick", 0.6), ("boom", 0.85)]),
    S("Primero, *una mansión.* Fácil.", h3, [("cash", 0.5)]),
    S("Después, *diez autos* deportivos. Uno de cada color.", h4, [("pop", 0.15), ("pop", 0.35), ("pop", 0.55), ("cash", 0.8)]),
    S("¿Una *isla privada?* Obvio. ¿Para qué? Ni idea.", h5, [("ding", 0.3), ("boing", 0.75)]),
    S("Revisa la cuenta... todavía le quedan *80 millones.* Y faltan *3 horas.*", h6, [("scratch", 0.0), ("heart", 0.3)], quiet=True),
    S("¡PÁNICO! Compra una *bañera de oro,* un *dinosaurio...* ¡y un *estadio entero!*", h7, [("cash", 0.1), ("cash", 0.4), ("cash", 0.7), ("crowd", 0.7)]),
    S("Faltan *diez segundos.* Le queda *un dólar.*", h8, [("riser", 0.0), ("tick", 0.3), ("tick", 0.6)]),
    S("Se lo da a un perro que pasaba. *¡CERO!* ¡Lo logró!", h9, [("ding", 0.45), ("crowd", 0.5)]),
    S("Y ahí llega el abogado: *Perdón... me equivoqué de pato.*", h10, [("scratch", 0.55), ("boom", 0.6)], quiet=True),
    S("Bueno... por lo menos *el perro* está contento.", h11, [("rimshot", 0.65)]),
]


# ---- PRUEBA: pulso impecable (rig: mirar, alcanzar, agarrar, sostener, temblar, sujetar la muneca)
from anim import vaso
from acciones import Agarre, claves, mirar_a, temblor, boca, muneca, tramo

def cocina():
    im = room((250, 226, 190), (255, 242, 220), floor=(150, 110, 80)); d = ImageDraw.Draw(im)
    for y in range(760, FLOOR, 90):                     # azulejos detras de la mesada
        d.line([(0, y), (W, y)], fill=(225, 205, 170), width=4)
    d.rectangle([90, 230, 450, 560], fill=(170, 215, 245), outline=BLACK, width=10)   # ventana
    d.line([(270, 230), (270, 560)], fill=BLACK, width=8); d.line([(90, 395), (450, 395)], fill=BLACK, width=8)
    return im
COCINA = cocina()

PX, PY, PS = 400, 1210, 1.55             # cadera del pato en pantalla y escala
VASO = (505, 548)                        # vaso apoyado (coordenadas de la capa del pato)
def a_pantalla(p): return (PX + (p[0] - 300) * PS, PY + (p[1] - 620) * PS)
def encuadre(z, p):                      # camara: zoom z centrado en el punto p de la pantalla
    zw, zh = W / z, H / z
    return z, (p[0] - zw / 2) / max(1, W - zw), (p[1] - zh / 2) / max(1, H - zh)

def pulso(im, d, t, D):
    """Actuacion de la escena: todo lo que es decision (tiempos, mano, velocidad, dudas) vive aca."""
    pal = ESCENA["palabras"]; fin_frase = 0.10 + (pal[-1][1] if pal else 1.2)   # 0.10 = LEAD de armar_voz
    t_alc = fin_frase + 0.2                                         # la mano sale apenas termina de alardear
    vaso_der = Agarre("der", VASO, inicio=t_alc, alcance=0.45, duda=0.0, cierre=0.1,
                      toma=(-38, 4), ang=0.0, ancho=68, levantar_en=t_alc + 0.6, levantar=0.55, destino=(420, 446))
    t_tiembla, t_nota = t_alc + 1.35, t_alc + 1.65                   # empieza a temblar / lo descubre
    t_suj = t_nota + 0.85                                           # despues de la pausa: la otra mano
    amp = 5.5 * tramo(t, t_tiembla, 0.35) + 2.0 * tramo(t, t_nota, 0.6)
    tb = temblor(t, amp)
    e = vaso_der.estado(t, extra=tb)
    # torso: se inclina hacia el vaso al estirarse y compensa el peso al levantarlo
    lean = claves(t, [(0, -2.5), (t_alc - 0.1, -2.5), (t_alc + 0.35, 4.0), (t_alc + 0.6, 2.0), (t_suj, 1.0), (t_suj + 0.4, 3.0)])
    lean -= 4.0 * e["peso"]; bob = 9.0 * e["peso"]
    # mirada: el vaso -> (lo levanta) camara, canchero -> el vaso de golpe (descubre) -> camara, disimulando
    ojo_vaso = mirar_a(e["objeto"])
    mir = claves(t, [(0, mirar_a(VASO, 0.85)), (fin_frase, mirar_a(VASO, 0.85)), (t_alc - 0.15, mirar_a(VASO)),
                     (t_alc + 1.0, mirar_a(VASO)), (t_alc + 1.25, (0.05, 0.05)), (t_nota, (0.05, 0.05)),
                     (t_nota + 0.12, ojo_vaso), (t_suj + 0.7, ojo_vaso), (t_suj + 1.05, (-0.05, 0.0))])
    asomar = claves(t, [(t_nota, 0.0), (t_nota + 0.12, 1.0), (t_suj + 0.7, 1.0), (t_suj + 1.0, 0.0)])
    brow = claves(t, [(0, 0.9), (fin_frase, 0.9), (t_alc + 1.25, 1.0), (t_nota, 1.0), (t_nota + 0.1, -0.3),
                      (t_suj + 0.7, -0.3), (t_suj + 1.0, 0.75)])
    cabeza = claves(t, [(0, 0), (0.45, -4), (0.75, 3), (fin_frase, 0), (t_nota, 0), (t_nota + 0.1, 5), (t_suj + 0.7, 5), (t_suj + 1.05, -3)])
    brazos = {"der": Agarre.brazo(e)}
    if t >= t_suj - 0.05:   # la otra mano va a la muneca que tiembla (objetivo en movimiento)
        mu = lambda tt: muneca(vaso_der.estado(tt, extra=temblor(tt, amp))["mano"], "der", lean, bob)
        suj = Agarre("izq", mu, inicio=t_suj, alcance=0.4, cierre=0.1, toma=(0, -16), ang=math.pi / 2 + 0.15, ancho=30)
        brazos["izq"] = Agarre.brazo(suj.estado(t))
    # agua: se inclina con el temblor y salpica gotas
    v_prev = temblor(t - 1 / FPS, amp)[0]
    ola = max(-0.35, min(0.35, (tb[0] - v_prev) * 0.06))
    vx, vy = e["objeto"]; gotas = []
    for k, tg in enumerate((t_nota + 0.25, t_nota + 0.6, t_suj + 0.55, t_suj + 1.2)):
        u = t - tg
        if 0 <= u < 0.55:
            sx = (1 if k % 2 else -1)
            gotas.append((vx + sx * (30 + 90 * u), vy - 52 + (-160 * u + 700 * u * u)))
    rig = dict(lean=lean, bob=bob, mirar=mir, asomar=asomar, cabeza=cabeza, brazos=brazos,
               objetos=[lambda d_: vaso(d_, vx, vy, 0.9, nivel=0.82, ola=ola, gotas=gotas)])
    im.alpha_composite(COCINA); d = ImageDraw.Draw(im)
    top = a_pantalla((0, 600))[1]                                   # mesa a la altura del vaso apoyado
    d.rectangle([560, top, W + 20, top + 44], fill=(170, 115, 70), outline=BLACK, width=9)
    d.rectangle([980, top + 44, 1012, FLOOR], fill=(150, 100, 60), outline=BLACK, width=7)
    d.ellipse([PX - 160, PY + 278, PX + 160, PY + 312], fill=(120, 85, 60))   # sombra
    paste(im, duck_layer("stand", mouth=boca(t, pal, 0.10), brow=brow, t=t, rig=rig), PX, PY, PS)
    # camara: plano medio que se cierra en el descubrimiento; cara, manos y vaso siempre en cuadro
    z = claves(t, [(0, 1.08), (t_alc, 1.14), (t_nota, 1.18), (t_nota + 0.15, 1.32), (D, 1.36)])
    foco = claves(t, [(0, (560, 1000)), (t_nota, (560, 960)), (t_nota + 0.15, (520, 880)), (D, (515, 870))])
    return encuadre(z, foco) + (0,)

PULSO = [S("Tengo un pulso *impecable.*", pulso, [("pop", 0.33), ("cricket", 0.8)], quiet=True, dur=6.1)]


# ---- PILOTO 2: El botón prohibido (gancho: botón "NO TOCAR"; tensión: cuenta regresiva; remate: el video se rebobina)
from acciones import Andar, Salto, gesto, GESTOS, REPOSO
from functools import lru_cache

BPX, BPY, BPS = 470, 1040, 1.55             # cadera del pato en pantalla y escala
B_PISO = 1255
BOTON = (790, 985)                          # centro de la tapa del boton (pantalla)
MONI = (660, 1020, 260, 520)                # monitor: x0, x1, y0, y1

def bap(p, px=BPX, py=BPY): return (px + (p[0] - 300) * BPS, py + (p[1] - 620) * BPS)
def bcapa(q, px=BPX, py=BPY): return ((q[0] - px) / BPS + 300, (q[1] - py) / BPS + 620)
def _mx(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))
def _finb(extra=0.0):
    pal = ESCENA["palabras"]; return 0.10 + (pal[-1][1] if pal else 1.2) + extra
def _palb(i, default):
    pal = ESCENA["palabras"]; return 0.10 + pal[i][0] if pal and len(pal) > i else default

def _sala():
    im = grad((70, 78, 96), (98, 104, 120)); d = ImageDraw.Draw(im)
    for y in range(120, B_PISO, 110):                      # paneles de la pared
        d.line([(0, y), (W, y)], fill=(84, 92, 110), width=6)
    for x in range(0, W, 270):
        d.line([(x, 0), (x, B_PISO)], fill=(84, 92, 110), width=6)
    d.rectangle([0, B_PISO, W, H], fill=(58, 60, 70))
    for k in range(-8, 9):
        d.line([(540 + k * 120, B_PISO), (540 + k * 330, H)], fill=(48, 50, 60), width=4)
    d.rectangle([0, B_PISO - 16, W, B_PISO], fill=(40, 42, 50))
    # cartel NO TOCAR (rayas de peligro)
    x0, y0, x1, y1 = 770, 640, 990, 750
    d.rectangle([x0, y0, x1, y1], fill=(250, 210, 40), outline=BLACK, width=7)
    for k in range(-2, 12):
        d.polygon([(x0 + k * 26, y0), (x0 + k * 26 + 13, y0), (x0 + k * 26 + 13 - 20, y0 + 20), (x0 + k * 26 - 20, y0 + 20)], fill=BLACK)
    d.rectangle([x0 + 4, y0 + 20, x1 - 4, y0 + 24], fill=BLACK)
    f = F(58); tw = d.textlength("NO TOCAR", font=f)
    d.text(((x0 + x1 - tw) / 2, y0 + 30), "NO TOCAR", font=f, fill=(200, 30, 30), stroke_width=2, stroke_fill=BLACK)
    # pedestal
    d.rectangle([725, 1000, 855, 1330], fill=(150, 156, 170), outline=BLACK, width=8)
    d.rectangle([705, 990, 875, 1014], fill=(175, 180, 192), outline=BLACK, width=7)
    d.ellipse([735, 1310, 845, 1345], fill=(40, 42, 50))
    return im
SALA = None

def boton(im, apretado=0.0, brillo=0.0):
    d = ImageDraw.Draw(im); x, y = BOTON
    if brillo > 0:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        for r, a in ((150, 50), (110, 80), (80, 110)):
            gd.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(255, 40, 40, int(a * brillo)))
        im.alpha_composite(g); d = ImageDraw.Draw(im)
    dy = 9 * apretado
    d.rectangle([x - 62, y - 4, x + 62, y + 12], fill=(60, 60, 70), outline=BLACK, width=6)
    col = (255, int(60 + 120 * brillo), int(60 + 80 * brillo)) if brillo > 0 else (215, 30, 35)
    d.chord([x - 52, y - 40 + dy, x + 52, y + 26 + dy], 180, 360, fill=col, outline=BLACK, width=7)
    d.rectangle([x - 52, y - 7 + dy, x + 52, y + 2], fill=col)
    d.line([(x - 52, y + 2), (x + 52, y + 2)], fill=BLACK, width=6)
    d.ellipse([x - 26, y - 30 + dy, x - 6, y - 20 + dy], fill=(255, 200, 200))

def monitor(im, baja=1.0, texto="", barra=None, latido=0.0):
    """Pantalla que baja del techo: cuenta regresiva o mensaje."""
    if baja <= 0: return
    x0, x1, y0, y1 = MONI; off = (1 - baja) * -(y1 + 40)
    d = ImageDraw.Draw(im)
    d.line([((x0 + x1) / 2 - 80, 0), ((x0 + x1) / 2 - 80, y0 + off)], fill=BLACK, width=8)
    d.line([((x0 + x1) / 2 + 80, 0), ((x0 + x1) / 2 + 80, y0 + off)], fill=BLACK, width=8)
    d.rounded_rectangle([x0, y0 + off, x1, y1 + off], radius=22, fill=(25, 25, 32), outline=BLACK, width=10)
    d.rounded_rectangle([x0 + 18, y0 + 18 + off, x1 - 18, y1 - 18 + off], radius=12, fill=(12, 14, 18))
    if texto.isdigit():
        f = F(int(210 * (1 + 0.12 * latido))); tw = d.textlength(texto, font=f); th = 210 * (1 + 0.12 * latido)
        d.text(((x0 + x1 - tw) / 2, (y0 + y1) / 2 - th * 0.62 + off), texto, font=f, fill=(255, 50, 50), stroke_width=3, stroke_fill=(120, 0, 0))
    elif texto:
        f = F(50)
        for i, line in enumerate(texto.split("\n")):
            tw = d.textlength(line, font=f)
            d.text(((x0 + x1 - tw) / 2, y0 + 50 + i * 62 + off), line, font=f, fill=(90, 255, 140))
        if barra is not None:
            d.rectangle([x0 + 50, y1 - 70 + off, x1 - 50, y1 - 40 + off], outline=(90, 255, 140), width=5)
            d.rectangle([x0 + 56, y1 - 64 + off, x0 + 56 + (x1 - x0 - 112) * barra, y1 - 46 + off], fill=(90, 255, 140))

def _escena(im, t, rig, px=BPX, alto=0.0, brow=0.3, apretado=0.0, brillo=0.0, moni=None, sombra=True):
    global SALA
    if SALA is None: SALA = _sala()
    im.alpha_composite(SALA); d = ImageDraw.Draw(im)
    if moni: monitor(im, **moni)
    if sombra:
        k = 1 / (1 + alto / 200)
        d.ellipse([px - 150 * k, BPY + 272, px + 150 * k, BPY + 304], fill=(40, 42, 52))
    boton(im, apretado, brillo)
    paste(im, duck_layer("stand", mouth=boca(t, ESCENA["palabras"], 0.10), brow=brow, t=t, rig=rig), px, BPY - alto, BPS)

TOQUE = bcapa((BOTON[0] - 6, BOTON[1] - 30))         # donde va la mano para que la punta del indice toque el boton
def mano_boton(arriba=14.0, extra=(0.0, 0.0)):
    return {"mano": (TOQUE[0] + extra[0], TOQUE[1] - 26 - arriba + extra[1]), "ang": 1.45, "dedos": GESTOS["senalar"]}

@lru_cache(maxsize=None)
def _andar(desde, hasta, inicio, modo):
    return Andar(desde, hasta, inicio, modo, BPS)
def _rig_andar(e):
    return {k: e[k] for k in ("pies", "pies_giro", "rodillas", "bob", "baja", "lean", "cabeza", "mirar", "brazos", "copete", "copete_esc")}

def _cam(z, foco): 
    zw, zh = W / z, H / z
    return z, (foco[0] - zw / 2) / max(1, W - zw), (foco[1] - zh / 2) / max(1, H - zh), 0

# 1. GANCHO: el dedo tiembla arriba del boton "NO TOCAR"
def b1(im, d, t, D):
    tb = temblor(t, 2.2 + 1.5 * tramo(t, 0.5, 1.5))
    br = {"der": mano_boton(14, tb), "izq": {"mano": REPOSO["izq"], "ang": 1.57, "dedos": GESTOS["relajada"]}}
    rig = dict(lean=5, brazos=br, mirar=mirar_a(bcapa(BOTON), 1.0), asomar=0.0, cabeza=3)
    _escena(im, t, rig, brow=0.9)
    z = claves(t, [(0, 2.3), (D, 2.0)])
    return _cam(z, (790, 860))

# 2. Lo mira a camara por encima de los anteojos
def b2(im, d, t, D):
    tb = temblor(t, 2.0)
    br = {"der": mano_boton(14, tb), "izq": {"mano": REPOSO["izq"], "ang": 1.57, "dedos": GESTOS["relajada"]}}
    rig = dict(lean=5, brazos=br, mirar=claves(t, [(0, mirar_a(bcapa(BOTON))), (0.25, (-0.05, 0.0))]),
               asomar=claves(t, [(0, 0.0), (0.2, 1.0)]), cabeza=claves(t, [(0, 3), (0.3, -4)]))
    _escena(im, t, rig, brow=claves(t, [(0, 0.9), (0.3, 1.3)]))
    z = claves(t, [(0, 1.7), (0.5, 1.32), (D, 1.3)])
    return _cam(z, claves(t, [(0, (680, 870)), (0.5, (600, 780)), (D, (600, 780))]))

# 3. Lo aprieta... y no pasa nada
def b3_t(): return _finb(0.15)
def b3(im, d, t, D):
    tp = b3_t()
    ap = tramo(t, tp, 0.1) * (1 - tramo(t, tp + 0.28, 0.12))
    br = {"der": mano_boton(14 * (1 - ap) - 2 * ap) if t < tp + 0.9 else
          {"mano": _mx(mano_boton()["mano"], REPOSO["der"], tramo(t, tp + 0.9, 0.35)), "ang": 1.57, "dedos": GESTOS["relajada"]},
          "izq": {"mano": REPOSO["izq"], "ang": 1.57, "dedos": GESTOS["relajada"]}}
    mir = claves(t, [(0, (-0.05, 0.0)), (0.5, mirar_a(bcapa(BOTON))), (tp + 0.9, mirar_a(bcapa(BOTON))), (tp + 1.05, (-0.05, 0.0))])
    rig = dict(lean=5 + 2 * ap, brazos=br, mirar=mir, asomar=claves(t, [(0, 1.0), (0.4, 0.0), (tp + 0.3, 0.0), (tp + 0.4, 1.0)]),
               cabeza=claves(t, [(0, -4), (0.5, 2), (tp + 0.9, 2), (tp + 1.1, -2)]))
    _escena(im, t, rig, brow=claves(t, [(0, 1.0), (tp, 1.0), (tp + 0.35, 1.2), (tp + 1.0, 0.1)]), apretado=ap)
    z = claves(t, [(0, 1.3), (tp - 0.1, 1.45), (tp + 0.8, 1.45), (tp + 1.0, 1.38)])
    return _cam(z, claves(t, [(0, (600, 780)), (tp - 0.1, (640, 800)), (D, (600, 790))]))
def b3_ev(pal, D):
    ESCENA["palabras"] = pal; tp = b3_t(); return [("clic", tp + 0.08), ("cricket", tp + 0.5)]
def b3_dur(pal): ESCENA["palabras"] = pal; return b3_t() + 1.45

# 4. "Nada? Que estafa": se encoge de hombros y se va... y atras el boton empieza a titilar
def b4_t(): return max(_finb(-0.25), 1.0)
def b4(im, d, t, D):
    tw = b4_t(); g = _andar(BPX, 235, round(tw, 3), "caminar"); e = g.estado(t)
    if t < tw:
        k = tramo(t, 0.05, 0.25) * (1 - tramo(t, tw - 0.3, 0.3))
        rig = dict(brazos={"izq": {"mano": _mx(REPOSO["izq"], (165, 520), k), "ang": -2.6, "dedos": GESTOS["abierta"]},
                           "der": {"mano": _mx(REPOSO["der"], (435, 520), k), "ang": -0.5, "dedos": GESTOS["abierta"]}},
                   bob=-8 * k, cabeza=-6 * k, mirar=(-0.05, 0.0), asomar=0.0)
    else:
        rig = _rig_andar(e)
    tb = tw + 0.55; bri = (0.5 + 0.5 * math.sin((t - tb) * 2 * math.pi * 2.5)) if t >= tb else 0.0
    _escena(im, t, rig, px=e["x"], alto=e["alto"], brow=claves(t, [(0, 0.8), (tw, -0.2)]), brillo=bri)
    return _cam(1.08, (560, 800))
def b4_ev(pal, D):
    ESCENA["palabras"] = pal; tw = b4_t(); g = _andar(BPX, 235, round(tw, 3), "caminar")
    ev = [("paso", tp, 0.7) for tp, _ in g.pisadas]
    tb = tw + 0.55
    ev += [("beep", tb + k * 0.4, 0.8) for k in range(int((D - tb) / 0.4) + 1) if tb + k * 0.4 < D]
    return ev
def b4_dur(pal):
    ESCENA["palabras"] = pal; tw = b4_t(); return _andar(BPX, 235, round(tw, 3), "caminar").fin + 0.55

# 5. "Y ese ruido?": se da vuelta, vuelve y baja la pantalla con la cuenta regresiva
def b5_t(): return _finb(0.1)
def b5(im, d, t, D):
    tw = b5_t(); g = _andar(235, BPX, round(tw, 3), "caminar"); e = g.estado(t)
    if t < tw:
        rig = dict(mirar=claves(t, [(0, (-0.3, 0.0)), (0.25, (0.95, 0.0))]), asomar=claves(t, [(0, 0.0), (0.2, 1.0)]),
                   cabeza=claves(t, [(0, 0), (0.25, 6)]), lean=claves(t, [(0, 0), (0.3, 3)]))
    else:
        rig = _rig_andar(e); rig["asomar"] = 1.0; rig["mirar"] = (0.95, 0.0)
    bri = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.5)
    tm = g.fin - 0.35
    moni = dict(baja=min(1.0, max(0.0, (t - tm) / 0.3)) * (1 + 0.06 * math.sin(max(0, t - tm - 0.3) * 18) * math.exp(-5 * max(0, t - tm - 0.3))),
                texto="10") if t >= tm else None
    _escena(im, t, rig, px=e["x"], alto=e["alto"], brow=1.0, brillo=bri, moni=moni)
    return _cam(claves(t, [(0, 1.08), (tm, 1.08), (tm + 0.4, 1.0)]), (560, 800))
def b5_ev(pal, D):
    ESCENA["palabras"] = pal; tw = b5_t(); g = _andar(235, BPX, round(tw, 3), "caminar")
    ev = [("paso", tp, 0.7) for tp, _ in g.pisadas] + [("beep", k * 0.4, 0.8) for k in range(int(D / 0.4) + 1)]
    return ev + [("whoosh", g.fin - 0.35), ("boom", g.fin - 0.05, 0.5)]
def b5_dur(pal):
    ESCENA["palabras"] = pal; return _andar(235, BPX, round(b5_t(), 3), "caminar").fin + 0.5

# 6. "Una cuenta regresiva?!": salta del susto, corre a buscar como apagarlo y vuelve
def b6_t(): return _finb(0.05)
def b6(im, d, t, D):
    sj = Salto(0.0, alto=70, vuelo=0.32, prepara=0.12, asienta=0.3, fuerza=0.8).estado(t)
    tr = b6_t(); ida = _andar(BPX, 190, round(tr, 3), "correr"); vuelta = _andar(190, BPX, round(ida.fin + 0.3, 3), "correr")
    if t < tr:
        k = tramo(t, 0.0, 0.2)
        rig = dict(brazos={"izq": {"mano": _mx(REPOSO["izq"], (160, 420), k), "ang": -2.3, "dedos": GESTOS["abierta"]},
                           "der": {"mano": _mx(REPOSO["der"], (440, 420), k), "ang": -0.8, "dedos": GESTOS["abierta"]}},
                   baja=sj["baja"], squash=sj["squash"], recoger=sj["recoger"], asomar=1.0, mirar=(0.5, -0.5),
                   copete_esc=1.0 + 0.35 * k, lean=-4 * k)
        x, alto = BPX, sj["alto"]
    else:
        g = ida if t < vuelta.t0 else vuelta; e = g.estado(t); rig = _rig_andar(e); x, alto = e["x"], e["alto"]
        rig["asomar"] = 1.0
        if ida.fin <= t < vuelta.t0:                       # mira para todos lados: no hay como apagarlo
            u = (t - ida.fin) / 0.3; rig["mirar"] = (-0.9 if u < 0.5 else 0.9, 0.0)
    n = max(7, 9 - int((t / D) * 3))
    bri = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 3)
    _escena(im, t, rig, px=x, alto=alto, brow=1.4, brillo=bri, moni=dict(texto=str(n), latido=max(0, 1 - ((t * 3 / D) % 1) * 4)))
    return _cam(1.0, (540, 960)) if t >= tr else _cam(claves(t, [(0, 1.25), (tr, 1.15)]), (620, 780))
def b6_ev(pal, D):
    ESCENA["palabras"] = pal; tr = b6_t(); ida = _andar(BPX, 190, round(tr, 3), "correr"); vu = _andar(190, BPX, round(ida.fin + 0.3, 3), "correr")
    return ([("boing", 0.05, 0.6), ("whoosh", tr)] + [("paso", tp, 0.9) for tp, _ in ida.pisadas + vu.pisadas] +
            [("tick", k * D / 3, 1.0) for k in range(3)])
def b6_dur(pal):
    ESCENA["palabras"] = pal; tr = b6_t(); ida = _andar(BPX, 190, round(tr, 3), "correr")
    return _andar(190, BPX, round(ida.fin + 0.3, 3), "correr").fin + 0.15

# 7. "Apagate! Apagate!": aprieta como loco, la cuenta sigue bajando
def b7_presses(D): return [0.15 + k * (D - 0.3) / 6 for k in range(6)]
def b7(im, d, t, D):
    ps = b7_presses(D); ap = 0.0
    for p0 in ps:
        u = (t - p0) / 0.16
        if 0 <= u <= 1: ap = math.sin(math.pi * u)
    tb = temblor(t, 4.0)
    br = {"der": mano_boton(14 * (1 - ap) - 2 * ap, tb), "izq": {"mano": (165, 430 + 20 * math.sin(t * 20)), "ang": -2.3, "dedos": GESTOS["garra"]}}
    rig = dict(lean=7, baja=8, brazos=br, mirar=mirar_a(bcapa(BOTON), 1.0), asomar=1.0, cabeza=4 + 3 * math.sin(t * 17), copete=6 * math.sin(t * 22))
    n = max(2, 6 - int(t / D * 5))
    _escena(im, t, rig, brow=-0.8, apretado=ap, brillo=0.5 + 0.5 * math.sin(t * 2 * math.pi * 4),
            moni=dict(texto=str(n), latido=max(0, 1 - ((t * 5 / D) % 1) * 4)))
    z, cx, cy, _ = _cam(1.3, (640, 800))
    return z, cx, cy, 5
def b7_ev(pal, D):
    return [("clic", p + 0.06, 0.9) for p in b7_presses(D)] + [("tick", k * D / 5, 1.0) for k in range(5)]
def b7_dur(pal): ESCENA["palabras"] = pal; return _finb(0.35)

# 8. "Bueno... fue un gusto.": se resigna, saluda a camara; 1... 0
def b8_t(): return _finb(0.35)
def b8(im, d, t, D):
    t0 = b8_t()
    k = tramo(t, 0.0, 0.35)
    ola = math.sin(max(0, t - _palb(1, 0.6)) * 11) * tramo(t, _palb(1, 0.6) - 0.2, 0.2) * (1 - tramo(t, t0 - 0.1, 0.2))
    br = {"der": {"mano": _mx(mano_boton(30)["mano"], (440 + 18 * ola, 430), k), "ang": -1.1 + 0.3 * ola, "dedos": GESTOS["abierta"]},
          "izq": {"mano": REPOSO["izq"], "ang": 1.57, "dedos": GESTOS["relajada"]}}
    rig = dict(brazos=br, mirar=(-0.03, 0.0), asomar=0.0, cabeza=claves(t, [(0, 4), (0.4, -3)]), lean=claves(t, [(0, 6), (0.4, -1)]))
    n = "1" if t < t0 else "0"
    _escena(im, t, rig, brow=claves(t, [(0, -0.6), (0.4, 0.7)]), brillo=(1.0 if t >= t0 else 0.5 + 0.5 * math.sin(t * 2 * math.pi * 4)),
            moni=dict(texto=n, latido=1.0 if t0 <= t < t0 + 0.2 else 0.0))
    if t0 <= t < t0 + 0.12:
        im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 200)))
    return _cam(claves(t, [(0, 1.25), (t0, 1.3), (t0 + 0.1, 1.38)]), (600, 780))
def b8_ev(pal, D):
    ESCENA["palabras"] = pal; t0 = b8_t(); return [("tick", 0.0, 1.0), ("tick", t0, 1.0), ("ding", t0 + 0.02, 0.9)]
def b8_dur(pal): ESCENA["palabras"] = pal; return b8_t() + 0.75

# 9. "REINICIANDO VIDEO": "No... otra vez no." -> se rebobina todo (el final engancha con el principio)
def b9(im, d, t, D):
    k = tramo(t, 0.15, 0.3)
    tapa = tramo(t, _palb(1, 0.9) - 0.1, 0.25)
    br = {"izq": {"mano": _mx(REPOSO["izq"], (290, 262), tapa), "ang": lerp(1.57, -1.4, tapa), "dedos": GESTOS["abierta"]},
          "der": {"mano": REPOSO["der"], "ang": 1.57, "dedos": GESTOS["relajada"]}}
    rig = dict(brazos=br, mirar=claves(t, [(0, (0.0, 0.0)), (0.2, (0.8, -0.9))]), asomar=claves(t, [(0, 0.0), (0.2, 1.0)]) * (1 - tapa),
               cabeza=claves(t, [(0, 0), (0.25, -5), (0.9, -5), (1.2, 8)]), bob=6 * tapa)
    _escena(im, t, rig, brow=claves(t, [(0, 0.7), (0.3, 1.2), (0.9, -0.3)]),
            moni=dict(texto="REINICIANDO\nVIDEO...", barra=min(1.0, t / max(0.5, D - 0.1))))
    return _cam(1.25, (620, 760))
def b9_dur(pal): ESCENA["palabras"] = pal; return _finb(0.25)

BOTON_ESC = [
    S("Si toco este *botón...* pasa algo *terrible.*", b1, [("heart", 0.0)], quiet=True),
    S("Nadie sabe *qué.*", b2, [("heart", 0.0)], quiet=True),
    S("Una vez sola. Para *saber.*", b3, b3_ev, quiet=True, dur=b3_dur),
    S("¿Nada? Qué *estafa.*", b4, b4_ev, dur=b4_dur),
    S("¿Y ese *ruido?*", b5, b5_ev, quiet=True, dur=b5_dur),
    S("¡¿Una *cuenta regresiva?!*", b6, b6_ev, quiet=True, dur=b6_dur),
    S("¡*Apagate!* ¡*Apagate!*", b7, b7_ev, quiet=True, dur=b7_dur),
    S("Bueno... fue un *gusto.*", b8, b8_ev, quiet=True, dur=b8_dur),
    S("No... otra vez *no.*", b9, [("rebobinar", 1.0)], quiet=True, dur=b9_dur),
]


STORIES = {"saltar": ("Pato Clip - Todos saltamos", SALTO), "uruguay": ("Pato Clip - Todos a Uruguay", URUGUAYS),
           "dormir": ("Pato Clip - Nunca dormir", DORMIR),
           "herencia": ("Pato Clip - 100 millones en 24 horas", HERENCIA, herencia_hud),
           "pulso": ("Pato Clip - Pulso impecable (prueba)", PULSO),
           "boton": ("Pato Clip - El boton prohibido", BOTON_ESC, None, {"rebobinar": 1.1})}

# ---------------------------------------------------------------- timing / subs
def plan(scenes):
    t = 0; out = []
    for sc in scenes:
        words = len(sc["text"].split())
        dur = max(2.4, 0.9 + 0.33 * words)
        out.append((t, t + dur, sc)); t += dur
    return out, t + 0.6

WORDT = None   # tiempos por palabra (palabras.json), relativos a cada escena
def chunks_for(a, b, txt, wt=None):
    words = txt.split(); groups, g = [], []
    hot = set(); inside = False
    for i, w in enumerate(words):
        if w.startswith("*"): inside = True
        if inside: hot.add(i)
        if w.rstrip(",.!?:;").endswith("*"): inside = False
    words = [w.replace("*", "") for w in words]
    idx = 0
    gi = []; hots = []; gidx = []
    for w in words:
        g.append(w); gi.append(idx); idx += 1
        if len(g) == 3 or w.endswith((",", ".", "...", "?", "!", ":")):
            groups.append(g); hots.append([k in hot for k in gi]); gidx.append(gi); g = []; gi = []
    if g: groups.append(g); hots.append([k in hot for k in gi]); gidx.append(gi)
    if wt and len(wt) == len(words):
        out = []
        for n, (gr, h, ix) in enumerate(zip(groups, hots, gidx)):
            s0 = a + wt[ix[0]][0] - 0.05
            e0 = a + wt[gidx[n + 1][0]][0] - 0.05 if n + 1 < len(groups) else b - 0.05
            out.append((max(a, s0) if n else a, e0, [x.upper() for x in gr], h))
        return out
    total = sum(len(" ".join(x)) + 4 for x in groups); tc = a; out = []
    for gr, h in zip(groups, hots):
        d = (b - a - 0.15) * (len(" ".join(gr)) + 4) / total
        out.append((tc, tc + d, [x.upper() for x in gr], h)); tc += d
    return out

# ---------------------------------------------------------------- audio
SR = 44100
def synth(events, total, quiet=()):
    out = np.zeros(int(SR * (total + 1)))
    rng = np.random.default_rng(2)
    def add(sig, t, g=1.0):
        i = int(t * SR); j = min(len(out), i + len(sig))
        if i < len(out): out[i:j] += sig[: j - i] * g
    def tone(f0, f1, dur, sq=False):
        n = int(dur * SR); f = np.linspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(ph); return np.sign(s) * 0.6 if sq else s
    def env(n, a=0.005, r=0.1):
        e = np.ones(n); na, nr = max(1, int(a * SR)), max(1, int(r * SR))
        e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e
    def lp(x, k): return np.convolve(x, np.ones(k) / k, mode="same")
    def noise(d): return rng.uniform(-1, 1, int(d * SR))
    S_ = {
        "whoosh": lambda: lp(noise(0.45), 18) * np.sin(np.linspace(0, np.pi, int(0.45 * SR))) ** 2 * 2.0,
        "ding": lambda: (tone(1320, 1320, 0.6) + 0.5 * tone(1980, 1980, 0.6)) * np.exp(-np.linspace(0, 6, int(0.6 * SR))) * 0.6,
        "tick": lambda: tone(1800, 900, 0.05) * env(int(0.05 * SR), 0.001, 0.04),
        "boom": lambda: (tone(120, 35, 1.2) + lp(noise(1.2), 8)) * np.exp(-np.linspace(0, 4, int(1.2 * SR))),
        "cricket": lambda: np.concatenate([tone(4200, 4200, 0.05) * env(int(0.05 * SR), 0.005, 0.02) if k % 4 < 3 else np.zeros(int(0.05 * SR)) for k in range(24)]) * 0.35,
        "crowd": lambda: lp(noise(2.0), 40) * 1.5 * env(int(2.0 * SR), 0.3, 0.5),
        "pop": lambda: tone(500, 1200, 0.1) * env(int(0.1 * SR), 0.002, 0.08) * 0.7,
        "boing": lambda: np.sin(2 * np.pi * np.cumsum(180 + 70 * np.sin(np.linspace(0, 40, int(0.8 * SR))) * np.exp(-np.linspace(0, 4, int(0.8 * SR)))) / SR) * np.exp(-np.linspace(0, 4, int(0.8 * SR))) * 0.8,
        "moo": lambda: lp(tone(140, 110, 1.0, sq=True), 30) * env(int(1.0 * SR), 0.1, 0.3) * 0.9,
        "sad": lambda: np.concatenate([lp(tone(f, f * (0.96 if i == 3 else 1), 0.42 if i < 3 else 1.0, sq=True), 8) * env(int((0.42 if i < 3 else 1.0) * SR), 0.02, 0.12) for i, f in enumerate((392, 370, 349, 330))]) * 0.35,
        "cash": lambda: np.concatenate([tone(2400, 2400, 0.08) * np.exp(-np.linspace(0, 5, int(0.08 * SR))), tone(3200, 3200, 0.4) * np.exp(-np.linspace(0, 6, int(0.4 * SR)))]) * 0.6,
        "snore": lambda: lp(noise(0.9), 60) * np.sin(np.linspace(0, np.pi, int(0.9 * SR))) * 2.5,
        "scratch": lambda: lp(noise(0.35), 3) * np.sin(2 * np.pi * np.cumsum(np.linspace(900, 150, int(0.35 * SR))) / SR) * env(int(0.35 * SR), 0.005, 0.1) * 1.2,
        "riser": lambda: (lp(noise(1.6), 6) * 0.5 + tone(200, 1400, 1.6) * 0.4) * np.linspace(0, 1, int(1.6 * SR)) ** 2,
        "heart": lambda: np.concatenate([tone(60, 40, 0.12) * np.exp(-np.linspace(0, 8, int(0.12 * SR))), np.zeros(int(0.08 * SR)),
                                         tone(55, 38, 0.12) * np.exp(-np.linspace(0, 8, int(0.12 * SR))), np.zeros(int(0.48 * SR))] * 2) * 1.6,
        "rimshot": lambda: np.concatenate([lp(noise(0.06), 2) * env(int(0.06 * SR), 0.001, 0.05), np.zeros(int(0.1 * SR)),
                                           lp(noise(0.06), 2) * env(int(0.06 * SR), 0.001, 0.05), np.zeros(int(0.08 * SR)),
                                           (lp(noise(0.7), 2) * 0.6 + tone(330, 330, 0.7) * 0.3) * np.exp(-np.linspace(0, 5, int(0.7 * SR)))]),
        "crash": lambda: (lp(noise(0.9), 2) * np.exp(-np.linspace(0, 7, int(0.9 * SR))) * 1.2
                          + np.concatenate([sum(tone(f, f, 0.6) * np.exp(-np.linspace(0, 9, int(0.6 * SR))) for f in (2600, 3700, 5100)) * 0.25,
                                            np.zeros(int(0.9 * SR) - int(0.6 * SR))])
                          + tone(140, 50, 0.9) * np.exp(-np.linspace(0, 8, int(0.9 * SR))) * 0.8),
        "beep": lambda: np.sign(np.sin(2 * np.pi * 1050 * np.arange(int(0.11 * SR)) / SR)) * env(int(0.11 * SR), 0.003, 0.03) * 0.25,
        "clic": lambda: np.concatenate([tone(2200, 1400, 0.025) * 0.8, tone(160, 90, 0.08) * np.exp(-np.linspace(0, 8, int(0.08 * SR)))]) * 0.9,
        "rebobinar": lambda: (tone(1400, 180, 1.1) * (0.6 + 0.4 * np.sign(np.sin(np.linspace(0, 140, int(1.1 * SR))))) * 0.35
                              + lp(noise(1.1), 3) * 0.25) * env(int(1.1 * SR), 0.02, 0.1),
        "paso": lambda: (tone(150, 70, 0.07) * 0.8 + lp(noise(0.07), 4) * 0.5) * np.exp(-np.linspace(0, 9, int(0.07 * SR))) * 0.6,
        "swish": lambda: lp(noise(0.25), 6) * np.sin(np.linspace(0, np.pi, int(0.25 * SR))) * 1.4,
        "weird": lambda: (tone(300, 900, 2.5) * (0.5 + 0.5 * np.sin(np.linspace(0, 60, int(2.5 * SR))))) * env(int(2.5 * SR), 0.2, 0.5) * 0.4,
    }
    for name, t, g in events:
        add(S_[name](), t, g)
    for k in range(int(total / 0.5)):   # base ritmica (se calla en las escenas quiet)
        if any(qa <= k * 0.5 < qb for qa, qb in quiet): continue
        add(tone(120, 45, 0.15) * np.exp(-np.linspace(0, 12, int(0.15 * SR))), k * 0.5, 0.25)
        if k % 2: add(lp(noise(0.05), 2) * env(int(0.05 * SR), 0.001, 0.04), k * 0.5 + 0.25, 0.12)
    out = out[: int(SR * total)]
    return out / max(1e-6, np.abs(out).max()) * 0.85

def plan_audio(scenes, audio):
    """Una escena por frase: usa los N-1 silencios mas largos del audio como cortes."""
    import re
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                               capture_output=True, text=True).stdout)
    log = subprocess.run(["ffmpeg", "-i", audio, "-af", "silencedetect=noise=-32dB:d=0.2", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)]
    gaps = [(e - s_, s_, e) for s_, e in zip(st, en) if 0.3 < s_ < dur - 0.3]
    cuts = sorted(sorted(gaps, reverse=True)[: len(scenes) - 1], key=lambda g: g[1])
    bounds = [0.0] + [(g[1] + g[2]) / 2 for g in cuts] + [dur]
    if len(bounds) != len(scenes) + 1:
        print("aviso: no se detectaron suficientes pausas, se reparte el tiempo por palabras")
        tl, tot = plan(scenes); k = dur / tot
        return [(a * k, b * k, sc) for a, b, sc in tl], dur
    return [(bounds[i], bounds[i + 1], sc) for i, sc in enumerate(scenes)], dur

def plan_bounds(scenes, audio, bfile):
    """Tiempos exactos por escena desde armar_voz.py (una frase de voz = una escena)."""
    import json, os
    global WORDT
    pj = os.path.join(os.path.dirname(bfile), "palabras.json")
    if os.path.exists(pj): WORDT = json.load(open(pj))
    b = json.load(open(bfile))
    assert len(b) == len(scenes), f"{len(b)} frases vs {len(scenes)} escenas"
    return [(x[0], x[1], sc) for x, sc in zip(b, scenes)], b[-1][1]

def alargar(timeline, total, audio):
    """Escenas con dur minima: corre las siguientes y mete silencio en la voz para no desincronizar."""
    out, shift, pads = [], 0.0, []
    for n, (a, b, sc) in enumerate(timeline):
        dmin = sc.get("dur") or 0
        if callable(dmin): dmin = dmin(WORDT[n] if WORDT else None)   # duracion segun los tiempos de la frase
        extra = max(0.0, dmin - (b - a))
        out.append((a + shift, b + shift + extra, sc))
        if extra: pads.append((b, extra))
        shift += extra
    if not pads or not audio:
        return out, total + shift, audio
    with wave.open(audio) as f:
        p = f.getparams(); raw = np.frombuffer(f.readframes(p.nframes), np.int16).reshape(-1, p.nchannels)
    parts, prev = [], 0
    for b, extra in pads:
        cut = min(len(raw), int(b * p.framerate)); parts += [raw[prev:cut], np.zeros((int(extra * p.framerate), p.nchannels), np.int16)]; prev = cut
    parts.append(raw[prev:])
    padded = audio.rsplit(".", 1)[0] + "_alargada.wav"
    with wave.open(padded, "wb") as f:
        f.setnchannels(p.nchannels); f.setsampwidth(2); f.setframerate(p.framerate); f.writeframes(np.concatenate(parts).tobytes())
    return out, total + shift, padded

def render(key, audio=None, out_dir=".", bounds=None, solo=None, fotos=None):
    """solo: indices de escenas a renderizar (previsualizacion sin el episodio entero).
    fotos: tiempos (s) en los que se guardan PNG en vez de video (control de calidad rapido)."""
    global WORDT
    entry = STORIES[key]; title, scenes = entry[0], entry[1]
    hud = entry[2] if len(entry) > 2 else None
    opts = entry[3] if len(entry) > 3 else {}
    if solo is not None and audio:
        raise SystemExit("--solo es para previsualizar sin voz; con voz se renderiza la historia entera")
    if solo is not None:
        scenes = [scenes[i] for i in solo]; title += " - escenas " + ",".join(map(str, solo))
    if audio and bounds: timeline, total = plan_bounds(scenes, audio, bounds)
    elif audio: timeline, total = plan_audio(scenes, audio)
    else: timeline, total = plan(scenes)
    timeline, total, audio = alargar(timeline, total, audio)
    chunks = []; events = []
    for n, (a, b, sc) in enumerate(timeline):
        cs = chunks_for(a, b, sc["text"], WORDT[n] if WORDT else None)
        if sc.get("dur") and WORDT and WORDT[n]:      # escena alargada: el subtitulo se va cuando termina la frase
            c = cs[-1]; cs[-1] = (c[0], min(c[1], a + 0.1 + WORDT[n][-1][1] + 0.45), c[2], c[3])
        chunks += cs
        events.append(("whoosh", max(0, a - 0.15), 0.5))
        if callable(sc["ev"]):        # sonidos en segundos desde el inicio de la escena (sincronizados con la actuacion)
            for e in sc["ev"](WORDT[n] if WORDT else None, b - a):
                events.append((e[0], a + e[1], e[2] if len(e) > 2 else 1.0))
        else:
            for name, f in sc["ev"]:
                events.append((name, a + f * (b - a), 1.0))
    anim.CHUNKS = chunks
    R = opts.get("rebobinar", 0.0) if solo is None else 0.0   # final que se rebobina hasta el primer cuadro (loop)
    fin_esc = total
    def cuadro(t, subs=True):
        if R and t >= fin_esc:                       # rebobinado: acelera hacia atras y termina en el cuadro 0
            u = min(1.0, (t - fin_esc) / max(1e-6, R - 3.0 / FPS))
            if u >= 1.0:                             # ultimos cuadros = cuadro 0 exacto (loop sin costura)
                return cuadro(0.0, subs=subs)
            ts = (fin_esc - 1.0 / FPS) * (1 - u ** 1.6)
            im = cuadro(ts, subs=False).convert("RGBA")
            if u < 0.999:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
                for y in range(0, H, 6): od.line([(0, y), (W, y)], fill=(0, 0, 0, 40), width=2)
                yb = int((t * 2400) % H); od.rectangle([0, yb, W, yb + 26], fill=(255, 255, 255, 60))
                for k in (0, 1):                     # simbolo de rebobinar
                    x = 160 + k * 90; od.polygon([(x, 230), (x + 90, 170), (x + 90, 290)], fill=(255, 255, 255, 230), outline=BLACK)
                im.alpha_composite(ov)
            return im.convert("RGB")
        a, b, sc = next(((a, b, s) for a, b, s in timeline if a <= t < b), timeline[-1])
        n = timeline.index((a, b, sc)); ESCENA.update(i=n, palabras=WORDT[n] if WORDT else None)
        tl = min(t - a, b - a)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
        z, cx, cy, shake = sc["fn"](im, d, tl, b - a)
        im = camera(im, z, cx, cy, shake=shake, t=t)
        if 0 <= tl < 0.08 and a > 0:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
        if hud: hud(im, t, n, tl, b - a)
        if subs: draw_sub(im, t)
        ImageDraw.Draw(im).text((40, 60), "MODO CLIP", font=F(52), fill=CYAN, stroke_width=5, stroke_fill=BLACK)
        return im.convert("RGB")
    if fotos:
        for t in fotos:
            cuadro(t).save(f"{out_dir}/{key}_{t:05.2f}.png"); print("foto", f"{out_dir}/{key}_{t:05.2f}.png")
        return
    total += R
    nf = int(total * FPS)
    vid = f"{out_dir}/{key}_v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(nf):
        p.stdin.write(cuadro(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    fx = synth(events, total, [(a, b) for a, b, sc in timeline if sc.get("quiet")])
    wav = f"{out_dir}/{key}_a.wav"
    with wave.open(wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((fx * 32767).astype(np.int16).tobytes())
    final = f"{out_dir}/{title}.mp4"
    if audio:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", audio, "-i", wav, "-filter_complex",
                        "[1:a]volume=1.0[v];[2:a]volume=0.3[s];[v][s]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", final], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-af", "loudnorm=I=-14:TP=-1.5", "-shortest", final], check=True)
    print("ok", final, round(total, 1))

if __name__ == "__main__":
    # uso: python3 stories.py <clave> [--audio voz.wav --bounds voz.bounds.json] [--out carpeta]
    #      previsualizar escenas sueltas sin voz: --solo 3,4     fotogramas de control: --fotos 1.5,2.0
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("keys", nargs="*"); ap.add_argument("--audio"); ap.add_argument("--bounds"); ap.add_argument("--out", default=".")
    ap.add_argument("--solo"); ap.add_argument("--fotos"); ap.add_argument("--fps", type=int)
    a = ap.parse_args(ARGS)
    if a.fps: FPS = anim.FPS = a.fps          # 60 fps para movimiento mas fluido (mas lento de renderizar)
    solo = [int(x) for x in a.solo.split(",")] if a.solo else None
    fotos = [float(x) for x in a.fotos.split(",")] if a.fotos else None
    for k in a.keys or list(STORIES):
        render(k, a.audio, a.out, a.bounds, solo, fotos)
