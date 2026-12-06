"""Videos demostrativos de cada sesion de mejoras: 1920x1080, 60 fps, 5 s, con el pato oficial.
Uso: python3 motor/demo.py v0.4 carpeta_salida      (genera Demo_<version>_<fecha>.mp4 y fotos de control)"""
import sys, os, math, subprocess, time, wave, datetime
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v0.4"
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
FOTOS = "--fotos" in sys.argv
ESCENA = sys.argv[sys.argv.index("--escena") + 1] if "--escena" in sys.argv else "demo"
sys.argv = ["anim.py", "nosubs"]
import numpy as np
import anim
from stories import synth, SR                   # (antes de cambiar el lienzo: stories arma sus fondos verticales)
anim.W, anim.H = 1920, 1080                      # paste() recorta contra estas medidas
from PIL import Image, ImageDraw, ImageFilter
from anim import duck_layer, paste, BLACK, lerp
from acciones import (claves, tramo, mirar_a, gesto, Resorte, Salto, mezclar_emociones, temblor, Agarre)
from anim import vaso

W, H, FPS, DUR = 1920, 1080, 60, 5.0
PS = 1.0                                         # escala del pato
PISO = 985                                        # linea del piso en pantalla
HX, HY0 = 960, PISO - (807 - 620) * PS            # cadera en reposo

# ---------------------------------------------------------------- fondo con luz y profundidad
def fondo():
    im = Image.new("RGBA", (W, H)); px = im.load()
    a = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([62, 76, 120]), np.array([150, 120, 160])
    arr = (top * (1 - a) + bot * a)[:, None, :].repeat(W, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    luz = np.exp(-(((xx - 960) / 700) ** 2 + ((yy - 420) / 420) ** 2))      # foco calido detras del pato
    arr = arr + luz[..., None] * np.array([90, 70, 30])
    arr[PISO:] = np.array([70, 55, 80]) + np.linspace(0, 1, H - PISO)[:, None, None] * np.array([-30, -25, -30])
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([arr, np.full((H, W), 255, np.uint8)]), "RGBA")
    d = ImageDraw.Draw(im)
    d.line([(0, PISO), (W, PISO)], fill=(40, 30, 50), width=6)
    for k in range(-12, 13):                                                # tablas del piso en perspectiva
        d.line([(960 + k * 60, PISO), (960 + k * 260, H)], fill=(60, 48, 72), width=3)
    return im
FONDO = fondo()

def sombra(im, x, alto):
    """Sombra de contacto: se achica y se aclara cuando el pato se despega del piso."""
    k = 1 / (1 + alto / 260)
    w, h = 175 * PS * k, 26 * PS * k
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).ellipse([x - w, PISO - h, x + w, PISO + h], fill=int(150 * k))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    im.paste(Image.new("RGBA", (W, H), (20, 10, 30, 255)), (0, 0), sh)

# ---------------------------------------------------------------- actuacion
SALTO = Salto(0.72, alto=250, vuelo=0.56, prepara=0.24, asienta=0.5)
EMO = [(0.0, "aburrimiento"), (0.55, "sorpresa"), (1.02, "entusiasmo"), (2.0, "sarcasmo"), (4.15, "alegria")]
CUENTA = [(2.0, "relajada"), (2.15, "uno"), (2.62, "uno"), (2.72, "dos"), (3.12, "dos"), (3.22, "tres"),
          (3.62, "tres"), (3.78, "senalar"), (4.1, "senalar"), (4.25, "pulgar")]

def alto_cuerpo(t): return SALTO.estado(t)["alto"]
def cadera_y(t):
    s = SALTO.estado(t); return HY0 - s["alto"] + s["baja"] * PS
R_COPETE_Y = Resorte(cadera_y, frec=3.2, amort=0.22)                       # plumas: llegan tarde (follow through)
R_PANZA = Resorte(cadera_y, frec=4.5, amort=0.3)
def cabeza_lean(t): return mezclar_emociones(t, EMO)["lean"] + mezclar_emociones(t, EMO)["cabeza"]
R_COPETE_X = Resorte(cabeza_lean, frec=2.6, amort=0.2)

