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


# ---- PILOTO: El tiro imposible (florero de la abuela)
from acciones import Lanzamiento, gesto, GESTOS, emocion, Resorte, REPOSO

PISO_F = 1255                              # linea del zocalo: el piso queda arriba de los subtitulos
FPX, FPY, FPS_ = 330, 1040, 1.55           # cadera del pato en pantalla y escala
TACHO = (860, 1345, 220, 180)              # centro x, base y, alto, ancho de la boca
BOCA_T = (860, 1140)                       # donde entra el bollo
BORDE = (785, 1128)                        # borde izquierdo del tacho (donde pega el tiro imposible)
ESTANTE = (740, 980, 700)                  # x0, x1, y de la tabla
FLOR_X = 792                               # base del florero sobre el estante
CRASH = (760, 1338)                        # donde cae el florero

def fap(p, px=FPX, py=FPY): return (px + (p[0] - 300) * FPS_, py + (p[1] - 620) * FPS_)
def fcapa(q, px=FPX, py=FPY): return ((q[0] - px) / FPS_ + 300, (q[1] - py) / FPS_ + 620)
def parab(a, b, f, alt):
    f = max(0.0, min(1.0, f))
    return (lerp(a[0], b[0], f), lerp(a[1], b[1], f) - alt * 4 * f * (1 - f))

def living():
    im = grad((242, 226, 198), (250, 238, 214)); d = ImageDraw.Draw(im)
    for x in range(20, W, 72):
        d.line([(x, 0), (x, PISO_F)], fill=(234, 214, 186), width=14)
    d.rectangle([0, PISO_F, W, H], fill=(168, 118, 78))
    for y in range(PISO_F + 60, H, 85):
        d.line([(0, y), (W, y)], fill=(148, 102, 66), width=4)
    d.rectangle([0, PISO_F - 22, W, PISO_F], fill=WHITE, outline=BLACK, width=6)
    # puerta entreabierta (de ahi viene la abuela)
    d.rectangle([1000, 470, W + 10, PISO_F - 22], fill=(120, 80, 50), outline=BLACK, width=8)
    d.rectangle([1018, 488, W + 10, PISO_F - 22], fill=(40, 30, 28))
    # estante
    x0, x1, y = ESTANTE
    d.rectangle([x0, y, x1, y + 24], fill=(150, 100, 60), outline=BLACK, width=7)
    for bx in (x0 + 40, x1 - 40):
        d.polygon([(bx - 8, y + 24), (bx + 8, y + 24), (bx + 8, y + 70)], fill=(120, 80, 50), outline=BLACK)
    # municion: bollos ya usados al lado del pato
    for k, (bx, by) in enumerate(((70, 1318), (118, 1326), (92, 1290))):
        bollo(d, bx, by, 24, k * 50)
    return im

def bollo(d, x, y, r=24, rot=0):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(248, 248, 244), outline=BLACK, width=max(3, int(r / 5)))
    for k in range(3):
        a = math.radians(rot + 120 * k)
        d.line([(x + r * 0.15 * math.cos(a), y + r * 0.15 * math.sin(a)),
                (x + r * 0.7 * math.cos(a + 0.5), y + r * 0.7 * math.sin(a + 0.5))], fill=(150, 150, 150), width=max(2, int(r / 9)))

def tacho(d):
    cx, by, h, w = TACHO
    d.polygon([(cx - w / 2, by - h), (cx + w / 2, by - h), (cx + w / 2 - 22, by), (cx - w / 2 + 22, by)],
              fill=(90, 130, 160), outline=BLACK, width=9)
    for k in (-1, 0, 1):
        d.line([(cx + k * 45, by - h + 30), (cx + k * 38, by - 20)], fill=(70, 105, 135), width=8)
    d.ellipse([cx - w / 2 - 6, by - h - 16, cx + w / 2 + 6, by - h + 16], fill=(50, 70, 90), outline=BLACK, width=9)

def _flor(d, x, y, col, r=16, falta=0):
    for k in range(5 - falta):
        a = math.radians(72 * k - 90)
        d.ellipse([x + r * math.cos(a) - r * 0.75, y + r * math.sin(a) - r * 0.75,
                   x + r * math.cos(a) + r * 0.75, y + r * math.sin(a) + r * 0.75], fill=col, outline=BLACK, width=4)
    d.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55], fill=(255, 210, 60), outline=BLACK, width=4)

