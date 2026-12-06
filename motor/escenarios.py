"""Escenarios 2D con iluminación, sombras y profundidad para Pato Clip (vertical 1080x1920).

Cada escenario devuelve capas separadas para poder poner al pato en medio:
    fondo (pared, ventana, muebles), luz (se suma por encima del pato), frente (objetos desenfocados).
Se generan una sola vez y se reutilizan en todos los fotogramas (rápido).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 1080, 1920
BLACK = (20, 20, 24)
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
def F(sz):
    try: return ImageFont.truetype(ANTON, sz)
    except OSError: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)

def vgrad(w, h, top, bot, power=1.0):
    a = (np.linspace(0, 1, h) ** power)[:, None, None]
    arr = np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a
    arr = np.broadcast_to(arr, (h, w, 3)).astype(np.uint8)
    return Image.fromarray(arr).convert("RGBA")

def radial(w, h, cx, cy, r, color, alpha=255, power=2.0):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = (np.clip(1 - d, 0, 1) ** power * alpha).astype(np.uint8)
    im = np.zeros((h, w, 4), np.uint8); im[..., :3] = color; im[..., 3] = a
    return Image.fromarray(im, "RGBA")

def vignette(strength=0.55):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    a = (np.clip(d - 0.55, 0, 1) ** 1.4 * 255 * strength).astype(np.uint8)
    im = np.zeros((H, W, 4), np.uint8); im[..., 3] = a
    return Image.fromarray(im, "RGBA")
VIGNETTE = None

def soft(im, r): return im.filter(ImageFilter.GaussianBlur(r))

def outline_rect(d, box, fill, w=8, r=0):
    if r: d.rounded_rectangle(box, radius=r, fill=fill, outline=BLACK, width=w)
    else: d.rectangle(box, fill=fill, outline=BLACK, width=w)

# ------------------------------------------------------------ dormitorio
def bedroom(floor_y=1480):
    """Dormitorio de mañana: luz de ventana, haz de sol, cama, mesa de luz con lámpara."""
    bg = vgrad(W, H, (252, 233, 204), (232, 200, 168))
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 90):                                   # empapelado sutil
        d.rectangle([x, 0, x + 40, floor_y], fill=(246, 222, 190))
    bg = Image.blend(vgrad(W, H, (252, 233, 204), (232, 200, 168)), bg, 0.45)
    d = ImageDraw.Draw(bg)
    # ventana
    wx0, wy0, wx1, wy1 = 90, 260, 520, 860
    sky = vgrad(wx1 - wx0, wy1 - wy0, (120, 190, 250), (255, 225, 170))
    sky.alpha_composite(radial(wx1 - wx0, wy1 - wy0, 330, 420, 260, (255, 250, 210), 255, 1.6))
    bg.alpha_composite(sky, (wx0, wy0))
    sd = ImageDraw.Draw(bg)
    for cx_, cy_, rr in [(200, 470, 50), (260, 455, 60), (320, 475, 45)]:   # nubecita
        sd.ellipse([cx_ - rr, cy_ - rr * 0.6, cx_ + rr, cy_ + rr * 0.6], fill=(255, 255, 255))
    outline_rect(sd, [wx0, wy0, wx1, wy1], None, 14)
    sd.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=BLACK, width=10)
    sd.line([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], fill=BLACK, width=10)
    outline_rect(sd, [wx0 - 30, wy1, wx1 + 30, wy1 + 34], (240, 240, 235), 8, 6)
    # cortinas
    for side in (0, 1):
        x0 = wx0 - 70 if side == 0 else wx1 - 10
        pts = [(x0, wy0 - 60), (x0 + 80, wy0 - 60), (x0 + 60 + (20 if side == 0 else -20), wy1 + 80), (x0 - 10, wy1 + 100)]
        sd.polygon(pts, fill=(235, 120, 95), outline=BLACK, width=8)
        for k in range(1, 3):
            sd.line([(x0 + k * 26, wy0 - 50), (x0 + k * 24, wy1 + 80)], fill=(205, 95, 75), width=6)
    sd.rectangle([wx0 - 100, wy0 - 76, wx1 + 100, wy0 - 58], fill=(120, 80, 50), outline=BLACK, width=6)
    # cuadro
    outline_rect(sd, [700, 330, 960, 560], (250, 245, 235), 10, 6)
    sd.polygon([(730, 530), (800, 420), (860, 500), (900, 450), (935, 530)], fill=(110, 170, 110), outline=BLACK, width=6)
    sd.ellipse([880, 370, 920, 410], fill=(255, 200, 60), outline=BLACK, width=5)
    # piso de madera con perspectiva
    fl = vgrad(W, H - floor_y, (196, 140, 92), (140, 96, 62), 0.8)
    fd = ImageDraw.Draw(fl)
    for k in range(-8, 16):
        x0 = W / 2 + k * 120
        fd.line([(W / 2 + (x0 - W / 2) * 0.55, 0), (x0 + (x0 - W / 2) * 0.7, H - floor_y)], fill=(150, 104, 66), width=5)
    for y in (70, 170, 300):
        fd.line([(0, y), (W, y)], fill=(160, 112, 72), width=3)
    bg.alpha_composite(fl, (0, floor_y))
    sd = ImageDraw.Draw(bg)
    sd.rectangle([0, floor_y - 26, W, floor_y], fill=(245, 240, 228), outline=BLACK, width=6)   # zócalo
    # oclusión: sombra donde la pared se junta con el piso
    ao = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ao).rectangle([0, floor_y - 10, W, floor_y + 60], fill=(60, 30, 10, 70))
    bg.alpha_composite(soft(ao, 22))
    # cama (derecha)
    sd = ImageDraw.Draw(bg)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([600, floor_y - 30, 1160, floor_y + 70], fill=(40, 20, 10, 110))
    bg.alpha_composite(soft(shadow, 18))
    sd = ImageDraw.Draw(bg)
    outline_rect(sd, [1000, 900, 1080, floor_y], (150, 95, 60), 10, 10)                       # cabecera
    outline_rect(sd, [640, 1180, 1080, 1330], (250, 250, 245), 10, 26)                          # colchón
    outline_rect(sd, [620, 1240, 1080, 1420], (80, 140, 220), 10, 30)                           # frazada
    for k in range(4):
        sd.arc([650 + k * 110, 1260, 760 + k * 110, 1330], 200, 340, fill=(60, 115, 190), width=6)
    outline_rect(sd, [860, 1110, 1010, 1200], (255, 255, 255), 9, 34)                           # almohada
    outline_rect(sd, [650, 1410, 690, floor_y], (150, 95, 60), 8, 6)
    # mesa de luz (izquierda) + lámpara
    outline_rect(sd, [70, 1180, 330, floor_y], (170, 110, 70), 10, 10)
    sd.line([(70, 1290), (330, 1290)], fill=BLACK, width=8)
    sd.ellipse([186, 1225, 214, 1253], fill=(230, 190, 90), outline=BLACK, width=5)
    sd.rectangle([110, 1060, 128, 1180], fill=(60, 60, 70), outline=BLACK, width=5)
    sd.polygon([(70, 1070), (170, 1070), (145, 980), (95, 980)], fill=(255, 215, 110), outline=BLACK, width=8)
    # luz: haz de sol desde la ventana + brillo de lámpara (se suma encima de todo, también del pato)
    light = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(light)
    ld.polygon([(wx0 + 20, wy0 + 40), (wx1, wy0 + 40), (900, H), (60, H)], fill=(255, 220, 140, 46))
    light = soft(light, 40)
    light.alpha_composite(radial(W, H, 120, 1030, 240, (255, 210, 120), 70, 2.0))
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))                 # planta en primer plano, desenfocada
    fd = ImageDraw.Draw(front)
    fd.rounded_rectangle([-40, 1720, 190, 1960], radius=30, fill=(200, 90, 60), outline=BLACK, width=12)
    for k, (ang, ln) in enumerate([(-100, 420), (-75, 470), (-55, 360), (-125, 380), (-35, 300)]):
        a = math.radians(ang); x0, y0 = 80, 1740
        x1, y1 = x0 + ln * math.cos(a), y0 + ln * math.sin(a)
        fd.ellipse([min(x0, x1) - 40, min(y0, y1) - 10, max(x0, x1) + 40, max(y0, y1) + 10], fill=(60, 150, 80), outline=BLACK, width=10)
    front = soft(front, 9)
    return dict(bg=bg.convert("RGBA"), light=light, front=front, floor=floor_y)

# ------------------------------------------------------- sala del botón
def button_room(floor_y=1500):
    """Sala misteriosa de noche: paneles, monitores, foco de luz sobre el pedestal del botón rojo."""
    bg = vgrad(W, H, (16, 22, 48), (34, 40, 86))
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 180):                                    # paneles de pared
        d.rounded_rectangle([x + 10, 120, x + 170, floor_y - 60], radius=14, fill=(26, 34, 70), outline=(10, 12, 30), width=6)
        d.line([(x + 30, 160), (x + 30, floor_y - 100)], fill=(46, 58, 110), width=4)
    rng = random.Random(4)
    for k, x in enumerate((60, 820)):                               # monitores
        outline_rect(d, [x, 430, x + 200, 600], (12, 50, 80), 10, 12)
        for j in range(5):
            d.line([(x + 20, 455 + j * 28), (x + 180 - rng.randint(0, 100), 455 + j * 28)], fill=(25, 227, 240), width=6)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for x in (60, 820):
        glow.alpha_composite(radial(W, H, x + 100, 515, 240, (25, 227, 240), 60, 2.0))
    bg.alpha_composite(glow)
    fl = vgrad(W, H - floor_y, (40, 44, 70), (14, 16, 30), 0.9)
    fd = ImageDraw.Draw(fl)
    for k in range(-10, 20):
        x0 = W / 2 + k * 140
        fd.line([(W / 2 + (x0 - W / 2) * 0.5, 0), (x0 + (x0 - W / 2) * 0.8, H - floor_y)], fill=(52, 58, 92), width=4)
    bg.alpha_composite(fl, (0, floor_y))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, floor_y - 18, W, floor_y], fill=(60, 66, 110), outline=BLACK, width=6)
    # foco de luz desde arriba sobre el pedestal (x ~ 760)
    light = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(light).polygon([(700, 0), (820, 0), (1040, floor_y + 80), (480, floor_y + 80)], fill=(200, 220, 255, 38))
    light = soft(light, 30)
    light.alpha_composite(radial(W, H, 760, floor_y + 40, 300, (220, 230, 255), 60, 1.5))
    return dict(bg=bg, light=light, front=None, floor=floor_y)

def pedestal(canvas, x, floor_y, t, pressed=0.0, label="NO TOCAR", glow=1.0, color=(230, 40, 40)):
    """Pedestal con botón rojo grande que brilla (pressed 0..1 lo hunde)."""
    d = ImageDraw.Draw(canvas)
    d.polygon([(x - 120, floor_y), (x + 120, floor_y), (x + 90, floor_y - 330), (x - 90, floor_y - 330)], fill=(120, 126, 150), outline=BLACK, width=10)
    d.rectangle([x - 110, floor_y - 360, x + 110, floor_y - 320], fill=(150, 156, 180), outline=BLACK, width=10)
    # cartel con rayas de peligro
    sx0, sy0 = x - 105, floor_y - 250
    sign = Image.new("RGBA", (210, 90), (255, 210, 40, 255)); sdw = ImageDraw.Draw(sign)
    for k in range(-3, 10):
        sdw.polygon([(k * 30, 90), (k * 30 + 15, 90), (k * 30 + 45, 0), (k * 30 + 30, 0)], fill=BLACK)
    sdw.rectangle([12, 18, 198, 72], fill=(255, 210, 40))
    canvas.alpha_composite(sign, (int(sx0), int(sy0)))
    d = ImageDraw.Draw(canvas)
    d.rectangle([sx0, sy0, x + 105, sy0 + 90], outline=BLACK, width=8)
    f = F(46 if len(label) < 10 else 36); tb = d.textbbox((0, 0), label, font=f)
    d.text((x - (tb[2] - tb[0]) / 2, sy0 + 20), label, font=f, fill=BLACK)
    pulse = 0.75 + 0.25 * math.sin(t * 5)
    if glow > 0:
        canvas.alpha_composite(radial(W, H, x, floor_y - 380, 220, color, int(110 * pulse * glow), 1.8))
    d = ImageDraw.Draw(canvas)
    by = floor_y - 375 + 22 * pressed
    d.ellipse([x - 90, by - 20, x + 90, by + 40], fill=tuple(int(c * 0.6) for c in color), outline=BLACK, width=8)
    d.ellipse([x - 80, by - 50 + 26 * pressed, x + 80, by + 20], fill=color, outline=BLACK, width=8)
    d.ellipse([x - 50, by - 40 + 26 * pressed, x - 10, by - 25 + 26 * pressed], fill=(255, 150, 150))
    return (x, by - 20)          # punto donde se aprieta

def mug(canvas, x, y, rot=0.0, coffee=1.0, s=1.0):
    """Taza (objeto para agarrar). (x, y) = centro del asa del lado de la mano."""
    lay = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([50, 60, 150, 170], radius=18, fill=(250, 250, 250), outline=BLACK, width=8)
    d.arc([130, 85, 185, 145], -90, 90, fill=BLACK, width=10)
    d.ellipse([56, 52, 144, 78], fill=(110, 65, 30) if coffee > 0.2 else (230, 230, 230), outline=BLACK, width=6)
    d.text((72, 92), "M", font=F(48), fill=(240, 120, 40))
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, center=(155, 115))
    if s != 1: lay = lay.resize((int(220 * s), int(220 * s)), Image.BICUBIC)
    canvas.alpha_composite(lay, (int(x - 155 * s), int(y - 115 * s)))

def splash(canvas, x, y, u):
    """Mancha de café que se expande (u 0..1)."""
    if u <= 0: return
    d = ImageDraw.Draw(canvas); rng = random.Random(5)
    r = 40 + 170 * min(1, u * 1.6)
    d.ellipse([x - r, y - r * 0.22, x + r, y + r * 0.22], fill=(110, 65, 30), outline=BLACK, width=6)
    for k in range(9):
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95); dist = (60 + rng.uniform(0, 160)) * min(1, u * 1.3)
        hgt = math.sin(min(1, u * 1.2) * math.pi) * 140 * rng.uniform(0.4, 1)
        px, py = x + math.cos(a) * dist * 1.4, y - hgt
        rr = rng.uniform(10, 22) * (1 - u * 0.4)
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(110, 65, 30), outline=BLACK, width=4)

def light_rays(t, color=(255, 255, 255), alpha=60, cx=W / 2, cy=800):
    """Rayos giratorios (para la revelación final)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(14):
        a0 = t * 0.4 + k * 2 * math.pi / 14
        a1 = a0 + 0.12
        d.polygon([(cx, cy), (cx + 2400 * math.cos(a0), cy + 2400 * math.sin(a0)), (cx + 2400 * math.cos(a1), cy + 2400 * math.sin(a1))],
                  fill=color + (alpha,))
    return soft(im, 6)
