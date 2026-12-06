"""Rig articulado de Pato Clip (2D, misma identidad que duck_layer de anim.py).

- Torso ovalado con panza pequeña que se mueve (resorte).
- Brazos y piernas con IK de dos huesos (codo y rodilla doblan solos).
- Manos cartoon de tres dedos: cada dedo tiene una "extensión" 0..1, así que los dedos
  aparecen y desaparecen con transiciones suaves (0 = mano redonda original).
- Cabeza idéntica a la original (copete, cejas, gafas con remaches, pico), con inclinación,
  squash and stretch, ceja izquierda y derecha por separado, sonrisa/enojo, rubor y gota de sudor.
- Se dibuja a 2x y se reduce (antialias) en una capa RGBA 600x900 con la cadera en (300,620),
  la misma convención que duck_layer, así que paste() de anim.py sirve igual.
"""
import math
from PIL import Image, ImageDraw, ImageFilter

BLACK = (20, 20, 24)
WHITE = (250, 250, 248)
SHADE = (222, 224, 230)
ORANGE = (255, 150, 30)
ORANGE_D = (225, 115, 15)
GOLD = (214, 175, 80)
SS = 2                    # supermuestreo
LW, LH = 600, 900         # capa
HIP = (300.0, 620.0)

# --------------------------------------------------------------- pose base
REST = dict(
    # cuerpo
    lean=0.0, sq=1.0, body_dy=0.0, belly=0.0,
    # cabeza
    htilt=0.0, hdx=0.0, hdy=0.0, hsq=1.0,
    # cara
    brow_a=0.2, brow_b=0.2, mouth=0.0, smile=0.6, blush=0.0, sweat=0.0, glasses=1.0,
    # brazo a (izquierda de la pantalla) y b (derecha): objetivo de la mano, en coordenadas de la capa
    a_x=198.0, a_y=638.0, a_rot=0.0, a_f0=0.0, a_f1=0.0, a_f2=0.0, a_spread=1.0, a_bend=1.0,
    b_x=402.0, b_y=638.0, b_rot=0.0, b_f0=0.0, b_f1=0.0, b_f2=0.0, b_spread=1.0, b_bend=1.0,
    # pies (objetivo del pie)
    fa_x=250.0, fa_y=785.0, fb_x=350.0, fb_y=785.0,
)

# ------------------------------------------------------------ utilidades
def _rot(p, c, ang):
    a = math.radians(ang); s, co = math.sin(a), math.cos(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * co - y * s, c[1] + x * s + y * co)

def ik2(a, t, l1, l2, bend, stretch=0.0):
    """IK de dos huesos: hombro/cadera a, objetivo t. Devuelve (codo, punta). bend=+1/-1 elige el lado."""
    dx, dy = t[0] - a[0], t[1] - a[1]
    d = math.hypot(dx, dy)
    if stretch and d > (l1 + l2) * 0.97:     # brazos de goma (cartoon): se estiran para llegar
        k = min(stretch, d / ((l1 + l2) * 0.97)); l1 *= k; l2 *= k
    d = max(1e-3, min(d, l1 + l2 - 1e-3))
    ang = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    c = max(-1.0, min(1.0, c))
    k = math.acos(c) * (1 if bend >= 0 else -1)
    e = (a[0] + l1 * math.cos(ang + k), a[1] + l1 * math.sin(ang + k))
    tip = (a[0] + d * math.cos(ang), a[1] + d * math.sin(ang))
    return e, tip

def torso_poly(cx, top, bot, rx, belly=0.0, n=56):
    cy, ry = (top + bot) / 2, (bot - top) / 2
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        v = (1 + math.sin(a)) / 2                         # 0 arriba, 1 abajo
        w = rx * (0.80 + 0.30 * v ** 1.4) * (1 + belly * 0.14 * v ** 2.2)
        yy = cy + ry * math.sin(a) + belly * 5 * v ** 3
        pts.append((cx + w * math.cos(a), yy))
    return pts