def _florero_capa(flores=3):
    L = Image.new("RGBA", (700, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    c, b = 350, 350
    tallos = [((c - 10, b - 112), (c - 48, b - 225), (235, 70, 90)), ((c, b - 112), (c + 6, b - 262), (250, 140, 40)),
              ((c + 10, b - 112), (c + 52, b - 215), (200, 90, 220))][:flores]
    for p0, p1, col in tallos:
        d.line([p0, p1], fill=(60, 140, 60), width=8)
        d.ellipse([p0[0] / 2 + p1[0] / 2 - 14, (p0[1] + p1[1]) / 2 - 7, p0[0] / 2 + p1[0] / 2 + 6, (p0[1] + p1[1]) / 2 + 7],
                  fill=(90, 170, 80), outline=BLACK, width=3)
    d.ellipse([c - 62, b - 120, c + 62, b], fill=(70, 120, 205), outline=BLACK, width=8)
    d.rectangle([c - 24, b - 148, c + 24, b - 100], fill=(70, 120, 205), outline=BLACK, width=8)
    d.rectangle([c - 16, b - 104, c + 16, b - 96], fill=(70, 120, 205))
    d.arc([c - 46, b - 92, c + 46, b - 28], start=20, end=160, fill=WHITE, width=7)
    for x in (c - 28, c, c + 28):
        d.ellipse([x - 6, b - 66, x + 6, b - 54], fill=WHITE)
    for p0, p1, col in tallos:
        _flor(d, p1[0], p1[1], col)
    return L
FLORERO = _florero_capa(); FLORERO2 = _florero_capa(2)

def pegar_florero(im, x, y, ang, capa=FLORERO):
    im.alpha_composite(capa.rotate(-ang, resample=Image.BICUBIC, center=(350, 350)), (int(x - 350), int(y - 350)))

def pedazos(d):
    x, y = CRASH
    d.ellipse([x - 150, y - 14, x + 130, y + 22], fill=(150, 190, 230))
    for dx, dy, s, a in ((-110, -4, 26, 10), (-50, 6, 36, 80), (10, -2, 30, 200), (70, 8, 24, 300), (115, -6, 18, 40), (-20, -14, 20, 150)):
        pts = [(x + dx + s * math.cos(math.radians(a + k * 130)), y + dy + 0.6 * s * math.sin(math.radians(a + k * 130))) for k in range(3)]
        d.polygon(pts, fill=(70, 120, 205), outline=BLACK, width=5)
    d.line([(x - 80, y + 4), (x - 140, y - 40)], fill=(60, 140, 60), width=8); _flor(d, x - 140, y - 40, (235, 70, 90), 14)
    d.line([(x + 40, y + 6), (x + 100, y - 30)], fill=(60, 140, 60), width=8); _flor(d, x + 100, y - 30, (200, 90, 220), 14)

def flor_cabeza(caida=0.0, falta=0, esc=1.0):
    """Flor naranja clavada en el copete (se dibuja en la capa de la cabeza: gira con ella)."""
    def f(d, o):
        base = (318 + o[0], 188 + o[1])
        tip = _rot_((356, 104), (318, 188), caida)
        tip = (tip[0] + o[0], tip[1] + o[1])
        d.line([base, tip], fill=(60, 140, 60), width=8)
        m = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2)
        d.ellipse([m[0] - 2, m[1] - 8, m[0] + 24, m[1] + 6], fill=(90, 170, 80), outline=BLACK, width=3)
        _flor(d, tip[0], tip[1], (250, 140, 40), 18 * esc, falta)
    return f

def _rot_(p, c, ang):
    a = math.radians(ang); x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))

def pedazo_mano(h):
    """Pedazo del florero en la mano escondida: asoma por el costado del cuerpo."""
    def f(d):
        x, y = h
        d.polygon([(x - 10, y - 4), (x + 80, y - 70), (x + 108, y - 22), (x + 40, y + 18)], fill=(70, 120, 205), outline=BLACK, width=6)
        d.arc([x + 30, y - 52, x + 96, y + 4], start=200, end=320, fill=WHITE, width=6)
    return f

LIVING = None
def _fondo(im):
    global LIVING
    if LIVING is None: LIVING = living()
    im.alpha_composite(LIVING)

def _pato(im, t, rig, px=FPX, py=FPY, brow=0.3, sombra=True):
    d = ImageDraw.Draw(im)
    if sombra:
        d.ellipse([px - 150, py + 270, px + 150, py + 304], fill=(140, 96, 62))
    paste(im, duck_layer("stand", mouth=boca(t, ESCENA["palabras"], 0.10), brow=brow, t=t, rig=rig), px, py, FPS_)

def _fin_frase(extra=0.0):
    pal = ESCENA["palabras"]
    return 0.10 + (pal[-1][1] if pal else 1.2) + extra