def actuar(t):
    e = mezclar_emociones(t, EMO)
    s = SALTO.estado(t)
    brazos = dict(e["brazos"])
    # mano derecha: cuenta con los dedos mirando la mano, despues senala a camara y pulgar arriba
    k_cuenta = tramo(t, 1.95, 0.3) * (1 - tramo(t, 4.15, 0.25))
    if k_cuenta > 0:
        base = brazos.get("der", {"mano": (409, 610), "ang": 1.57, "dedos": (0.35, 0.3, 0.35, 0.45)})
        pos = claves(t, [(1.95, (440, 400)), (2.15, (452, 372)), (2.62, (448, 376)), (2.72, (456, 366)), (3.12, (452, 370)),
                         (3.22, (460, 360)), (3.62, (456, 364)), (3.78, (470, 430)), (4.1, (474, 432))])
        ang = claves(t, [(1.95, -1.25), (3.62, -1.3), (3.78, -0.15), (4.1, -0.1)])
        pos = (pos[0], pos[1] + 7 * math.exp(-12 * ((t - 2.15) % 0.53)) * (2.1 < t < 3.7))   # golpecito al sumar dedo
        brazos["der"] = {"mano": tuple(lerp(a, b, k_cuenta) for a, b in zip(base["mano"], pos)),
                         "ang": lerp(base["ang"], ang, k_cuenta), "dedos": gesto(t, CUENTA)}
    if t >= 4.15:                                                         # pulgar arriba (alegria)
        k = tramo(t, 4.15, 0.22)
        brazos["der"] = {"mano": (lerp(474, 450, k), lerp(432, 440, k) - 12 * math.sin(min(1, (t - 4.15) / 0.3) * math.pi)),
                         "ang": 0.0, "dedos": gesto(t, CUENTA)}
    mir = e["mirar"]
    if 2.0 < t < 3.7:
        mir = claves(t, [(2.0, mir), (2.2, mirar_a((452, 372), 0.9)), (3.55, mirar_a((456, 364), 0.9)), (3.7, (0.0, 0.0))])
    elif t >= 3.7:
        mir = (0.0, 0.05)
    asomar = claves(t, [(0, 0), (0.55, 0), (0.65, 1.0), (1.1, 1.0), (1.3, 0.0), (2.25, 0.0), (2.4, 0.7), (3.4, 0.7), (3.6, 0)])
    copete = max(-28, min(28, -1.3 * R_COPETE_X.atraso(t)))
    cy = R_COPETE_Y.atraso(t)
    rig = dict(lean=e["lean"], cabeza=e["cabeza"], bob=e["bob"], baja=e["baja"] + s["baja"], mirar=mir, asomar=asomar,
               squash=e["squash"] + s["squash"], recoger=s["recoger"], brazos=brazos,
               copete=copete, copete_esc=max(0.6, min(1.4, 1 - 0.006 * cy)), panza=1 + max(-0.08, min(0.08, -0.0015 * R_PANZA.atraso(t))))
    if s["en_aire"]:                                                      # en el aire: brazos arriba sueltos
        u = (t - SALTO.despega) / SALTO.vuelo
        sw = 18 * math.sin(u * math.pi)
        rig["brazos"] = {"izq": {"mano": (175, 400 - sw), "ang": -2.3, "dedos": gesto(t, [(0, "abierta")])},
                         "der": {"mano": (425, 400 - sw), "ang": -0.8, "dedos": gesto(t, [(0, "abierta")])}}
    boca = 0.0
    for a, b in ((0.62, 1.0), (4.3, 4.85)):                               # "¡oh!" y sonrisa con pico abierto
        if a <= t <= b: boca = 0.75 * max(0.0, math.sin(math.pi * (t - a) / (b - a))) ** 0.5
    return rig, e["brow"], boca, alto_cuerpo(t)

def camara(t):
    """Zoom y encuadre con resorte suave: plano general en el salto, se cierra en la cuenta, abre en el remate."""
    z = claves(t, [(0, 1.0), (1.9, 1.0), (2.3, 1.38), (3.6, 1.42), (3.85, 1.25), (4.2, 1.12), (5.0, 1.15)])
    f = claves(t, [(0, (960, 560)), (1.9, (960, 520)), (2.3, (1010, 430)), (3.6, (1010, 430)), (3.85, (990, 480)), (5.0, (970, 520))])
    return z, f