def half_width(y, top=432, bot=636, rx=64):
    cy, ry = (top + bot) / 2, (bot - top) / 2
    s_ = max(-1.0, min(1.0, (y - cy) / ry)); v = (1 + s_) / 2
    return rx * (0.80 + 0.30 * v ** 1.4) * math.sqrt(max(0.0, 1 - s_ * s_))

class Pen:
    """ImageDraw con escala (supermuestreo) para dibujar en coordenadas de la capa."""
    def __init__(self, im, k):
        self.d = ImageDraw.Draw(im); self.k = k
    def P(self, pts): return [(x * self.k, y * self.k) for x, y in pts]
    def line(self, pts, fill, width):
        self.d.line(self.P(pts), fill=fill, width=int(width * self.k), joint="curve")
        r = width * self.k / 2
        for x, y in (self.P(pts)[0], self.P(pts)[-1]):        # puntas redondas
            self.d.ellipse([x - r + 1, y - r + 1, x + r - 1, y + r - 1], fill=fill)
    def poly(self, pts, fill=None, outline=None, width=0):
        self.d.polygon(self.P(pts), fill=fill, outline=outline, width=int(width * self.k))
    def circle(self, c, r, fill=None, outline=None, width=0):
        x, y = c[0] * self.k, c[1] * self.k; r *= self.k
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=outline, width=int(width * self.k))
    def ellipse(self, box, **kw):
        if "width" in kw: kw["width"] = int(kw["width"] * self.k)
        self.d.ellipse([v * self.k for v in box], **kw)
    def arc(self, box, start, end, fill, width):
        self.d.arc([v * self.k for v in box], start=start, end=end, fill=fill, width=int(width * self.k))
    def rrect(self, box, radius, fill):
        self.d.rounded_rectangle([v * self.k for v in box], radius=int(radius * self.k), fill=fill)
    def rect(self, box, fill):
        self.d.rectangle([v * self.k for v in box], fill=fill)

# --------------------------------------------------------------- mano
def finger(pen, base, ang, length, w=14):
    """Dedo tipo salchicha: contorno negro + relleno blanco con punta redonda."""
    if length < 1.5: return
    tip = (base[0] + length * math.cos(ang), base[1] + length * math.sin(ang))
    pen.line([base, tip], BLACK, w + 9)
    pen.line([base, tip], WHITE, w)

def hand(pen, c, ang, f, spread=1.0, scale=1.0):
    """Mano de 3 dedos. c: centro de la palma; ang: dirección (radianes, hacia donde apuntan los dedos).
    f: extensión de cada dedo [f0, f1, f2] (0 = escondido/curvado, 1 = estirado). f1 es el índice (centro)."""
    r = 18 * scale
    fan = [-0.75 * spread, 0.0, 0.75 * spread]
    lens = [32, 40, 32]
    fist = 1 - max(f)                                   # mano cerrada: se ven nudillos
    for k in (0, 2, 1):
        e = f[k]
        L = (lens[k] * e + 4) * scale
        a = ang + fan[k] * (0.35 + 0.65 * e)
        b = (c[0] + r * 0.55 * math.cos(a), c[1] + r * 0.55 * math.sin(a))
        finger(pen, b, a, L)
    pen.circle(c, r + 4.5, fill=BLACK)
    pen.circle(c, r, fill=WHITE)
    if fist > 0.55 and sum(f) < 1.2:                    # nudillos de puño
        for k in (-1, 0, 1):
            a = ang + k * 0.55
            p = (c[0] + r * 0.62 * math.cos(a), c[1] + r * 0.62 * math.sin(a))
            pen.arc([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], math.degrees(a) - 70, math.degrees(a) + 70, BLACK, 3)