def _palabra(i, default):
    pal = ESCENA["palabras"]
    return 0.10 + pal[i][0] if pal and len(pal) > i else default

def _tiro(im, t, lz, px=FPX, cae_en=None):
    """Dibuja el bollo en vuelo (pantalla) y devuelve el estado del brazo que tira."""
    e = lz.estado(t)
    return e

def _tiro_rig(e, extra_brazos=None, bollo_r=24):
    br = {"der": {"mano": e["mano"], "ang": e["ang"], "dedos": e["dedos"]}}
    if e["objeto"] == "mano":
        h = e["mano"]; br["der"]["objetos"] = [lambda d_, h=h: bollo(d_, h[0] + 6, h[1] - 18, bollo_r, 0)]
    if extra_brazos: br.update(extra_brazos)
    return br

def _objs(br):
    out = []
    for b in br.values():
        out += b.pop("objetos", []) if not b.get("detras") else []
    return out

def _escena_tiro(im, t, D, t_tiro, px=FPX, extra=None, mir=None, asomar=0.0, brow=0.4, lean0=0.0, bob=0.0, cabeza=0.0, carga=0.32, vuelo=0.55):
    lz = Lanzamiento("der", t_tiro, BOCA_T, lambda p: fap(p, px), carga=carga, suelta=0.12, vuelo=vuelo, altura=300)
    e = lz.estado(t)
    br = _tiro_rig(e, extra)
    objs = _objs(br)
    obj = e["objeto"]
    if mir is None:
        mir = mirar_a(fcapa(BOCA_T, px), 0.9) if obj != "mano" or t > t_tiro else (0.3, 0.1)
    rig = dict(lean=lean0 + e["lean"], bob=bob, mirar=mir, asomar=asomar, cabeza=cabeza, brazos=br, objetos=objs)
    _fondo(im); d = ImageDraw.Draw(im)
    entra = lz.t_suelta + vuelo
    if isinstance(obj, tuple):
        bollo(d, obj[0], obj[1], 24 * FPS_ * 0.8, e["rot"])
    tacho(d)
    _pato(im, t, rig, px, brow=brow)
    return entra

def _ev_tiro(t_tiro_fn, vuelo=0.55, carga=0.32):
    def ev(pal, D):
        ESCENA["palabras"] = pal
        tt = t_tiro_fn()
        return [("whoosh", tt + carga, 0.6), ("swish", tt + carga + 0.12 + vuelo), ("ding", tt + carga + 0.12 + vuelo + 0.05)]
    return ev

# 1. Arranca con la accion: el bollo ya esta en el aire en el primer segundo
def p1_t(): return max(0.0, _palabra(2, 0.9) - 0.44 - 0.55 + 0.05)
def p1(im, d, t, D):
    tt = p1_t()
    _escena_tiro(im, t, D, tt, brow=0.7, cabeza=-3)
    z = claves(t, [(0, 1.16), (tt + 0.6, 1.1), (D, 1.08)])
    return encuadre(z, (560, 930)) + (0,)

# 2. Tres metros: da pasos para atras y la tira igual
def p2_t(): return _fin_frase(0.1)
def p2(im, d, t, D):
    tt = p2_t()
    k = tramo(t, 0.15, 0.9)
    px = lerp(330, 240, k)
    paso = abs(math.sin(k * math.pi * 3)) * (0 < k < 1)
    extra = {"izq": {"mano": (200, 560), "ang": 2.6, "dedos": GESTOS["tres"]}} if t < tt else None
    _escena_tiro(im, t, D, tt, px=px, extra=extra, bob=-10 * paso, brow=0.8,
                 mir=(0.0, 0.0) if t < tt - 0.3 else None)
    return encuadre(1.02, (540, 960)) + (0,)

# 3. "Mira, mira. Ahora sin mirar": se tapa los ojos con la mano
def p3_t(): return _fin_frase(0.15)
def p3(im, d, t, D):
    tt = p3_t(); t_tapa = _palabra(2, 1.0) - 0.1
    entra = tt + 0.44 + 0.55
    tapa = tramo(t, t_tapa, 0.25) * (1 - tramo(t, entra + 0.35, 0.3))
    señala = gesto(t, [(0, "senalar"), (t_tapa - 0.2, "senalar"), (t_tapa, "abierta")])
    mano_iz = _mix((150, 470), (292, 262), tapa)
    extra = {"izq": {"mano": mano_iz, "ang": lerp(-2.6, -1.35, tapa), "dedos": señala}}
    mir = (0.0, 0.0) if t < entra + 0.6 else (0.3, 0.05)
    asomar = tramo(t, entra + 0.4, 0.2)
    _escena_tiro(im, t, D, tt, px=240, extra=extra, mir=mir, asomar=asomar, brow=claves(t, [(0, 0.6), (entra + 0.4, 1.1)]))
    return encuadre(1.06, (500, 960)) + (0,)

