"""Pato Clip stickman - animacion por codigo (gratis). Historia: la gravedad."""
import math, random, subprocess, sys
import os as _os
ANTON = next((p for p in ["/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf",
                          "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                          "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"] if _os.path.exists(p)), None)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 25.0
NF = int(DUR * FPS)
OUT_SUBS = sys.argv[1] if len(sys.argv) > 1 else "subs"   # "subs" o "nosubs"
FONT = ImageFont.truetype(ANTON, 118)
FONT_SIGN = ImageFont.truetype(ANTON, 70)
FONT_BIG = ImageFont.truetype(ANTON, 260)

BLACK = (20, 20, 24)
WHITE = (250, 250, 248)
ORANGE = (255, 150, 30)
ORANGE_D = (220, 110, 10)
CYAN = (25, 227, 240)
random.seed(7)

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def lerp(a, b, t):
    return a + (b - a) * t

# ------------------------------------------------------------------ duck
CUERPO = _os.environ.get("PATO_CUERPO", "palo")   # "palo" (original) o "panza" (torso ovalado, en prueba)

def torso_pts(cx=300, top=432, bot=636, rx=64, n=48):
    """Silueta del torso: ovalo con forma de huevo (mas ancho abajo = panza suave)."""
    cy, ry = (top + bot) / 2, (bot - top) / 2
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        v = (1 + math.sin(a)) / 2                    # 0 arriba, 1 abajo
        w = rx * (0.80 + 0.30 * v ** 1.4)            # hombros suaves, panza redondeada
        pts.append((cx + w * math.cos(a), cy + ry * math.sin(a)))
    return pts

def torso_half(y, top=432, bot=636, rx=64):
    """Medio ancho del torso a la altura y (para enganchar brazos y piernas al borde)."""
    cy, ry = (top + bot) / 2, (bot - top) / 2
    s_ = max(-1.0, min(1.0, (y - cy) / ry)); v = (1 + s_) / 2
    return rx * (0.80 + 0.30 * v ** 1.4) * math.sqrt(max(0.0, 1 - s_ * s_))

def duck_layer(pose="stand", mouth=0.0, brow=0.0, glasses=True, t=0.0, bandage=False, arm=None, body=None):
    """Devuelve una capa RGBA 600x900 con el pato. Cadera en (300,620).
    body: "palo" (cuerpo original de linea) o "panza" (torso ovalado); por defecto CUERPO."""
    body = body or CUERPO
    im = Image.new("RGBA", (600, 900), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hip = (300, 620)
    neck = (300, 440)
    sh = (300, 478)
    lw = 16
    # piernas
    if pose == "sit":
        legs = [((300, 620), (210, 640), (200, 760)), ((300, 620), (390, 640), (400, 760))]
    elif pose == "flat":
        legs = [((300, 620), (260, 700), (250, 790)), ((300, 620), (340, 700), (350, 790))]
    elif pose == "run":
        sw = math.sin(t * 14) * 45
        legs = [((300, 620), (300 - sw, 700), (300 - sw * 1.6, 785)), ((300, 620), (300 + sw, 700), (300 + sw * 1.6, 785))]
    else:
        sw = math.sin(t * 6) * 8 if pose == "float" else 0
        legs = [((300, 620), (265 - sw, 700), (245 - sw, 785)), ((300, 620), (335 + sw, 700), (355 + sw, 785))]
    if body == "panza":
        legs = [((278, 600), legs[0][1], legs[0][2]), ((322, 600), legs[1][1], legs[1][2])]
    for a, b, c in legs:
        d.line([a, b, c], fill=BLACK, width=lw, joint="curve")
        fx, fy = c
        d.polygon([(fx - 40, fy + 22), (fx + 40, fy + 22), (fx + 4, fy - 6)], fill=ORANGE, outline=BLACK, width=6)
    # torso
    if body == "panza":
        d.polygon(torso_pts(), fill=(222, 224, 228))                         # sombra suave = volumen
        d.polygon(torso_pts(cx=294, top=436, bot=626, rx=58), fill=WHITE)    # luz arriba-izquierda
        d.polygon(torso_pts(), outline=BLACK, width=10)
    else:
        d.line([hip, neck], fill=BLACK, width=lw + 2)
    # brazos
    arms = arm or {
        "stand": [((235, 540), (215, 610)), ((365, 540), (385, 610))],
        "press": [((240, 520), (190, 470)), ((380, 500), (470, 430))],
        "thumbs": [((235, 540), (215, 610)), ((380, 470), (420, 380))],
        "float": [((220, 460 + math.sin(t * 5) * 20), (150, 400 + math.sin(t * 5) * 30)),
                  ((380, 460 - math.sin(t * 5) * 20), (450, 400 - math.sin(t * 5) * 30))],
        "cling": [((380, 470), (470, 460)), ((380, 500), (470, 490))],
        "sit": [((250, 520), (330, 560)), ((350, 520), (270, 570))],  # brazos cruzados
        "flat": [((220, 520), (160, 560)), ((380, 520), (440, 560))],
        "run": [((240 + math.sin(t * 14) * 30, 540), (220 + math.sin(t * 14) * 60, 600)),
                ((360 - math.sin(t * 14) * 30, 540), (380 - math.sin(t * 14) * 60, 600))],
        "point": [((235, 540), (215, 610)), ((400, 470), (500, 440))],
        "jump": [((220, 450), (170, 360)), ((380, 450), (430, 360))],
    }.get(pose, [((235, 540), (215, 610)), ((365, 540), (385, 610))])
    for elbow, hand in arms:
        s0 = sh
        if body == "panza":   # hombro en el borde del torso, del lado hacia donde va el codo
            s0 = (300 + (1 if elbow[0] >= 300 else -1) * (torso_half(484) - 4), 484)
        d.line([s0, elbow, hand], fill=BLACK, width=lw - 2, joint="curve")
        d.ellipse([hand[0] - 17, hand[1] - 17, hand[0] + 17, hand[1] + 17], fill=WHITE, outline=BLACK, width=6)
    # cabeza
    cx, cy, r = 300, 300, 128
    # copete
    for (x0, x1, tipx, tipy) in [(250, 290, 245, 140), (280, 320, 300, 118), (310, 350, 355, 145)]:
        d.polygon([(x0, 200), (x1, 200), (tipx, tipy)], fill=WHITE, outline=BLACK, width=7)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=BLACK, width=10)
    # tapa base del copete dentro de la cabeza
    d.rectangle([255, 185, 345, 205], fill=WHITE)
    # cejas
    by = 222 - brow * 22
    d.line([(205, by + 10), (240, by - 4), (280, by + 4)], fill=BLACK, width=16, joint="curve")
    d.line([(320, by + 4), (360, by - 4), (395, by + 10)], fill=BLACK, width=16, joint="curve")
    # ojos / gafas
    if glasses:
        d.rounded_rectangle([198, 246, 292, 306], radius=18, fill=BLACK)
        d.rounded_rectangle([308, 246, 402, 306], radius=18, fill=BLACK)
        d.rectangle([288, 254, 312, 266], fill=BLACK)
        d.line([(212, 258), (240, 258)], fill=(90, 90, 100), width=6)   # brillo
        d.line([(322, 258), (350, 258)], fill=(90, 90, 100), width=6)
        d.ellipse([200, 248, 210, 258], fill=(214, 175, 80))
        d.ellipse([390, 248, 400, 258], fill=(214, 175, 80))
    else:
        for ex in (245, 355):
            d.ellipse([ex - 40, 236, ex + 40, 316], fill=WHITE, outline=BLACK, width=6)
            d.ellipse([ex - 20, 256, ex + 20, 300], fill=(90, 55, 30))
            d.ellipse([ex - 10, 268, ex + 8, 290], fill=BLACK)
            d.ellipse([ex - 4, 262, ex + 6, 272], fill=WHITE)
    # pico
    if mouth > 0.05:
        o = int(mouth * 55)
        d.ellipse([228, 300, 372, 352], fill=ORANGE, outline=BLACK, width=7)
        d.ellipse([250, 330, 350, 350 + o + 20], fill=(150, 30, 40), outline=BLACK, width=6)
        d.ellipse([272, 345 + o, 328, 358 + o + 8], fill=(240, 110, 120))
        d.ellipse([240, 340 + o, 360, 385 + o], fill=ORANGE, outline=BLACK, width=7)
    else:
        d.ellipse([226, 304, 374, 378], fill=ORANGE, outline=BLACK, width=7)
        d.arc([246, 318, 354, 352], start=20, end=160, fill=BLACK, width=6)
    if bandage:
        d.line([(340, 190), (410, 240)], fill=(235, 215, 180), width=26)
        d.line([(362, 200), (388, 232)], fill=(200, 60, 60), width=6)
        d.line([(355, 222), (395, 210)], fill=(200, 60, 60), width=6)
    return im

def paste(canvas, layer, x, y, scale=1.0, rot=0.0):
    """Pega la capa del pato con la cadera en (x,y)."""
    lay = layer
    if rot:
        big = Image.new("RGBA", (1000, 1000), (0, 0, 0, 0))
        big.alpha_composite(lay, (200, 50))          # centro de la capa (300,450) -> (500,500)
        lay = big.rotate(rot, resample=Image.BICUBIC, center=(500, 500))
        lw, lh = 1000, 1000; ax, ay = 500, 500 + 170  # ancla equivalente a la cadera sin rotar
    else:
        lw, lh = 600, 900; ax, ay = 300, 620
    if scale != 1.0:
        lay = lay.resize((int(lw * scale), int(lh * scale)), Image.BICUBIC)
    px, py = int(x - ax * scale), int(y - ay * scale)
    # recorte si se sale del lienzo
    sx0, sy0 = max(0, -px), max(0, -py)
    lay = lay.crop((sx0, sy0, lay.width, lay.height))
    px, py = max(0, px), max(0, py)
    if px >= W or py >= H:
        return
    lay = lay.crop((0, 0, min(lay.width, W - px), min(lay.height, H - py)))
    canvas.alpha_composite(lay, (px, py))

# --------------------------------------------------------- stick people
def stick(d, x, y, s=1.0, color=BLACK, tie=False, t=0, arms_up=False, phase=0.0, rot=0.0):
    def R(px, py):
        if not rot:
            return (x + px * s, y + py * s)
        a = math.radians(rot)
        return (x + (px * math.cos(a) - py * math.sin(a)) * s, y + (px * math.sin(a) + py * math.cos(a)) * s)
    lw = max(4, int(11 * s))
    d.ellipse([R(0, -230)[0] - 45 * s, R(0, -230)[1] - 45 * s, R(0, -230)[0] + 45 * s, R(0, -230)[1] + 45 * s],
              fill=WHITE, outline=color, width=lw)
    d.line([R(0, -185), R(0, -60)], fill=color, width=lw)
    sw = math.sin(t * 5 + phase) * 25
    if arms_up:
        d.line([R(0, -160), R(-60, -230 + sw)], fill=color, width=lw)
        d.line([R(0, -160), R(60, -230 - sw)], fill=color, width=lw)
    else:
        d.line([R(0, -160), R(-50, -100)], fill=color, width=lw)
        d.line([R(0, -160), R(50, -100)], fill=color, width=lw)
    d.line([R(0, -60), R(-35 - sw * .4, 30)], fill=color, width=lw)
    d.line([R(0, -60), R(35 + sw * .4, 30)], fill=color, width=lw)
    if tie:
        d.polygon([R(-10, -180), R(10, -180), R(0, -120)], fill=(200, 40, 40))

def car(d, x, y, s=1.0, color=(220, 60, 60)):
    d.rounded_rectangle([x - 150 * s, y - 60 * s, x + 150 * s, y + 20 * s], radius=int(25 * s), fill=color, outline=BLACK, width=7)
    d.rounded_rectangle([x - 90 * s, y - 115 * s, x + 80 * s, y - 55 * s], radius=int(20 * s), fill=(170, 220, 240), outline=BLACK, width=7)
    for wx in (-90, 90):
        d.ellipse([x + (wx - 35) * s, y - 15 * s, x + (wx + 35) * s, y + 55 * s], fill=BLACK)
        d.ellipse([x + (wx - 14) * s, y + 6 * s, x + (wx + 14) * s, y + 34 * s], fill=(160, 160, 160))

def dog(d, x, y, s=1.0):
    d.ellipse([x - 70 * s, y - 40 * s, x + 70 * s, y + 30 * s], fill=(200, 140, 80), outline=BLACK, width=6)
    d.ellipse([x + 45 * s, y - 85 * s, x + 115 * s, y - 20 * s], fill=(200, 140, 80), outline=BLACK, width=6)
    d.ellipse([x + 90 * s, y - 62 * s, x + 102 * s, y - 50 * s], fill=BLACK)
    for lx in (-45, -15, 20, 45):
        d.line([(x + lx * s, y + 20 * s), (x + lx * s, y + 60 * s)], fill=BLACK, width=8)
    d.line([(x - 70 * s, y - 10 * s), (x - 110 * s, y - 50 * s)], fill=BLACK, width=8)

# ------------------------------------------------------------ backgrounds
def grad(top, bot):
    a = np.linspace(0, 1, H)[:, None]
    arr = (np.array(top)[None, None, :] * (1 - a[..., None]) + np.array(bot)[None, None, :] * a[..., None])
    arr = np.broadcast_to(arr, (H, W, 3)).astype(np.uint8)
    return Image.fromarray(arr).convert("RGBA")

def bg_control():
    im = grad((10, 16, 40), (30, 40, 80)); d = ImageDraw.Draw(im)
    for i in range(4):
        x = 60 + i * 250
        d.rounded_rectangle([x, 250, x + 210, 420], radius=14, fill=(15, 60, 90), outline=BLACK, width=8)
        for k in range(5):
            d.line([(x + 20, 280 + k * 26), (x + 190 - random.randint(0, 90), 280 + k * 26)], fill=CYAN, width=6)
    d.polygon([(0, 1250), (W, 1250), (W, H), (0, H)], fill=(60, 66, 80))
    d.rectangle([0, 1170, W, 1260], fill=(90, 96, 112), outline=BLACK, width=8)
    return im

def bg_city(dark=False):
    im = grad((120, 190, 245), (210, 235, 255)) if not dark else grad((20, 25, 50), (60, 60, 100))
    d = ImageDraw.Draw(im)
    rng = random.Random(3)
    x = -40
    while x < W:
        bw = rng.randint(160, 260); bh = rng.randint(500, 1000)
        col = rng.choice([(150, 160, 180), (180, 170, 160), (120, 135, 160), (200, 190, 175)])
        d.rectangle([x, 1450 - bh, x + bw, 1450], fill=col, outline=BLACK, width=8)
        for wy in range(1450 - bh + 40, 1420, 90):
            for wx in range(x + 25, x + bw - 40, 60):
                d.rectangle([wx, wy, wx + 32, wy + 46], fill=(255, 230, 140) if dark else (200, 230, 250), outline=BLACK, width=4)
        x += bw + rng.randint(-10, 20)
    d.rectangle([0, 1450, W, 1560], fill=(170, 170, 170), outline=BLACK, width=8)
    d.rectangle([0, 1560, W, H], fill=(70, 72, 80))
    for lx in range(40, W, 260):
        d.rectangle([lx, 1720, lx + 130, 1740], fill=WHITE)
    return im

def bg_office():
    im = Image.new("RGBA", (W, H), (235, 220, 190, 255)); d = ImageDraw.Draw(im)
    d.rectangle([140, 300, 940, 900], fill=(150, 205, 245), outline=BLACK, width=12)
    d.line([(540, 300), (540, 900)], fill=BLACK, width=10)
    d.line([(140, 600), (940, 600)], fill=BLACK, width=10)
    d.rectangle([0, 1400, W, H], fill=(140, 100, 70))
    d.rectangle([80, 1250, 1000, 1330], fill=(120, 80, 50), outline=BLACK, width=10)
    d.rectangle([120, 1330, 160, 1650], fill=(120, 80, 50), outline=BLACK, width=8)
    d.rectangle([920, 1330, 960, 1650], fill=(120, 80, 50), outline=BLACK, width=8)
    return im

def bg_living():
    im = Image.new("RGBA", (W, H), (250, 205, 160, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 1350, W, H], fill=(150, 110, 80))
    d.rounded_rectangle([120, 980, 960, 1420], radius=40, fill=(170, 60, 60), outline=BLACK, width=12)
    d.rounded_rectangle([150, 880, 930, 1100], radius=40, fill=(190, 75, 75), outline=BLACK, width=12)
    d.rectangle([700, 380, 1000, 600], fill=(30, 30, 35), outline=BLACK, width=10)   # TV
    d.rectangle([720, 400, 980, 580], fill=(60, 80, 110))
    d.ellipse([60, 200, 260, 400], fill=WHITE, outline=BLACK, width=10)           # reloj
    d.line([(160, 300), (160, 230)], fill=BLACK, width=8)
    d.line([(160, 300), (210, 300)], fill=BLACK, width=8)
    return im

BG = {"control": bg_control(), "city": bg_city(), "office": bg_office(), "living": bg_living()}

# ------------------------------------------------------------- subtitles
LINES = [
    (0.00, 3.79, "Un pato apretó un botón... y apagó la gravedad del planeta."),
    (3.79, 6.30, "En un segundo, todo empezó a flotar."),
    (6.30, 10.42, "Autos, perros, gente... y el café de tu jefe."),
    (10.42, 13.01, "Hasta el aire empezó a escaparse al espacio."),
    (13.01, 15.70, "A los cinco segundos, la gravedad volvió."),
    (15.70, 19.57, "Y todo lo que subió... bajó. De golpe."),
    (19.57, 24.63, "Desde ese día, al pato no le dejan tocar ni el control remoto."),
]
CHUNKS = []
for a, b, txt in LINES:
    words = txt.split()
    groups, g = [], []
    for w_ in words:
        g.append(w_)
        if len(g) == 2 or w_.endswith((",", ".", "...")):
            groups.append(g); g = []
    if g: groups.append(g)
    total = sum(len(" ".join(x)) + 3 for x in groups)
    tcur = a
    for gr in groups:
        dur = (b - a) * (len(" ".join(gr)) + 3) / total
        CHUNKS.append((tcur, tcur + dur, " ".join(gr).upper()))
        tcur += dur

def draw_sub(im, t):
    for a, b, txt in CHUNKS:
        if a <= t < b:
            d = ImageDraw.Draw(im)
            pop = 1.0 + 0.12 * max(0, 1 - (t - a) / 0.12)
            f = FONT if pop < 1.01 else ImageFont.truetype(FONT.path, int(118 * pop))
            bb = d.textbbox((0, 0), txt, font=f, stroke_width=10)
            tw = bb[2] - bb[0]
            if tw > W - 80:
                f = ImageFont.truetype(FONT.path, int(118 * pop * (W - 80) / tw))
                bb = d.textbbox((0, 0), txt, font=f, stroke_width=10); tw = bb[2] - bb[0]
            x = (W - tw) / 2; y = 1180
            color = (255, 230, 40) if any(k in txt for k in ("GRAVEDAD", "GOLPE", "CONTROL", "FLOTAR", "ESPACIO")) else WHITE
            d.text((x, y), txt, font=f, fill=color, stroke_width=10, stroke_fill=BLACK)
            return

# ---------------------------------------------------------------- scenes
def camera(im, zoom, cx=0.5, cy=0.5, shake=0.0, t=0):
    if zoom == 1.0 and not shake:
        return im
    zw, zh = W / zoom, H / zoom
    ox = (W - zw) * cx + (math.sin(t * 90) * shake)
    oy = (H - zh) * cy + (math.cos(t * 77) * shake)
    ox = max(0, min(W - zw, ox)); oy = max(0, min(H - zh, oy))
    return im.crop((int(ox), int(oy), int(ox + zw), int(oy + zh))).resize((W, H), Image.BILINEAR)

FLOATERS = [  # (kind, x, y0, speed, phase)
    ("car", 250, 1560, 1.0, 0.0), ("person", 620, 1560, 1.3, 1.0), ("person", 880, 1560, 1.1, 2.0),
    ("dog", 820, 1600, 1.5, 0.5), ("car", 760, 1620, 0.8, 1.5), ("person", 120, 1560, 1.4, 2.5),
]

def floater_pos(k, t_rel, fall=None):
    kind, x, y0, sp, ph = FLOATERS[k]
    rise = min(1, t_rel / 9.0)
    y = y0 - (y0 - (350 + k * 120)) * ease(rise) * sp
    y += math.sin(t_rel * 2 + ph) * 25
    x2 = x + math.sin(t_rel * 0.8 + ph) * 40
    rot = math.sin(t_rel * 1.3 + ph) * 25 + t_rel * 8 * (1 if k % 2 else -1)
    if fall is not None:
        g = fall ** 2 * 6000
        y = min(y0, y + g)
        if y >= y0: rot = 0 if kind != "person" else 90
    return x2, y, rot

def draw_floater(d, k, x, y, rot, t):
    kind = FLOATERS[k][0]
    if kind == "car":
        car(d, x, y, 0.8, (220, 60, 60) if k == 0 else (60, 120, 220))
    elif kind == "dog":
        dog(d, x, y, 0.9)
    else:
        stick(d, x, y, 0.75, t=t, arms_up=True, phase=k, rot=rot)

def frame(i):
    t = i / FPS
    if t < 3.79:  # S1 boton
        im = BG["control"].copy(); d = ImageDraw.Draw(im)
        press = t > 2.6
        # consola + boton
        d.rounded_rectangle([560, 1010, 1000, 1190], radius=20, fill=(110, 115, 130), outline=BLACK, width=10)
        bh = 50 if not press else 20
        d.ellipse([680, 1000 - bh, 880, 1060 - bh + 30], fill=(230, 40, 40), outline=BLACK, width=10)
        d.rounded_rectangle([610, 1080, 950, 1160], radius=10, fill=(30, 30, 30))
        tb = d.textbbox((0, 0), "GRAVEDAD", font=FONT_SIGN)
        d.text((780 - (tb[2] - tb[0]) / 2, 1082), "GRAVEDAD", font=FONT_SIGN, fill=(255, 210, 60))
        walk = ease(t / 1.6)
        x = lerp(-150, 430, walk)
        pose = "press" if t > 2.0 else "stand"
        duck = duck_layer(pose, mouth=0.6 if 1.7 < t < 2.5 else 0, brow=1.0 if t > 1.7 else 0.2, t=t)
        paste(im, duck, x, 1500 + (abs(math.sin(t * 9)) * -20 if walk < 1 else 0), 1.25)
        if press and t < 3.0:
            ov = Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - 2.6) / 0.4))))
            im.alpha_composite(ov)
        im = camera(im, 1.0 + 0.12 * ease(t / 3.79), 0.55, 0.6, shake=14 if 2.6 < t < 3.1 else 0, t=t)
    elif t < 10.42 and not (8.55 < t < 10.42):  # S2/S3 ciudad flotando
        tr = t - 3.79
        im = BG["city"].copy(); d = ImageDraw.Draw(im)
        for k in range(len(FLOATERS)):
            x, y, rot = floater_pos(k, tr)
            draw_floater(d, k, x, y, rot, t)
        duck = duck_layer("float", mouth=0.5 + 0.5 * math.sin(t * 12), brow=1.0, t=t)
        dy = lerp(1600, 820, ease(tr / 3.0))
        paste(im, duck, 520 + math.sin(t * 1.5) * 60, dy, 1.05, rot=180 * ease((tr - 0.5) / 2.0))
        im = camera(im, 1.08 + 0.05 * math.sin(t), 0.5, 0.45, t=t)
    elif t < 10.42:  # S3b oficina cafe
        tr = t - 8.55
        im = BG["office"].copy(); d = ImageDraw.Draw(im)
        stick(d, 330, 1250, 1.5, tie=True, t=t)
        # cara de susto
        d.ellipse([310, 865, 330, 885], fill=BLACK); d.ellipse([350, 865, 370, 885], fill=BLACK)
        d.ellipse([325, 900, 355, 935], fill=BLACK)
        my = lerp(1230, 700, ease(tr / 1.6))
        d.rounded_rectangle([620, my - 70, 720, my + 30], radius=14, fill=WHITE, outline=BLACK, width=8)
        d.arc([700, my - 50, 760, my + 10], start=-90, end=90, fill=BLACK, width=8)
        for k in range(5):
            bx = 670 + math.sin(t * 3 + k) * 70; byy = my - 160 - k * 55 + math.cos(t * 4 + k) * 15
            rr = 30 - k * 3
            d.ellipse([bx - rr, byy - rr, bx + rr, byy + rr], fill=(110, 65, 30), outline=BLACK, width=5)
        duck = duck_layer("float", mouth=0.8, brow=1, t=t)
        paste(im, duck, lerp(1250, -200, tr / 1.87), 560, 0.55, rot=20)
        im = camera(im, 1.0 + 0.1 * ease(tr / 1.87), 0.4, 0.5, t=t)
    elif t < 13.01:  # S4 viento hacia el espacio
        tr = t - 10.42
        im = BG["city"].copy(); d = ImageDraw.Draw(im)
        for k in range(26):
            x0 = (k * 97 + 40) % W
            yy = (1500 - ((t * 900 + k * 173) % 1700))
            d.arc([x0 - 60, yy, x0 + 60, yy + 220], start=200, end=340, fill=(255, 255, 255), width=10)
        # farol
        d.rectangle([360, 900, 385, 1560], fill=(60, 60, 70), outline=BLACK, width=6)
        d.ellipse([330, 860, 415, 930], fill=(255, 230, 120), outline=BLACK, width=8)
        duck = duck_layer("cling", mouth=0.7, brow=1, t=t)
        paste(im, duck, 380 - 40, 1050, 1.0, rot=-80 + math.sin(t * 20) * 8)
        for k in range(3):  # sombreros volando
            hx = 650 + k * 120; hy = 1300 - ((tr * 700 + k * 200) % 1300)
            d.rectangle([hx - 40, hy, hx + 40, hy + 35], fill=BLACK); d.rectangle([hx - 60, hy + 30, hx + 60, hy + 42], fill=BLACK)
        im = camera(im, 1.12, 0.35, 0.5, shake=6, t=t)
    elif t < 15.70:  # S5 congelado + boing
        tr = t - 13.01
        im = BG["city"].copy(); d = ImageDraw.Draw(im)
        for k in range(len(FLOATERS)):
            x, y, rot = floater_pos(k, 9.0)
            draw_floater(d, k, x, y, rot, 0)
        duck = duck_layer("thumbs", mouth=0.0, brow=0.4 + 0.6 * (tr > 1.4), t=t)
        paste(im, duck, 540, 1000, 1.25, rot=math.sin(t * 2) * 6)
        if tr < 1.4:
            n = "5"
            tb = d.textbbox((0, 0), n, font=FONT_BIG, stroke_width=14)
            d.text(((W - tb[2] + tb[0]) / 2, 120), n, font=FONT_BIG, fill=(255, 230, 40), stroke_width=14, stroke_fill=BLACK)
        else:
            s = 1 + 0.25 * math.sin((tr - 1.4) * 20) * math.exp(-(tr - 1.4) * 3)
            fb = ImageFont.truetype(FONT_BIG.path, int(200 * s))
            tb = d.textbbox((0, 0), "¡BOING!", font=fb, stroke_width=14)
            d.text(((W - tb[2] + tb[0]) / 2, 140), "¡BOING!", font=fb, fill=CYAN, stroke_width=14, stroke_fill=BLACK)
        im = camera(im, 1.05, 0.5, 0.45, t=t)
    elif t < 19.57:  # S6 todo cae
        tr = t - 15.70
        im = BG["city"].copy(); d = ImageDraw.Draw(im)
        for k in range(len(FLOATERS)):
            x, y, rot = floater_pos(k, 9.0, fall=max(0, tr - k * 0.12))
            draw_floater(d, k, x, y, rot, 0)
            if y >= FLOATERS[k][2] - 2 and tr - k * 0.12 < 0.9:
                d.ellipse([x - 120, y - 30, x + 120, y + 50], fill=(200, 190, 170, 255), outline=None)
        fall = max(0, tr - 1.2)
        dy = min(1600, 700 + fall ** 2 * 5000)
        landed = dy >= 1600
        duck = duck_layer("flat" if landed else "float", mouth=0.9 if not landed else 0, brow=1, t=t)
        paste(im, duck, 540, dy, 1.0, rot=0 if not landed else 90)
        if landed and fall < 1.6:
            d.ellipse([350, 1560, 730, 1680], fill=(210, 200, 180))
        shake = 22 if any(0 < tr - k * 0.12 - math.sqrt((FLOATERS[k][2] - 350 - k * 120) / 6000) < 0.25 for k in range(6)) else 0
        if landed and fall < math.sqrt(900 / 5000) + 0.3: shake = 30
        im = camera(im, 1.06, 0.5, 0.55, shake=shake, t=t)
    else:  # S7 living, enfurruñado
        tr = t - 19.57
        im = BG["living"].copy(); d = ImageDraw.Draw(im)
        duck = duck_layer("sit", mouth=0.0, brow=-0.5, glasses=True, t=t, bandage=True)
        paste(im, duck, 400, 1150, 1.05)
        for k, sx in enumerate((760, 900)):
            stick(d, sx, 1560, 1.05, t=0)
        # control remoto escondido detras de la espalda
        d.rounded_rectangle([948, 1380, 985, 1470], radius=8, fill=(40, 40, 40), outline=BLACK, width=5)
        for k in range(3):
            d.ellipse([958, 1395 + k * 22, 975, 1410 + k * 22], fill=(220, 60, 60) if k == 0 else (150, 150, 150))
        if tr > 2.5:  # nube de enojo
            d.text((520, 760), "#$%!", font=FONT_SIGN, fill=(220, 40, 40), stroke_width=6, stroke_fill=BLACK)
        im = camera(im, 1.18 - 0.16 * ease(tr / 5.4), 0.4, 0.55, t=t)
    # flashes de corte
    for c in (3.79, 6.30, 8.55, 10.42, 13.01, 15.70, 19.57):
        if 0 <= t - c < 0.08:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 150)))
    if OUT_SUBS == "subs":
        draw_sub(im, t)
    # marca de agua de canal
    d = ImageDraw.Draw(im)
    d.text((40, 60), "MODO CLIP", font=ImageFont.truetype(FONT.path, 52), fill=CYAN, stroke_width=5, stroke_fill=BLACK)
    return im.convert("RGB")

if __name__ == "__main__":
    out = f"./frames_{OUT_SUBS}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(NF):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
    print("ok", out)