# --------------------------------------------------------------- cabeza
def head_layer(p, k=SS):
    """Cabeza original (misma geometría que anim.duck_layer) en su propia capa 600x600, centro (300,300)."""
    im = Image.new("RGBA", (int(600 * k), int(560 * k)), (0, 0, 0, 0))
    pen = Pen(im, k)
    cx, cy, r = 300, 300, 128
    for (x0, x1, tipx, tipy) in [(250, 290, 245, 140), (280, 320, 300, 118), (310, 350, 355, 145)]:
        pen.poly([(x0, 200), (x1, 200), (tipx, tipy)], fill=WHITE, outline=BLACK, width=7)
    pen.circle((cx, cy), r, fill=SHADE, outline=BLACK, width=10)
    pen.circle((cx - 9, cy - 9), r - 14, fill=WHITE)                    # volumen suave
    pen.rect([255, 185, 345, 205], fill=WHITE)
    # cejas: brow > 0 sube, < 0 enojo (punta interna baja)
    for side, b in ((-1, p["brow_a"]), (1, p["brow_b"])):
        by = 222 - b * 22
        ang = max(0.0, -b) * 14
        if side < 0: pts = [(205, by + 10 - ang * 0.3), (240, by - 4), (280, by + 4 + ang)]
        else:        pts = [(320, by + 4 + ang), (360, by - 4), (395, by + 10 - ang * 0.3)]
        pen.line(pts, BLACK, 16)
    if p["glasses"] > 0.5:
        pen.rrect([198, 246, 292, 306], 18, BLACK)
        pen.rrect([308, 246, 402, 306], 18, BLACK)
        pen.rect([288, 254, 312, 266], BLACK)
        pen.line([(212, 258), (240, 258)], (95, 95, 108), 6)
        pen.line([(322, 258), (350, 258)], (95, 95, 108), 6)
        pen.circle((205, 253), 5, fill=GOLD); pen.circle((395, 253), 5, fill=GOLD)
    if p["blush"] > 0.02:
        a = int(170 * min(1, p["blush"]))
        bl = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = Pen(bl, k)
        bd.ellipse([190, 312, 238, 338], fill=(255, 120, 140, a)); bd.ellipse([362, 312, 410, 338], fill=(255, 120, 140, a))
        im.alpha_composite(bl)
    m = p["mouth"]; sm = p["smile"]
    if m > 0.06:
        o = m * 55
        pen.ellipse([228, 300, 372, 352], fill=ORANGE, outline=BLACK, width=7)
        pen.ellipse([250, 330, 350, 350 + o + 20], fill=(150, 30, 40), outline=BLACK, width=6)
        pen.ellipse([272, 345 + o, 328, 358 + o + 8], fill=(240, 110, 120))
        pen.ellipse([240, 340 + o, 360, 385 + o], fill=ORANGE, outline=BLACK, width=7)
    else:
        pen.ellipse([226, 304, 374, 378], fill=ORANGE, outline=BLACK, width=7)
        pen.ellipse([238, 312, 362, 350], fill=(255, 172, 70))             # brillo del pico
        if sm >= 0:
            h = 10 + 24 * sm
            pen.arc([250, 335 - h, 350, 335 + h * 0.4], 20, 160, BLACK, 6)
        else:
            h = 10 + 18 * -sm
            pen.arc([258, 338, 342, 338 + h * 1.6], 200, 340, BLACK, 6)
    if p["sweat"] > 0.05:
        s = p["sweat"]; x, y = 412, 220 + 30 * s
        pen.poly([(x, y - 26), (x - 13, y + 4), (x + 13, y + 4)], fill=(150, 210, 255), outline=BLACK, width=4)
        pen.circle((x, y + 6), 13, fill=(150, 210, 255), outline=BLACK, width=4)
        pen.circle((x, y + 6), 9, fill=(150, 210, 255))
    return im