def _mix(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))

# 4. "Soy una leyenda del bollo de papel": pecho inflado, pulgar arriba, copete esponjado
def p4(im, d, t, D):
    k = tramo(t, 0.05, 0.3)
    br = {"der": {"mano": _mix(REPOSO["der"], (445, 430), k), "ang": 0.0, "dedos": gesto(t, [(0, "relajada"), (0.25, "pulgar")])},
          "izq": {"mano": _mix(REPOSO["izq"], (215, 600), k), "ang": 2.4, "dedos": GESTOS["puno"]}}
    rig = dict(lean=-4 * k, cabeza=-6 * k, bob=-4 * k, mirar=(0.0, -0.05), brazos=br,
               copete_esc=1.0 + 0.22 * k + 0.05 * math.sin(t * 9) * (1 - min(1, t)), panza=1.0 + 0.06 * k)
    _fondo(im); tacho(ImageDraw.Draw(im)); _pato(im, t, rig, 240, brow=1.0)
    return encuadre(1.18, (500, 800)) + (0,)

# 5. "Y ahora... el tiro imposible": se agacha, entrecierra, apunta
def p5(im, d, t, D):
    k = tramo(t, 0.1, 0.5)
    h = _mix(REPOSO["der"], (478, 395), k)
    br = {"der": {"mano": h, "ang": -1.4, "dedos": GESTOS["puno"], "objetos": [lambda d_: bollo(d_, h[0] + 6, h[1] - 18, 24, 0)]},
          "izq": {"mano": _mix(REPOSO["izq"], (150, 520), k), "ang": 3.0, "dedos": GESTOS["senalar"]}}
    objs = _objs(br)
    rig = dict(lean=3 * k, baja=16 * k, cabeza=5 * k, mirar=mirar_a(fcapa(BOCA_T, 240), 1.0), brazos=br, objetos=objs,
               asomar=0.0)
    _fondo(im); tacho(ImageDraw.Draw(im)); _pato(im, t, rig, 240, brow=lerp(0.3, -0.7, k))
    z = claves(t, [(0, 1.12), (D, 1.36)])
    return encuadre(z, (480, 770)) + (0,)

# 6. "Ahi va...": rebota en el borde, pega en el florero, el florero cae, la flor aterriza en el copete
def p6_tiempos():
    fin = _fin_frase()
    tt = fin + 0.35; carga, suelta, vuelo = 0.5, 0.14, 0.62
    tr = tt + carga + suelta + vuelo           # pega en el borde
    th = tr + 0.4                               # pega en el florero
    tf = th + 0.75                              # se cae del estante
    tc = tf + 0.42                              # se rompe
    tl = tc + 0.6                               # la flor aterriza en el copete
    return dict(tt=tt, carga=carga, suelta=suelta, vuelo=vuelo, tr=tr, th=th, tf=tf, tc=tc, tl=tl)