R_Z = Resorte(lambda t: camara(t)[0], frec=1.6, amort=0.75)
R_FX = Resorte(lambda t: camara(t)[1][0], frec=1.6, amort=0.75)
R_FY = Resorte(lambda t: camara(t)[1][1], frec=1.6, amort=0.75)

def cuadro(t):
    im = FONDO.copy()
    rig, brow, boca, alto = actuar(t)
    sombra(im, HX, alto)
    y = cadera_y(t) - rig["baja"] * PS                                    # baja ya la maneja el rig (pies fijos)
    paste(im, duck_layer("stand", mouth=boca, brow=brow, t=t, rig=rig), HX, y, PS)
    z, fx, fy = R_Z(t), R_FX(t), R_FY(t)
    impacto = 10 * math.exp(-14 * max(0.0, t - SALTO.aterriza)) * (t >= SALTO.aterriza)
    zw, zh = W / z, H / z
    ox = max(0, min(W - zw, fx - zw / 2 + impacto * math.sin(t * 95)))
    oy = max(0, min(H - zh, fy - zh / 2 + impacto * math.cos(t * 80)))
    return im.crop((ox, oy, ox + zw, oy + zh)).resize((W, H), Image.LANCZOS).convert("RGB")

# ---------------------------------------------------------------- escena "agarre": alcanzar, cerrar los dedos, reaccionar
AX = 840                                          # el pato a la izquierda del centro, la mesa a su derecha
OBJ = (505, 548)                                  # vaso apoyado (coordenadas de la capa)
G = Agarre("der", OBJ, inicio=0.62, alcance=0.5, duda=0.22, cierre=0.16, toma=(-38, 4), ang=0.0, ancho=68,
           levantar_en=1.78, levantar=0.5, destino=(440, 420))
SALTO2 = Salto(2.42, alto=150, vuelo=0.46, prepara=0.22, asienta=0.5, fuerza=0.85)
EMO2 = [(0.0, "neutral"), (1.5, "sarcasmo"), (2.38, "entusiasmo"), (3.4, "alegria")]
def cadera_y2(t):
    s = SALTO2.estado(t); return HY0 - s["alto"] + s["baja"] * PS
R2_CY = Resorte(cadera_y2, frec=3.2, amort=0.22)
R2_PZ = Resorte(cadera_y2, frec=4.5, amort=0.3)
def _lean2(t):
    e = mezclar_emociones(t, EMO2); return e["lean"] + e["cabeza"] + 6 * tramo(t, 0.55, 0.5) * (1 - tramo(t, 1.7, 0.4))
R2_CX = Resorte(_lean2, frec=2.6, amort=0.2)

def actuar2(t):
    e = mezclar_emociones(t, EMO2); s = SALTO2.estado(t)
    g = G.estado(t)
    alcanza = tramo(t, 0.55, 0.5) * (1 - tramo(t, 1.7, 0.4))           # se inclina hacia el vaso y vuelve con el peso
    lean = e["lean"] + 6 * alcanza - 4 * g["peso"]
    brazos = {"der": Agarre.brazo(g)}
    izq = e["brazos"].get("izq")
    if t >= 3.4:                                                         # remate: pulgar arriba con la otra mano
        k = tramo(t, 3.4, 0.25)
        brazos["izq"] = {"mano": (lerp(190, 165, k), lerp(560, 430, k) - 10 * math.sin(min(1, max(0, t - 3.55) / 0.3) * math.pi)),
                         "ang": math.pi, "dedos": gesto(t, [(3.4, "relajada"), (3.62, "pulgar")])}
    elif izq:
        brazos["izq"] = izq
    if s["en_aire"]:
        u = (t - SALTO2.despega) / SALTO2.vuelo
        brazos["izq"] = {"mano": (175, 410 - 16 * math.sin(u * math.pi)), "ang": -2.3, "dedos": gesto(t, [(0, "abierta")])}
    mir = claves(t, [(0, (0.0, 0.0)), (0.35, mirar_a(OBJ, 0.9)), (1.6, mirar_a(OBJ, 0.9)), (2.1, mirar_a((440, 420), 0.8)),
                     (2.35, (0.0, 0.0))])
    asomar = claves(t, [(0, 0), (0.3, 0), (0.45, 0.8), (1.55, 0.8), (1.75, 0), (2.4, 0), (2.5, 1.0), (2.95, 1.0), (3.15, 0)])
    copete = max(-28, min(28, -1.3 * R2_CX.atraso(t)))
    rig = dict(lean=lean, cabeza=e["cabeza"], bob=e["bob"] + 6 * g["peso"], baja=e["baja"] + s["baja"] + 10 * alcanza,
               mirar=mir, asomar=asomar, squash=e["squash"] + s["squash"], recoger=s["recoger"], brazos=brazos,
               copete=copete, copete_esc=max(0.6, min(1.4, 1 - 0.006 * R2_CY.atraso(t))),
               panza=1 + max(-0.08, min(0.08, -0.0015 * R2_PZ.atraso(t))))
    vx, vy = g["objeto"]
    ola = max(-0.3, min(0.3, 0.004 * (G.estado(t)["mano"][1] - G.estado(max(0, t - 1 / 30))["mano"][1]) * 30 / 10))
    rig["objetos"] = [lambda d_: vaso(d_, vx, vy, 0.9, nivel=0.8, ola=ola)]
    boca = 0.0
    for a, b in ((2.5, 2.95), (3.55, 4.6)):
        if a <= t <= b: boca = 0.75 * max(0.0, math.sin(math.pi * (t - a) / (b - a))) ** 0.5
    return rig, e["brow"], boca, SALTO2.estado(t)["alto"]