# --------------------------------------------------------------- pato
def draw(p, flip=1.0, res=1.0):
    """Capa RGBA (600x900)*res del pato para el diccionario de pose p (ver REST).
    res > 1 para planos cerrados (se dibuja nítido, sin agrandar una imagen chica)."""
    q = dict(REST); q.update(p); p = q
    k = res * (SS if res <= 1.35 else 1.45)      # planos cerrados: menos supermuestreo (ya son grandes)
    im = Image.new("RGBA", (int(LW * k), int(LH * k)), (0, 0, 0, 0))
    pen = Pen(im, k)
    hip = (HIP[0], HIP[1] + p["body_dy"])
    sq = p["sq"]; sx = 1 / math.sqrt(max(0.3, sq))
    lean = p["lean"]
    def T(pt):   # espacio del cuerpo -> capa (squash desde la cadera + inclinación)
        x = hip[0] + (pt[0] - HIP[0]) * sx
        y = hip[1] + (pt[1] - HIP[1]) * sq
        return _rot((x, y), hip, lean)
    # piernas (IK, la rodilla dobla hacia afuera)
    for side, hx in ((-1, 280), (1, 320)):
        tag = "fa" if side < 0 else "fb"
        a = T((hx, 600))
        foot = (p[tag + "_x"], p[tag + "_y"])
        knee, tip = ik2(a, foot, 100, 96, -side)
        pen.line([a, knee, tip], BLACK, 16)
        fx, fy = tip
        pen.poly([(fx - 40, fy + 22), (fx + 40, fy + 22), (fx + 4, fy - 6)], fill=ORANGE, outline=BLACK, width=6)
        pen.poly([(fx - 30, fy + 18), (fx + 30, fy + 18), (fx + 4, fy + 2)], fill=(255, 175, 70))
        pen.line([(fx - 40, fy + 22), (fx + 40, fy + 22)], BLACK, 6)
    # torso
    tp = [T(pt) for pt in torso_poly(300, 432, 636, 64, p["belly"])]
    pen.poly(tp, fill=SHADE)
    pen.poly([T(pt) for pt in torso_poly(293, 438, 624, 57, p["belly"] * 0.9)], fill=WHITE)
    pen.poly(tp, outline=BLACK, width=10)
    # brazos: las líneas van detrás de la cabeza, las manos por delante (pueden taparse la cara)
    hands = []
    for tag, side in (("a", -1), ("b", 1)):
        y0 = 484
        sh = T((300 + side * (half_width(y0) - 6), y0))
        tgt = (p[tag + "_x"], p[tag + "_y"])
        elbow, wrist = ik2(sh, tgt, 88, 84, -side * p[tag + "_bend"], stretch=2.0)
        pen.line([sh, elbow, wrist], BLACK, 14)
        fa = math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0]) + math.radians(p[tag + "_rot"])
        c = (wrist[0] + 8 * math.cos(fa), wrist[1] + 8 * math.sin(fa))
        hands.append((c, fa, [p[tag + "_f0"], p[tag + "_f1"], p[tag + "_f2"]], p[tag + "_spread"]))
    # cabeza
    neck = T((300, 440))
    hl = head_layer(p, k)
    hs = p["hsq"]
    if abs(hs - 1) > 1e-3:
        hl = hl.resize((int(hl.width / math.sqrt(hs)), int(hl.height * hs)), Image.BICUBIC)
    ang = -(lean + p["htilt"])
    if abs(ang) > 0.05:
        hl = hl.rotate(ang, resample=Image.BICUBIC, center=(hl.width / 2, hl.height * (428 / 560)))
    # la base de la cabeza (300,428) queda pegada al cuello
    ox = neck[0] * k - hl.width / 2 + p["hdx"] * k
    oy = neck[1] * k - hl.height * (428 / 560) + p["hdy"] * k - 4 * k
    im.alpha_composite(hl, (int(ox), int(oy)))
    for c, fa, f, spread in hands:
        hand(pen, c, fa, f, spread)
    out = im.resize((int(LW * res), int(LH * res)), Image.LANCZOS)
    if flip < 0:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out