P6_DESPUES = 2.7                                # pausa incomoda despues de que aterriza la flor
CRESTA = (300, 100)                             # punto del copete en la capa
def p6(im, d, t, D):
    T = p6_tiempos(); px = 240
    lz = Lanzamiento("der", T["tt"], BORDE, lambda p: fap(p, px), carga=T["carga"], suelta=T["suelta"], vuelo=T["vuelo"], altura=330)
    e = lz.estado(t)
    br = _tiro_rig(e); objs = _objs(br)
    # el bollo: vuelo -> borde -> florero -> piso
    tr, th, tf, tc, tl = T["tr"], T["th"], T["tf"], T["tc"], T["tl"]
    vaso_c = (FLOR_X, ESTANTE[2] - 70)
    pb = None
    if isinstance(e["objeto"], tuple) and t < tr: pb = e["objeto"]
    elif tr <= t < th: pb = parab(BORDE, vaso_c, (t - tr) / (th - tr), 90)
    elif th <= t < th + 0.7:
        u = (t - th) / 0.7; pb = (lerp(vaso_c[0], vaso_c[0] + 90, u), vaso_c[1] - 60 * u + 700 * u * u * 0.95)
        pb = (pb[0], min(pb[1], 1330))
    elif t >= th + 0.7: pb = (vaso_c[0] + 92, 1330)
    # florero: se tambalea hacia la izquierda y se cae
    fx, fy, ang = FLOR_X, ESTANTE[2], 0.0; capa = FLORERO; roto = t >= tc
    if th <= t < tf:
        u = t - th; ang = -16 * math.sin(u * 15) * math.exp(-1.0 * u) - 30 * tramo(t, tf - 0.25, 0.25); fx -= 30 * tramo(t, tf - 0.3, 0.3)
    elif tf <= t < tc:
        u = (t - tf) / (tc - tf); fx = FLOR_X - 30 - 20 * u; fy = lerp(ESTANTE[2], CRASH[1], u * u); ang = -30 - 110 * u
    # mirada (ojos por encima de las gafas) sigue al bollo y despues a los pedazos; despues la camara
    sigue = pb if pb else BOCA_T
    if t >= tc: sigue = CRASH
    m_obj = mirar_a(fcapa(sigue, px), 1.0)
    t_cam = tl + 1.3
    mir = claves(t, [(0, (0.3, 0.1)), (tr - 0.1, m_obj), (t_cam, m_obj), (t_cam + 0.5, (-0.02, 0.0))]) if t < t_cam + 0.5 else (-0.02, 0.0)
    if t < t_cam: mir = m_obj
    asomar = tramo(t, tr - 0.15, 0.12)
    # se congela en el follow through; al romperse da un respingo chico
    resp = math.exp(-6 * (t - tc)) * math.sin(14 * (t - tc)) if t >= tc else 0.0
    flor = flor_cabeza() if t >= tl else None
    rig = dict(lean=e["lean"] - 3 * resp, bob=6 * resp, mirar=mir, asomar=asomar, brazos=br, objetos=objs,
               squash=0.05 * resp, copete_esc=1.0 - 0.18 * math.exp(-5 * max(0, t - tl)) * (t >= tl), en_cabeza=flor)
    _fondo(im); d = ImageDraw.Draw(im)
    if roto: pedazos(d)
    else: pegar_florero(im, fx, fy, ang)
    d = ImageDraw.Draw(im)
    if pb: bollo(d, pb[0], pb[1], 24 * FPS_ * 0.8, 400 * t)
    tacho(d)
    _pato(im, t, rig, px, brow=claves(t, [(0, 0.2), (tr, 0.6), (tc, 1.3), (tc + 0.8, 0.4)]))
    d = ImageDraw.Draw(im)
    if tc <= t < tl:                            # la flor vuela del piso al copete
        cr = fap(CRESTA, px)
        p = parab((CRASH[0] - 20, CRASH[1] - 30), (cr[0] + 40, cr[1] - 40), (t - tc) / (tl - tc), 260)
        rr = math.radians(540 * (t - tc))
        q = (p[0] + 50 * math.sin(rr), p[1] + 50 * math.cos(rr))
        d.line([p, q], fill=(60, 140, 60), width=12); _flor(d, p[0], p[1], (250, 140, 40), 26)
    if tc <= t < tc + 0.06:
        im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 110)))
    # camara: abierta para ver la trayectoria; despues se cierra en la cara para la pausa incomoda
    z = claves(t, [(0, 1.08), (tc + 1.2, 1.08), (t_cam, 1.08), (t_cam + 0.6, 1.4), (D, 1.45)])
    foco = claves(t, [(0, (560, 860)), (t_cam, (560, 860)), (t_cam + 0.6, (380, 780)), (D, (380, 770))])
    return encuadre(z, foco) + (14 * math.exp(-5 * (t - tc)) if t >= tc else 0,)
def p6_ev(pal, D):
    ESCENA["palabras"] = pal; T = p6_tiempos()
    return [("whoosh", T["tt"] + T["carga"], 0.6), ("boing", T["tr"]), ("pop", T["th"]), ("crash", T["tc"]),
            ("pop", T["tl"]), ("cricket", T["tl"] + 1.4)]
def p6_dur(pal):
    ESCENA["palabras"] = pal; return p6_tiempos()["tl"] + P6_DESPUES

# estado comun despues del choque
def _post(im, t, rig, px=240, brow=0.4, burbuja=0.0):
    _fondo(im); d = ImageDraw.Draw(im); pedazos(d); bollo(d, FLOR_X + 92, 1330, 24 * FPS_ * 0.8, 0); tacho(d)
    _pato(im, t, rig, px, brow=brow)
    if burbuja > 0:
        burbuja_abuela(im, burbuja)