def camara2(t):
    z = claves(t, [(0, 1.08), (0.6, 1.12), (1.2, 1.45), (1.7, 1.45), (2.2, 1.1), (3.3, 1.08), (5.0, 1.18)])
    f = claves(t, [(0, (900, 600)), (0.6, (940, 600)), (1.2, (1100, 560)), (1.7, (1080, 520)), (2.2, (920, 520)), (5.0, (880, 560))])
    return z, f
R2_Z = Resorte(lambda t: camara2(t)[0], frec=1.6, amort=0.75)
R2_FX = Resorte(lambda t: camara2(t)[1][0], frec=1.6, amort=0.75)
R2_FY = Resorte(lambda t: camara2(t)[1][1], frec=1.6, amort=0.75)
def a_pant(p): return (AX + (p[0] - 300) * PS, HY0 + (p[1] - 620) * PS)

def cuadro2(t):
    im = FONDO.copy(); d = ImageDraw.Draw(im)
    top = a_pant((0, OBJ[1] + 58 * 0.9))[1]                              # mesa a la altura de la base del vaso
    x0 = a_pant((462, 0))[0]
    d.rounded_rectangle([x0, top, x0 + 420, top + 40], radius=8, fill=(170, 115, 70), outline=BLACK, width=8)
    for lx in (x0 + 40, x0 + 360):
        d.rectangle([lx, top + 40, lx + 26, PISO], fill=(140, 92, 55), outline=BLACK, width=6)
    rig, brow, boca, alto = actuar2(t)
    sombra(im, AX, alto)
    paste(im, duck_layer("stand", mouth=boca, brow=brow, t=t, rig=rig), AX, cadera_y2(t) - SALTO2.estado(t)["baja"] * PS, PS)
    z, fx, fy = R2_Z(t), R2_FX(t), R2_FY(t)
    imp = 8 * math.exp(-14 * max(0.0, t - SALTO2.aterriza)) * (t >= SALTO2.aterriza)
    zw, zh = W / z, H / z
    ox = max(0, min(W - zw, fx - zw / 2 + imp * math.sin(t * 95))); oy = max(0, min(H - zh, fy - zh / 2 + imp * math.cos(t * 80)))
    return im.crop((ox, oy, ox + zw, oy + zh)).resize((W, H), Image.LANCZOS).convert("RGB")

# ---------------------------------------------------------------- escena "andar": caminar, para atras, trotar, correr, jadear
from acciones import Andar, GESTOS
PA = 0.85                                          # escala del pato en esta escena (mas lugar para correr)
HYA = PISO - (807 - 620) * PA
TRAMOS = [Andar(430, 900, 0.3, "caminar", PA), Andar(900, 690, 3.75, "atras", PA),
          Andar(690, 1280, 6.85, "trotar", PA), Andar(1280, 330, 8.75, "correr", PA)]