# ------------------------------------------------------------- composición
def paste(canvas, layer, x, y, scale=1.0, rot=0.0, flip=1.0, sx=1.0, sy=1.0):
    """Pega la capa con la cadera en (x, y), con precisión de subpíxel (sin temblor).
    flip: escala horizontal con signo (para girar), sx/sy: squash extra de todo el personaje."""
    res = layer.width / LW
    fx = scale * sx * (abs(flip) if abs(flip) > 0.04 else 0.04)
    fy = scale * sy
    lay = layer if flip >= 0 else layer.transpose(Image.FLIP_LEFT_RIGHT)
    wn, hn = max(1, int(round(LW * fx))), max(1, int(round(LH * fy)))
    if (wn, hn) != lay.size: lay = lay.resize((wn, hn), Image.BICUBIC)
    ax, ay = HIP[0] * fx, HIP[1] * fy
    if rot:
        pad = Image.new("RGBA", (wn * 2, hn * 2), (0, 0, 0, 0))
        pad.alpha_composite(lay, (int(wn - ax), int(hn - ay)))
        lay = pad.rotate(rot, resample=Image.BICUBIC, center=(wn, hn)); ax, ay = wn, hn
    px, py = int(round(x - ax)), int(round(y - ay))
    W, H = canvas.size
    x0, y0 = max(0, -px), max(0, -py)
    x1, y1 = min(lay.width, W - px), min(lay.height, H - py)
    if x1 <= x0 or y1 <= y0: return
    canvas.alpha_composite(lay.crop((x0, y0, x1, y1)), (px + x0, py + y0))

def shadow(canvas, x, y, width, alpha=90, height_above=0.0):
    """Sombra de contacto suave en el piso; se achica y aclara cuando el pato está en el aire."""
    f = 1 / (1 + height_above / 260)
    w, h = width * f, width * 0.16 * f
    a = int(alpha * f)
    pad = 40
    sh = Image.new("RGBA", (int(w * 2 + pad * 2), int(h * 2 + pad * 2)), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([pad, pad, pad + w * 2, pad + h * 2], fill=(10, 10, 30, a))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    canvas.alpha_composite(sh, (int(x - w - pad), int(y - h - pad)))

def hand_pos(p, tag):
    """Centro de la palma (coordenadas de la capa) para la pose p; sirve para que la mano agarre objetos."""
    q = dict(REST); q.update(p); p = q
    hip = (HIP[0], HIP[1] + p["body_dy"])
    sq = p["sq"]; sx = 1 / math.sqrt(max(0.3, sq))
    def T(pt):
        x = hip[0] + (pt[0] - HIP[0]) * sx; y = hip[1] + (pt[1] - HIP[1]) * sq
        return _rot((x, y), hip, p["lean"])
    side = -1 if tag == "a" else 1
    sh = T((300 + side * (half_width(484) - 6), 484))
    elbow, wrist = ik2(sh, (p[tag + "_x"], p[tag + "_y"]), 88, 84, -side * p[tag + "_bend"], stretch=2.0)
    fa = math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0]) + math.radians(p[tag + "_rot"])
    return (wrist[0] + 8 * math.cos(fa), wrist[1] + 8 * math.sin(fa)), fa

def to_world(p, pt):
    """Punto de la capa -> coordenadas de la escena según x, y, scale, flip de la pose."""
    fl = 1 if p.get("flip", 1) >= 0 else -1
    return (p["x"] + (pt[0] - HIP[0]) * p["scale"] * fl, p["y"] + (pt[1] - HIP[1]) * p["scale"])

def to_layer(p, pt):
    fl = 1 if p.get("flip", 1) >= 0 else -1
    return (HIP[0] + (pt[0] - p["x"]) / (p["scale"] * fl), HIP[1] + (pt[1] - p["y"]) / p["scale"])