def burbuja_abuela(im, k):
    d = ImageDraw.Draw(im)
    s = 0.6 + 0.4 * min(1, k) + 0.08 * math.sin(min(1, k) * math.pi)
    cx, cy, w, h = 790, 330, 470 * s, 190 * s
    d.polygon([(cx + 120 * s, cy + h / 2 - 10), (1030, 520), (cx + 190 * s, cy + h / 2 - 30)], fill=WHITE, outline=BLACK)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(50 * s), fill=WHITE, outline=BLACK, width=8)
    d.line([(cx + 120 * s, cy + h / 2 - 4), (cx + 190 * s, cy + h / 2 - 4)], fill=WHITE, width=10)
    f = F(int(64 * s))
    for i, line in enumerate(("¿¡QUÉ FUE", "ESE RUIDO!?")):
        tw = d.textlength(line, font=f)
        d.text((cx - tw / 2, cy - 72 * s + i * 72 * s), line, font=f, fill=(200, 40, 40), stroke_width=3, stroke_fill=BLACK)

# 7. "Eso... no paso.": lo niega mirando a camara; despues grita la abuela y se sobresalta
def p7_tiempos():
    fin = _fin_frase(); return fin + 0.45
def p7(im, d, t, D):
    tb = p7_tiempos()
    sob = tramo(t, tb + 0.12, 0.12)
    resp = math.exp(-5 * (t - tb - 0.12)) * math.sin(16 * (t - tb - 0.12)) if t >= tb + 0.12 else 0.0
    manos = 1 - tramo(t, tb + 1.4, 0.4)
    k = sob * manos
    br = {"izq": {"mano": _mix(REPOSO["izq"], (165, 450), k), "ang": -2.2, "dedos": gesto(t, [(0, "relajada"), (tb + 0.1, "relajada"), (tb + 0.25, "abierta")])},
          "der": {"mano": _mix(REPOSO["der"], (435, 450), k), "ang": -0.9, "dedos": gesto(t, [(0, "relajada"), (tb + 0.1, "relajada"), (tb + 0.25, "abierta")])}}
    nieg = 3 * math.sin(t * 7) * (0.2 < t < tb - 0.2)
    rig = dict(cabeza=nieg - 3 * sob, lean=-4 * sob, bob=-8 * resp, squash=0.07 * resp, brazos=br, en_cabeza=flor_cabeza(),
               mirar=claves(t, [(0, (0.0, 0.0)), (tb, (0.0, 0.0)), (tb + 0.12, (0.95, -0.1))]),
               asomar=claves(t, [(0, 0.6), (0.5, 0.0), (tb, 0.0), (tb + 0.1, 1.0)]),
               copete_esc=1.0 + 0.3 * sob * (1 - 0.4 * tramo(t, tb + 0.6, 0.6)) + 0.08 * resp)
    _post(im, t, rig, brow=claves(t, [(0, 0.5), (tb, 0.5), (tb + 0.1, 1.4)]), burbuja=tramo(t, tb, 0.15) * 1.0 if t >= tb else 0)
    z = claves(t, [(0, 1.42), (tb, 1.45), (tb + 0.1, 1.08)])
    foco = claves(t, [(0, (380, 775)), (tb, (380, 790)), (tb + 0.1, (580, 760))])
    return encuadre(z, foco) + (6 * math.exp(-6 * (t - tb)) if t >= tb else 0,)
def p7_ev(pal, D):
    ESCENA["palabras"] = pal; tb = p7_tiempos(); return [("scratch", tb), ("pop", tb + 0.05)]
def p7_dur(pal):
    ESCENA["palabras"] = pal; return p7_tiempos() + 1.7

# 8. "El florero de la abuela? Ni idea.": la mano esconde un pedazo detras del cuerpo (pero asoma)
def p8(im, d, t, D):
    esc = (338, 560)
    hombro = 0.5 + 0.5 * math.sin(min(1, max(0, (t - _palabra(4, 1.4)) / 0.5)) * math.pi)
    enc = tramo(t, _palabra(4, 1.4) - 0.05, 0.25) * (1 - tramo(t, _palabra(4, 1.4) + 0.7, 0.3))
    br = {"der": {"mano": esc, "ang": 0.6, "dedos": GESTOS["puno"], "detras": True,
                  "objetos": [pedazo_mano(esc)]},
          "izq": {"mano": _mix((205, 560), (150, 470), enc), "ang": lerp(2.2, 3.4, enc), "dedos": gesto(t, [(0, "relajada"), (_palabra(4, 1.4), "abierta")])}}
    mir = claves(t, [(0, (0.9, -0.1)), (_palabra(4, 1.4) - 0.1, (0.9, -0.1)), (_palabra(4, 1.4) + 0.2, (0.0, 0.0))])
    rig = dict(cabeza=claves(t, [(0, 4), (_palabra(4, 1.4), 4), (_palabra(4, 1.4) + 0.2, -8)]), lean=-2 * enc, brazos=br,
               en_cabeza=flor_cabeza(), mirar=mir, asomar=0.0, bob=-6 * enc)
    _post(im, t, rig, brow=claves(t, [(0, 0.9), (_palabra(4, 1.4), 1.3)]))
    z = claves(t, [(0, 1.22), (D, 1.28)])
    return encuadre(z, (420, 760)) + (0,)