CARTEL = [(0.3, "CAMINAR"), (3.75, "PARA ATRÁS"), (6.85, "TROTAR"), (8.75, "CORRER"), (10.55, "")]
DUR_ANDAR = 13.0
def _tramo(t):
    for g in reversed(TRAMOS):
        if t >= g.t0: return g
    return TRAMOS[0]
def actuar_andar(t):
    g = _tramo(t); e = g.estado(t)
    rig = {k: e[k] for k in ("pies", "pies_giro", "rodillas", "bob", "baja", "lean", "cabeza", "mirar", "brazos", "copete", "copete_esc")}
    boca, brow, x, alto = 0.0, 0.3, e["x"], e["alto"]
    corredor = TRAMOS[-1]; ag = corredor.agitado(t)
    if t >= corredor.fin:                          # llega sin aire: manos en las rodillas, jadea; despues se compone
        k = tramo(t, corredor.fin, 0.25) * (1 - tramo(t, corredor.fin + 1.6, 0.4))
        jad = math.sin((t - corredor.fin) * 16)
        rig["baja"] = 22 * k; rig["lean"] = 0.0; rig["cabeza"] = 8 * k
        rig["bob"] = 6 * k + 3 * ag * jad; rig["panza"] = 1 + 0.05 * ag * jad
        rig["brazos"] = {"izq": {"mano": (lerp(191, 238, k), lerp(610, 700, k)), "ang": 1.4, "dedos": GESTOS["relajada"]},
                         "der": {"mano": (lerp(409, 362, k), lerp(610, 700, k)), "ang": 1.75, "dedos": GESTOS["relajada"]}}
        rig["mirar"] = claves(t, [(corredor.fin, (0.0, 0.3)), (corredor.fin + 1.7, (0.0, 0.3)), (corredor.fin + 2.0, (0.0, 0.0))])
        boca = 0.55 * ag * (0.6 + 0.4 * abs(jad)); brow = lerp(0.3, -0.2, k)
        if t > corredor.fin + 2.05:                # se compone, mira a camara y pulgar arriba
            k2 = tramo(t, corredor.fin + 2.05, 0.25)
            rig["brazos"]["der"] = {"mano": (lerp(409, 445, k2), lerp(610, 440, k2)), "ang": 0.0,
                                    "dedos": gesto(t, [(corredor.fin + 2.05, "relajada"), (corredor.fin + 2.25, "pulgar")])}
            rig["asomar"] = k2; brow = 0.3 + 0.8 * k2
    return rig, boca, brow, x, alto, e["velocidad"], g

def polvo(d, x, y, edad, fuerza):
    if not 0 <= edad < 0.45: return
    for n, dx in enumerate((-1, 1, -0.4)):
        r = (14 + 60 * edad) * fuerza; a = int(150 * (1 - edad / 0.45))
        d.ellipse([x + dx * 55 * edad * 2 - r, y - r * 0.6 - 30 * edad, x + dx * 55 * edad * 2 + r, y + r * 0.2 - 30 * edad],
                  fill=(200, 185, 210, a))

def cuadro_andar(t):
    im = FONDO3.copy()
    rig, boca, brow, x, alto, vel, g = actuar_andar(t)
    sombra(im, x, alto / PA)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    for gg in TRAMOS:                               # polvo en cada pisada al trotar/correr
        if not gg.p["corre"]: continue
        for tp, lado in gg.pisadas:
            if 0 <= t - tp < 0.45:
                e = gg.estado(tp); px = e["x"] + (e["pies"][lado][0] - 300) * PA
                polvo(d, px, PISO, t - tp, 1.3 if gg.modo == "correr" else 0.8)
    if g.modo == "correr" and vel > 0.5:            # lineas de velocidad detras
        for n in range(5):
            yy = 560 + n * 70; L = 260 * vel
            x0 = x - g.dir * (150 + 40 * (n % 2))
            d.line([(x0, yy), (x0 - g.dir * L, yy)], fill=(255, 255, 255, int(120 * vel)), width=8)
    im.alpha_composite(capa)
    paste(im, duck_layer("stand", mouth=boca, brow=brow, t=t, rig=rig), x, HYA - alto, PA)
    for tc, txt in reversed(CARTEL):
        if t >= tc:
            if txt:
                dd = ImageDraw.Draw(im); f = F_DEMO(64); tw = dd.textlength(txt, font=f)
                dd.text(((W - tw) / 2, 60), txt, font=f, fill=(255, 230, 60), stroke_width=6, stroke_fill=BLACK)
            break
    return im.convert("RGB")
