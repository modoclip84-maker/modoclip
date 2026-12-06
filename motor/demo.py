"""Videos demostrativos de cada sesion de mejoras: 1920x1080, 60 fps, 5 s, con el pato oficial.
Uso: python3 motor/demo.py v0.4 carpeta_salida      (genera Demo_<version>_<fecha>.mp4 y fotos de control)"""
import sys, os, math, subprocess, time, wave, datetime
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v0.4"
OUT = sys.argv[2] if len(sys.argv) > 2 else "."
FOTOS = "--fotos" in sys.argv
sys.argv = ["anim.py", "nosubs"]
import numpy as np
import anim
from stories import synth, SR                   # (antes de cambiar el lienzo: stories arma sus fondos verticales)
anim.W, anim.H = 1920, 1080                      # paste() recorta contra estas medidas
from PIL import Image, ImageDraw, ImageFilter
from anim import duck_layer, paste, BLACK, lerp
from acciones import (claves, tramo, mirar_a, gesto, Resorte, Salto, mezclar_emociones, temblor)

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
        if a <= t <= b: boca = 0.75 * math.sin(math.pi * (t - a) / (b - a)) ** 0.5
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

def audio(path):
    ev = [("ding", 0.52, 0.8), ("whoosh", 0.88, 0.9), ("boing", SALTO.aterriza, 0.9), ("pop", 2.15, 0.8), ("pop", 2.72, 0.9),
          ("pop", 3.22, 1.0), ("whoosh", 3.7, 0.6), ("cash", 4.22, 0.8)]
    fx = synth(ev, DUR, quiet=[(0, 0.5)])
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((fx * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fecha = datetime.date.today().isoformat()
    base = os.path.join(OUT, f"Demo_{VERSION}_{fecha}")
    if FOTOS:
        for tt in (0.3, 0.85, 1.0, 1.25, 1.55, 1.7, 2.3, 2.85, 3.4, 3.95, 4.4, 4.9):
            cuadro(tt).save(f"{base}_t{tt:.2f}.png")
        sys.exit(0)
    t0 = time.time()
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", base + "_v.mp4"], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        enc.stdin.write(cuadro(i / FPS).tobytes())
    enc.stdin.close(); enc.wait()
    audio(base + ".wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", base + "_v.mp4", "-i", base + ".wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-af", "loudnorm=I=-16:TP=-1.5", "-t", str(DUR), base + ".mp4"], check=True)
    os.remove(base + "_v.mp4"); os.remove(base + ".wav")
    print(f"ok {base}.mp4 render {time.time() - t0:.1f}s")