# 9. "Yo estaba aca, estudiando. Tranquilo.": libro al reves en una mano, el pedazo asoma atras
def libro(h):
    def f(d):
        x, y = h[0] - 6, h[1] - 10
        d.rectangle([x - 70, y - 95, x + 70, y + 60], fill=(200, 60, 60), outline=BLACK, width=7)
        d.line([(x, y - 95), (x, y + 60)], fill=BLACK, width=5)
    return f
def p9(im, d, t, D):
    esc = (338, 560)
    pt = _palabra(4, 1.6)
    k = tramo(t, 0.0, 0.25)
    calma = tramo(t, pt - 0.1, 0.2)
    hl = _mix((205, 560), (232, 545), k)
    hl = _mix(hl, (180, 430 + 18 * math.sin(max(0, t - pt) * 14)), calma)
    br = {"der": {"mano": (esc[0], esc[1] + 4 * math.sin(t * 3)), "ang": 0.6, "dedos": GESTOS["puno"], "detras": True,
                  "objetos": [pedazo_mano((esc[0], esc[1] + 4 * math.sin(t * 3)))]},
          "izq": {"mano": hl, "ang": lerp(-1.2, -2.0, calma), "dedos": GESTOS["puno"] if calma < 0.5 else GESTOS["abierta"]}}
    objs = [] if calma > 0.5 else [libro(hl)]
    rig = dict(brazos=br, objetos=objs, en_cabeza=flor_cabeza(), mirar=claves(t, [(0, (-0.3, -0.5)), (pt, (-0.3, -0.5)), (pt + 0.2, (0.0, 0.0))]),
               cabeza=claves(t, [(0, -6), (pt, -6), (pt + 0.2, 2)]) + 2 * math.sin(t * 2.2), lean=-1)
    _post(im, t, rig, brow=1.2)
    if calma <= 0.5:                            # titulo del libro al reves
        dd = ImageDraw.Draw(im); c = fap((hl[0] - 6, hl[1] - 30), 240)
        tl = Image.new("RGBA", (160, 60), (0, 0, 0, 0)); ImageDraw.Draw(tl).text((10, 4), "MATE", font=F(46), fill=WHITE, stroke_width=3, stroke_fill=BLACK)
        tl = tl.rotate(180); im.alpha_composite(tl, (int(c[0] - 80), int(c[1] - 30)))
    z = claves(t, [(0, 1.25), (D, 1.3)])
    return encuadre(z, (420, 760)) + (0,)

# 10. "Que flor? No veo ninguna flor.": la camara va al copete; cae un petalo; mira para arriba
def p10_t(): return _fin_frase(0.35)
def p10(im, d, t, D):
    tp = p10_t()
    caida = 0.0; falta = 0
    if t >= tp + 0.9: falta = 1
    caida = 38 * tramo(t, tp + 1.15, 0.5)
    arriba = tramo(t, tp + 1.25, 0.3)
    mir = claves(t, [(0, (0.0, 0.0)), (tp, (0.0, 0.0)), (tp + 0.35, (0.2, -0.9)), (tp + 0.9, (0.15, 0.6)), (tp + 1.25, (0.15, 0.6)), (tp + 1.5, (0.2, -1.0))])
    rig = dict(en_cabeza=flor_cabeza(caida, falta), mirar=mir, asomar=claves(t, [(0, 0.0), (tp, 0.0), (tp + 0.15, 1.0)]),
               cabeza=claves(t, [(0, 3), (tp, 3), (tp + 1.5, -4)]),
               brazos={"izq": {"mano": (230, 600), "ang": 2.0, "dedos": GESTOS["relajada"]},
                       "der": {"mano": (338, 560), "ang": 0.6, "dedos": GESTOS["puno"], "detras": True, "objetos": [pedazo_mano((338, 560))]}})
    _post(im, t, rig, brow=claves(t, [(0, 0.9), (tp, 0.9), (tp + 1.3, -0.4)]))
    dd = ImageDraw.Draw(im)
    if tp + 0.35 <= t < tp + 1.6:               # el petalo cae haciendo zigzag delante de las gafas
        u = t - tp - 0.35; cr = fap((370, 110), 240)
        x = cr[0] + 40 * math.sin(u * 7); y = cr[1] + 330 * u
        dd.ellipse([x - 14, y - 10, x + 14, y + 10], fill=(250, 140, 40), outline=BLACK, width=4)
    z = claves(t, [(0, 1.25), (tp - 0.2, 1.85), (D, 1.92)])
    foco = claves(t, [(0, (420, 760)), (tp - 0.2, (310, 640)), (D, (305, 630))])
    return encuadre(z, foco) + (0,)