from stories import F as F_DEMO
EV_ANDAR = ([("paso", tp, 0.9 if g.modo != "correr" else 1.0) for g in TRAMOS for tp, _ in g.pisadas] +
            [("whoosh", TRAMOS[3].t0 + 0.1, 0.8), ("scratch", TRAMOS[3].fin - 0.35, 0.7), ("cash", TRAMOS[3].fin + 2.3, 0.7)])

def _fondo3():
    """Referencias en la pared y el piso para que se lea el avance (cuadros y una planta)."""
    im = FONDO.copy(); d = ImageDraw.Draw(im)
    for x, c in ((260, (230, 170, 90)), (820, (120, 180, 210)), (1380, (200, 120, 150))):
        d.rectangle([x, 330, x + 200, 480], fill=(70, 50, 60), outline=BLACK, width=7)
        d.rectangle([x + 16, 346, x + 184, 464], fill=c)
        d.ellipse([x + 60, 370, x + 140, 450], fill=tuple(min(255, v + 40) for v in c))
    for x in (1720,):
        d.polygon([(x - 50, PISO), (x + 50, PISO), (x + 62, PISO - 110), (x - 62, PISO - 110)], fill=(180, 90, 60), outline=BLACK, width=6)
        for a in (-0.9, -0.4, 0.0, 0.4, 0.9):
            d.line([(x, PISO - 110), (x + 170 * math.sin(a), PISO - 110 - 170 * math.cos(a))], fill=(60, 140, 70), width=14)
    return im
FONDO3 = _fondo3()

EV2 = [("whoosh", 0.58, 0.6), ("tick", G.contacto, 0.9), ("pop", G.contacto + 0.12, 0.7), ("whoosh", 1.78, 0.5),
       ("ding", 2.05, 0.7), ("whoosh", 2.6, 0.7), ("boing", SALTO2.aterriza, 0.85), ("cash", 3.62, 0.8)]

def audio(path, ev=None):
    ev = ev or [("ding", 0.52, 0.8), ("whoosh", 0.88, 0.9), ("boing", SALTO.aterriza, 0.9), ("pop", 2.15, 0.8), ("pop", 2.72, 0.9),
          ("pop", 3.22, 1.0), ("whoosh", 3.7, 0.6), ("cash", 4.22, 0.8)]
    fx = synth(ev, DUR, quiet=[(0, 0.5)] if ESCENA == "demo" else [(0, DUR)])
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((fx * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fecha = datetime.date.today().isoformat()
    base = os.path.join(OUT, f"Demo_{VERSION}_{fecha}" if ESCENA == "demo" else f"Prueba_{ESCENA}_{VERSION}_{fecha}")
    if ESCENA == "agarre": cuadro, EV = cuadro2, EV2
    elif ESCENA == "andar": cuadro, EV, DUR = cuadro_andar, EV_ANDAR, DUR_ANDAR
    else: EV = None
    if FOTOS:
        for tt in ((0.3, 0.85, 1.0, 1.25, 1.55, 1.7, 2.3, 2.85, 3.4, 3.95, 4.4, 4.9) if ESCENA == "demo" else
                   (1.0, 1.2, 1.4, 1.6, 5.0, 5.3, 7.6, 7.75, 9.3, 9.42, 10.8, 12.6) if ESCENA == "andar" else (0.3, 0.75, 1.1, 1.36, 1.5, 1.9, 2.3, 2.5, 2.8, 3.1, 3.7, 4.6)):
            cuadro(tt).save(f"{base}_t{tt:.2f}.png")
        sys.exit(0)
    t0 = time.time()
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", base + "_v.mp4"], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        enc.stdin.write(cuadro(i / FPS).tobytes())
    enc.stdin.close(); enc.wait()
    audio(base + ".wav", EV)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base + "_v.mp4", "-i", base + ".wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-af", "loudnorm=I=-16:TP=-1.5", "-t", str(DUR), base + ".mp4"], check=True)
    os.remove(base + "_v.mp4"); os.remove(base + ".wav")
    print(f"ok {base}.mp4 render {time.time() - t0:.1f}s")