def p10_ev(pal, D):
    ESCENA["palabras"] = pal; tp = p10_t(); return [("cricket", tp), ("rimshot", tp + 1.5)]
def p10_dur(pal):
    ESCENA["palabras"] = pal; return p10_t() + 1.9 + 1.4

def florero_hud(im, t, i, tl, D):
    if i == len(FLORERO_ESC) - 1 and tl > D - 1.6:
        k = tramo(tl, D - 1.6, 0.25)
        d = ImageDraw.Draw(im)
        y0 = 1420 + 40 * (1 - k)
        d.rounded_rectangle([50, y0, 1030, y0 + 150], radius=40, fill=(220, 40, 60), outline=BLACK, width=8)
        f = F(64); tw = d.textlength("SUSCRIBITE PARA MÁS", font=f)
        d.text(((W - tw) / 2, y0 + 30), "SUSCRIBITE PARA MÁS", font=f, fill=WHITE, stroke_width=5, stroke_fill=BLACK)

FLORERO_ESC = [
    S("Ahí va... *¡adentro!* Obvio.", p1, _ev_tiro(p1_t)),
    S("Tres metros. *Facilísimo.*", p2, _ev_tiro(p2_t), dur=lambda pal: (ESCENA.update(palabras=pal), p2_t() + 0.44 + 0.55 + 0.45)[1]),
    S("Mirá, mirá. Ahora *sin mirar.*", p3, _ev_tiro(p3_t), dur=lambda pal: (ESCENA.update(palabras=pal), p3_t() + 0.44 + 0.55 + 0.75)[1]),
    S("Soy una *leyenda* del bollo de papel.", p4, [("cash", 0.25)]),
    S("Y ahora... el tiro *imposible.*", p5, [("riser", 0.0)], quiet=True),
    S("Ahí va...", p6, p6_ev, quiet=True, dur=p6_dur),
    S("Eso... *no pasó.*", p7, p7_ev, quiet=True, dur=p7_dur),
    S("¿El florero de la abuela? *Ni idea.*", p8, [("tick", 0.6)], quiet=True),
    S("Yo estaba acá, estudiando. *Tranquilo.*", p9, [("tick", 0.3)], quiet=True),
    S("¿Qué flor? No veo *ninguna flor.*", p10, p10_ev, quiet=True, dur=p10_dur),
]


STORIES = {"saltar": ("Pato Clip - Todos saltamos", SALTO), "uruguay": ("Pato Clip - Todos a Uruguay", URUGUAYS),
           "dormir": ("Pato Clip - Nunca dormir", DORMIR),
           "herencia": ("Pato Clip - 100 millones en 24 horas", HERENCIA, herencia_hud),
           "pulso": ("Pato Clip - Pulso impecable (prueba)", PULSO),
           "florero": ("Pato Clip - El tiro imposible", FLORERO_ESC, florero_hud)}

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
    def cuadro(t):
        a, b, sc = next(((a, b, s) for a, b, s in timeline if a <= t < b), timeline[-1])
        n = timeline.index((a, b, sc)); ESCENA.update(i=n, palabras=WORDT[n] if WORDT else None)
        tl = min(t - a, b - a)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
        z, cx, cy, shake = sc["fn"](im, d, tl, b - a)
        im = camera(im, z, cx, cy, shake=shake, t=t)
        if 0 <= tl < 0.08 and a > 0:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
        if hud: hud(im, t, n, tl, b - a)
        draw_sub(im, t)
        ImageDraw.Draw(im).text((40, 60), "MODO CLIP", font=F(52), fill=CYAN, stroke_width=5, stroke_fill=BLACK)
        return im.convert("RGB")
    if fotos:
        for t in fotos:
            cuadro(t).save(f"{out_dir}/{key}_{t:05.2f}.png"); print("foto", f"{out_dir}/{key}_{t:05.2f}.png")
        return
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
