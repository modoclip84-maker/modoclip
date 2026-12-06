"""Video de prueba del rig nuevo: "¿Qué pasaría si un pato se despertara con dedos?" (vertical 1080x1920).

Muestra: dedos que aparecen, señalar, contar, palmas, agarrar y soltar objetos, taparse la cara,
manos a la cabeza, caminata, giro, salto, brazo de goma, panza con resorte, lip sync, luz y sombras,
cámara suave, efectos y música sincronizados con la voz y con pausas cómicas.

Uso: python3 video_dedos.py CARPETA_VOZ [--prueba] [--desde N --hasta M]
CARPETA_VOZ tiene voz.wav, voz.bounds.json y palabras.json (armar_voz.py + tiempos_palabras.py).
"""
import sys, os, json, math, wave, subprocess, argparse, time
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, gestos, escenarios as E, sonido

W, H, FPS = 1080, 1920, 30
CYAN, YEL, WHITE, BLACK = (25, 227, 240), (255, 230, 40), (250, 250, 248), (20, 20, 24)
PAUSA = {2: 0.3, 4: 1.0, 5: 0.5, 7: 1.9, 10: 1.7, 11: 1.4}     # silencios cómicos después de cada frase
QUIET = {5, 8}                                                   # escenas sin música (el giro)
HOT = {"DEDOS", "DEDO", "SEÑALAR", "VOS", "IDEAS", "CUATRO", "TRES", "CAFÉ", "SEGUNDOS", "VERGÜENZA", "BOTÓN",
       "ROJO", "TOCAR", "ESTILO", "SUSCRIBIRSE", "GENIALES"}
SUB_Y = 1610

# ---------------------------------------------------------- voz con pausas
def load_voice(folder):
    with wave.open(f"{folder}/voz.wav") as f:
        sr = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    b = json.load(open(f"{folder}/voz.bounds.json"))
    words = json.load(open(f"{folder}/palabras.json"))
    lines = [l.strip() for l in open(f"{folder}/guion.txt", encoding="utf-8") if l.strip()]
    parts, nb, t = [], [], 0.0
    for n, (a, z) in enumerate(b):
        seg = x[int(a * sr): int(z * sr)]
        extra = PAUSA.get(n, 0.0)
        parts += [seg, np.zeros(int(extra * sr), np.float32)]
        d = len(seg) / sr + extra
        nb.append((t, t + d)); t += d
    v = np.concatenate(parts)
    out = f"{folder}/voz_pausas.wav"
    with wave.open(out, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(v, -1, 1) * 32767).astype(np.int16).tobytes())
    return out, nb, words, lines

# ---------------------------------------------------------- utilidades de cuadro
def camera(im, z=1.0, cx=0.5, cy=0.5, shake=0.0, t=0.0, rot=0.0):
    """Zoom/encuadre con precisión de subpíxel (sin saltos) + temblor suave."""
    if z == 1.0 and not shake and not rot: return im
    zw, zh = W / z, H / z
    ox = (W - zw) * cx + math.sin(t * 83) * shake + math.sin(t * 31) * shake * 0.5
    oy = (H - zh) * cy + math.cos(t * 71) * shake
    ox = max(0, min(W - zw, ox)); oy = max(0, min(H - zh, oy))
    return im.transform((W, H), Image.AFFINE, (1 / z, 0, ox, 0, 1 / z, oy), resample=Image.BICUBIC)

def bulb(im, x, y, s):
    if s <= 0.02: return
    d = ImageDraw.Draw(im); r = 52 * s
    im.alpha_composite(E.radial(W, H, x, y, 170 * s, (255, 240, 120), 140, 1.6))
    d = ImageDraw.Draw(im)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 236, 110), outline=BLACK, width=8)
    d.rectangle([x - r * 0.45, y + r * 0.8, x + r * 0.45, y + r * 1.35], fill=(170, 170, 180), outline=BLACK, width=6)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(x + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3), (x + math.cos(a) * r * 1.75, y + math.sin(a) * r * 1.75)], fill=BLACK, width=7)

def big_text(im, txt, y, size, fill, s=1.0, stroke=12):
    if s <= 0.02: return
    d = ImageDraw.Draw(im); f = E.F(int(size * s)); bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    d.text(((W - (bb[2] - bb[0])) / 2, y - (bb[3] - bb[1]) / 2), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLACK)

def pop_in(u):           # escala de "pop" con overshoot
    return 0 if u <= 0 else gestos.EASE["back"](min(1, u / 0.25))

# ---------------------------------------------------------- subtítulos
def chunks(bounds, words, lines):
    out = []
    for n, ((a, z), wt, line) in enumerate(zip(bounds, words, lines)):
        ws = line.split(); lead = 0.1 if n == 0 else 0.0
        if not wt or len(wt) != len(ws): wt = [[i * (z - a) / len(ws), (i + 1) * (z - a) / len(ws)] for i in range(len(ws))]
        groups, g = [], []
        for i, w in enumerate(ws):
            g.append(i)
            if len(g) == 3 or w.endswith((",", ".", "?", "!", ":", "...")): groups.append(g); g = []
        if g: groups.append(g)
        for k, gr in enumerate(groups):
            s0 = a + lead + wt[gr[0]][0] - 0.04
            e0 = a + lead + wt[groups[k + 1][0]][0] - 0.04 if k + 1 < len(groups) else min(z, a + lead + wt[gr[-1]][1] + 0.6)
            out.append((s0, e0, [ws[i].upper() for i in gr]))
    return out

def draw_sub(im, t, CH):
    for a, b, ws in CH:
        if a <= t < b:
            d = ImageDraw.Draw(im)
            pop = 1.0 + 0.14 * max(0, 1 - (t - a) / 0.1)
            f = E.F(int(104 * pop)); sp = d.textlength(" ", font=f)
            wd = [d.textbbox((0, 0), w, font=f, stroke_width=11)[2] for w in ws]
            tw = sum(wd) + sp * (len(ws) - 1)
            if tw > W - 90:
                k = (W - 90) / tw; f = E.F(int(104 * pop * k)); sp *= k
                wd = [d.textbbox((0, 0), w, font=f, stroke_width=11)[2] for w in ws]; tw = sum(wd) + sp * (len(ws) - 1)
            x = (W - tw) / 2
            for w, ww in zip(ws, wd):
                clean = w.strip(",.¿?¡!:")
                d.text((x, SUB_Y), w, font=f, fill=YEL if clean in HOT else WHITE, stroke_width=11, stroke_fill=BLACK)
                x += ww + sp
            return

# ---------------------------------------------------------- escenas
LOC = {}
def build(bounds, words, lines):
    """Arma cada escena: actor con gestos en tiempo local, accesorios, cámara y efectos."""
    LOC["bed"] = E.bedroom(); LOC["room"] = E.button_room(); LOC["vig"] = E.vignette(0.5)
    FL_B, FL_R = LOC["bed"]["floor"], LOC["room"]["floor"]
    sc = []
    def wt(n, i):                       # inicio de la palabra i de la frase n (tiempo local de la escena)
        ws = words[n]; lead = 0.1 if n == 0 else 0.0
        if not ws: return lead + i * 0.3
        return lead + ws[min(i, len(ws) - 1)][0]
    D = [z - a for a, z in bounds]

    # 0 · gancho: primer plano de la mano redonda; los dedos aparecen uno a uno
    a = gestos.Actor(x=400, y=1830, scale=2.5)
    a.key(0, **gestos._hand("b", 410, 420, rot=-30, f=gestos.MITT, spread=1.1), brow_a=0.3, brow_b=0.3, smile=0.2, htilt=6)
    td = wt(0, 8)
    for k, fn in enumerate(("f1", "f0", "f2")):
        a.to(td + k * 0.1, 0.14, "back", **{"b_" + fn: 1.0})
        a.events.append(("plop", td + k * 0.1))
    a.surprise(td + 0.35, hands=False)
    a.to(td + 0.35, 0.3, "back", htilt=-8.0, brow_a=1.0, brow_b=1.0)
    sc.append(dict(loc="bed", actor=a, res=1.9, ev=[("whoosh", 0.0, 0.6)],
                   cam=lambda t, D=D[0]: (1.0 + 0.05 * t / D, 0.5, 0.5, 0)))

    # 1 · "me pasó a mí" (se señala) + "señalar todo" (señala muchas cosas, rápido)
    a = gestos.Actor(x=560, y=1270, scale=1.3)
    a.shrug(wt(1, 0))
    a.to(wt(1, 2), 0.25, "back", **gestos._hand("b", 345, 525, rot=190, f=gestos.POINT), **gestos._hand("a", 198, 638, f=gestos.MITT),
         smile=0.9, brow_b=1.0, htilt=-5)
    t = wt(1, 11)
    a.point(t - 0.25, "a", (150, 420)); a.point(t + 0.2, "b", (470, 330), rot=-10, cocky=False)
    a.point(t + 0.6, "a", (130, 560), cocky=False); a.point(t + 1.0, "b", (480, 560), cocky=False)
    sc.append(dict(loc="bed", actor=a, res=1.3, ev=[],
                   cam=lambda t: (1.04, 0.5, 0.55, 0)))

    # 2 · "Vos. Sí, vos." señala a cámara con golpes de zoom
    a = gestos.Actor(x=540, y=1420, scale=1.7)
    a.point(wt(2, 0) - 0.3, "b", (440, 545), rot=10)
    a.to(wt(2, 1), 0.2, "back", htilt=8, hdy=-10, brow_a=-0.3, brow_b=1.0)
    t = wt(2, 8)
    for k in range(4):
        a.to(t + k * 0.12, 0.12, "inout", b_rot=(25 if k % 2 == 0 else -5))
    a.to(t + 0.5, 0.2, "inout", b_rot=10)
    p1, p2 = wt(2, 0), wt(2, 2)
    def cam2(t, p1=p1, p2=p2):
        z = 1.0 + (0.12 if t >= p1 else 0) + (0.12 if t >= p2 else 0)
        return (z, 0.62, 0.35, 0)
    sc.append(dict(loc="bed", actor=a, res=1.7, ev=[("whoosh", p1, 0.5), ("whoosh", p2, 0.5)], cam=cam2))

    # 3 · camina orgulloso al centro y aparece la lamparita de "ideas geniales"
    a = gestos.Actor(x=820, y=1270, scale=1.3, flip=-1.0)
    a.walk_to(0.0, 600, 1.0)
    a.turn(1.05, 1.0)
    a.fist_pump(max(1.35, wt(3, 4) - 0.1))
    tb = wt(3, 4)
    def props3(im, t, p, tb=tb):
        hx, hy = rig.to_world(p, (300, 150))
        bulb(im, hx + 10, hy - 90 + math.sin(t * 4) * 6, pop_in(t - tb))
    sc.append(dict(loc="bed", actor=a, res=1.3, ev=[("ding", tb, 0.8)], front=props3,
                   cam=lambda t, D=D[3]: (1.02 + 0.06 * t / D, 0.5, 0.5, 0)))

    # 4 · cuenta con los dedos: uno, dos, tres... y cuatro (fuerza el cuarto dedo, que no existe)
    a = gestos.Actor(x=440, y=1840, scale=2.4)
    beats = [wt(4, 0), wt(4, 1), wt(4, 2)]
    a.count(beats[0] - 0.3, beats, "b", pos=(430, 395))
    t4 = wt(4, 4)
    a.to(t4 - 0.1, 0.15, "out", sq=0.94, body_dy=14, brow_a=-1, brow_b=-1, smile=-0.6, sweat=1.0)
    for k in range(10):
        a.to(t4 + k * 0.06, 0.06, "lin", b_x=430 + (6 if k % 2 else -6), b_rot=(-8 + (6 if k % 2 else -6)))
    sc.append(dict(loc="bed", actor=a, res=1.8, ev=[("stretch", t4, 0.8)],
                   cam=lambda t, t4=t4: (1.0, 0.5, 0.5, 6 if t > t4 else 0)))

    # 5 · "¿Cuatro? Tengo tres dedos." silencio, grillos, se mira la mano incrédulo
    a = gestos.Actor(x=440, y=1840, scale=2.4)
    a.key(0, **gestos._hand("b", 430, 395, rot=-8, f=gestos.OPEN, spread=0.9), sq=0.98, sweat=1.0, brow_a=-0.5, brow_b=1.0, smile=-0.2)
    a.confused_hand(0.15)
    a.to(wt(5, 1), 0.3, "back", **gestos._hand("b", 410, 420, rot=-60, f=gestos.OPEN, spread=1.2), htilt=0, hdx=0, brow_a=0.2, brow_b=0.2, smile=-0.5)
    sc.append(dict(loc="bed", actor=a, res=1.8, ev=[("crickets", 0.1, 0.9)], cam=lambda t: (1.0 + 0.03 * t, 0.5, 0.5, 0)))

    # 6 · agarra el café de la mesa de luz
    a = gestos.Actor(x=600, y=1270, scale=1.3, flip=-1.0)
    MUG = (300, 1125)
    a.key(0, **gestos._hand("b", 402, 638, f=gestos.MITT))
    base6 = dict(a.base)
    grab_layer = rig.to_layer(base6, MUG)
    a.to(0.2, 0.25, "inout", smile=0.9, brow_b=1.0)
    tg = wt(6, 1)
    a.grab(tg - 0.15, "b", grab_layer, carry=(430, 470))
    a.to(tg + 1.2, 0.35, "back", lean=-4, htilt=-6, smile=1.0)
    sc.append(dict(loc="bed", actor=a, res=1.3, mug=dict(start=MUG, grab_t=tg + 0.17), ev=[("pop", tg + 0.17, 0.6)],
                   cam=lambda t: (1.08, 0.3, 0.55, 0)))

    # 7 · "lo sostuve perfecto... tres segundos": los dedos desaparecen y el café se cae
    a = gestos.Actor(x=600, y=1270, scale=1.3, flip=-1.0)
    a.key(0, **gestos._hand("b", 430, 470, f=dict(f0=0.42, f1=0.42, f2=0.42), spread=1.35), smile=1.0, lean=-4, htilt=-6)
    d7 = bounds[7][1] - bounds[7][0]
    rel = (bounds[7][1] - bounds[7][0]) - PAUSA[7] + 0.15      # justo después de "segundos"
    a.to(rel, 0.12, "in", b_f0=0.0, b_f1=0.0, b_f2=0.0)
    a.to(rel + 0.05, 0.2, "out", smile=-0.3, brow_a=1.0, brow_b=1.0, sq=1.05)
    land = rel + 0.55
    a.to(land, 0.12, "out", sq=0.9, body_dy=12)
    a.to(land + 0.12, 0.3, "back", sq=1.0, body_dy=0, smile=-0.8)
    sc.append(dict(loc="bed", actor=a, res=1.3, mug=dict(hold=True, drop_t=rel, land_t=land),
                   ev=[("tick", 0.3, 0.6), ("splash", land, 1.0), ("scratch", land + 0.3, 0.7)],
                   cam=lambda t, land=land: (1.08 + (0.1 * min(1, (t - land) / 0.3) if t > land else 0), 0.3, 0.6, 10 if land < t < land + 0.25 else 0)))

    # 8 · se tapa la cara de vergüenza (charco en el piso)
    a = gestos.Actor(x=600, y=1270, scale=1.3, flip=-1.0)
    a.key(0, smile=-0.8, brow_a=1.0, brow_b=1.0)
    a.facepalm(wt(8, 1) - 0.25, "b")
    a.to(wt(8, 6) - 0.2, 0.5, "inout", blush=1.0)
    a.to(wt(8, 6), 0.6, "inout", hdy=10, sq=0.94)
    sc.append(dict(loc="bed", actor=a, res=1.3, puddle=True, ev=[],
                   cam=lambda t, D=D[8]: (1.1 + 0.08 * t / D, 0.45, 0.5, 0)))

    # 9 · sala del botón: entra caminando, lo ve, toma de sorpresa y entusiasmo
    a = gestos.Actor(x=-120, y=1290, scale=1.3)
    a.walk_to(0.0, 330, 1.5)
    tv = wt(9, 4)
    a.to(tv - 0.2, 0.2, "inout", htilt=-6)
    a.surprise(tv)
    a.rest_arms(tv + 0.8); a.fists(wt(9, 8) - 0.1, angry=False)
    sc.append(dict(loc="room", actor=a, res=1.3, button=dict(), ev=[("whoosh", 0.0, 0.5), ("rise", max(0, wt(9, 7) - 0.6), 0.6)],
                   cam=lambda t, tv=tv: (1.0 + (0.12 * min(1, (t - tv) / 0.6) if t > tv else 0), 0.55, 0.55, 0)))

    # 10 · "Obviamente lo toqué. Con el dedo. Con estilo." brazo de goma hasta el botón
    a = gestos.Actor(x=330, y=1290, scale=1.3)
    a.key(0, **gestos._hand("a", 232, 450, rot=-90, f=gestos.FIST), **gestos._hand("b", 368, 450, rot=90, f=gestos.FIST),
          brow_a=1.0, brow_b=1.0, smile=1.0)
    BTN = (760, FL_R - 395)
    tgt = rig.to_layer(a.base, BTN)
    t1 = wt(10, 3)                                   # "Con el dedo": prepara el dedo
    a.to(t1 - 0.2, 0.25, "back", **gestos._hand("b", 360, 470, rot=-20, f=gestos.POINT), **gestos._hand("a", 198, 638, f=gestos.MITT),
         brow_a=-0.4, brow_b=1.0, smile=0.9)
    t2 = wt(10, 6)                                   # "Con estilo": anticipación y estirón
    a.to(t2 - 0.35, 0.2, "out", body_dy=24, sq=0.9, lean=-8, **gestos._hand("b", 250, 520, f=gestos.POINT))
    press = t2 + 0.25
    a.to(t2 - 0.15, 0.4, "back", body_dy=0, sq=1.04, lean=8, **gestos._hand("b", tgt[0], tgt[1], rot=40, f=gestos.POINT))
    after = bounds[10][1] - bounds[10][0] - PAUSA[10] + 0.1
    a.hands_head(after + 0.1)
    sc.append(dict(loc="room", actor=a, res=1.3, button=dict(press=press, alarm=after), ev=[("stretch", t2 - 0.1, 1.0), ("slap", press, 0.5), ("alarm", after, 0.7)],
                   cam=lambda t, press=press, after=after: (1.0 + (0.08 if t > press else 0), 0.55, 0.55, (12 if t > after else 0))))

    # 11 · revelación: era el botón de suscribirse; te señala y se despide
    a = gestos.Actor(x=330, y=1290, scale=1.3)
    a.key(0, **gestos._hand("a", 182, 262, rot=-20, f=gestos.OPEN, spread=0.8), **gestos._hand("b", 418, 262, rot=20, f=gestos.OPEN, spread=0.8),
          brow_a=1.0, brow_b=1.0, sweat=1.0)
    tr = wt(11, 4)
    a.to(tr - 0.3, 0.3, "inout", sweat=0.0)
    a.palms(tr)
    a.to(tr, 0.3, "back", smile=1.0, brow_a=0.6, brow_b=0.6)
    tp = wt(11, 7)
    a.rest_arms(tp - 0.5, side="a")
    a.point(tp - 0.2, "b", (450, 545), rot=10)
    tm = wt(11, 12)
    a.to(tm - 0.15, 0.3, "back", **gestos._hand("b", 430, 400, rot=-15, f=gestos.OPEN, spread=0.9), brow_a=-0.3, brow_b=1.0)
    a.wave(bounds[11][1] - bounds[11][0] - 1.4, 1.0)
    sc.append(dict(loc="room", actor=a, res=1.3, button=dict(reveal=0.0, label_t=tr), ev=[("sparkle", tr, 0.8), ("bell", tr + 0.3, 0.6),
                   ("whoosh", tp - 0.2, 0.5), ("rimshot", bounds[11][1] - bounds[11][0] - 1.35, 0.6)],
                   cam=lambda t, tr=tr: (1.06 - 0.04 * min(1, t / 2), 0.5, 0.5, 0)))
    return sc

# ---------------------------------------------------------- pre-cálculo y render
G = {}
def prepare(folder, prueba=False):
    voice, bounds, words, lines = load_voice(folder)
    total = bounds[-1][1]
    nf = int(total * FPS)
    env = gestos.voice_envelope(voice, FPS, nf)
    scenes = build(bounds, words, lines)
    frames = []
    events = []
    for n, (s, (a0, z0)) in enumerate(zip(scenes, bounds)):
        f0, f1 = int(round(a0 * FPS)), int(round(z0 * FPS))
        poses = s["actor"].bake(f1 - f0, FPS, env[f0:f1])
        for i in range(f1 - f0): frames.append((n, (f0 + i) / FPS - a0, poses[i]))
        events += [(nm, a0 + t, g) for nm, t, g in s["ev"]]
        events += [(nm, a0 + t, 0.7) for nm, t in s["actor"].events]
        if n > 0 and s["loc"] != scenes[n - 1]["loc"]: events.append(("whoosh", a0 - 0.1, 0.8))
    G.update(scenes=scenes, frames=frames, bounds=bounds, CH=chunks(bounds, words, lines), total=total)
    s7 = scenes[7]; x0, _ = drop_point(s7, s7["mug"])
    G["splash_x"] = x0 + 40
    return voice, events, total, env

def drop_point(s, m):
    """Dónde estaba la taza al soltarla (igual en todos los procesos)."""
    n = G["scenes"].index(s)
    fi = int(round((G["bounds"][n][0] + m["drop_t"]) * FPS))
    p = G["frames"][fi][2]
    c, _ = rig.hand_pos(p, "b"); w = rig.to_world(p, c)
    return (w[0] + 6, w[1] + 4)

def mug_state(s, t, p):
    """Posición de la taza: en la mesa, en la mano o cayendo."""
    m = s["mug"]
    if "start" in m:
        if t < m["grab_t"]: return m["start"], 0.0, 1.0
        c, ang = rig.hand_pos(p, "b"); w = rig.to_world(p, c); return (w[0] + 6, w[1] + 4), 0.0, 1.0
    c, ang = rig.hand_pos(p, "b"); w = rig.to_world(p, c)
    if t < m["drop_t"]: return (w[0] + 6, w[1] + 4), 0.0, 1.0
    u = t - m["drop_t"]
    if t < m["land_t"]:
        x0, y0 = drop_point(s, m); fall = (m["land_t"] - m["drop_t"])
        y = y0 + (1480 - 20 - y0) * (u / fall) ** 2
        return (x0 + 30 * u, y), -220 * u, 1.0
    return None, 0, 0

def render_frame(i):
    n, t, p = G["frames"][i]
    s = G["scenes"][n]; L = LOC[s["loc"]]
    T = G["bounds"][n][0] + t
    im = L["bg"].copy()
    floor = L["floor"]
    if s.get("button") is not None:
        b = s["button"]
        pressed = 0.0
        if "press" in b: pressed = min(1, max(0, (t - b["press"]) / 0.08))
        reveal = "reveal" in b
        label = "SUSCRIBIRSE" if reveal and t >= b.get("label_t", 0) else "NO TOCAR"
        if reveal: im.alpha_composite(E.light_rays(T, (255, 240, 200), 40, 760, floor - 395))
        E.pedestal(im, 760, floor, T, pressed=1.0 if reveal else pressed, label=label)
    if s.get("puddle"): E.splash(im, G["splash_x"], 1475, 1.0)
    # sombra de contacto + pato
    hgt = max(0.0, (s["actor"].base["y"] - p["y"]))
    if s["res"] < 1.6: rig.shadow(im, p["x"], floor, 120 * p["scale"], 85, hgt)
    if "mug" in s and "drop_t" in s["mug"] and t >= s["mug"].get("land_t", 1e9):
        E.splash(im, G["splash_x"], 1475, min(1, (t - s["mug"]["land_t"]) / 0.45))
    lay = rig.draw(p, 1, res=s["res"])
    rig.paste(im, lay, p["x"], p["y"], p["scale"], flip=p["flip"])
    if "mug" in s:
        pos, rot, _ = mug_state(s, t, p)
        if pos: E.mug(im, pos[0], pos[1], rot=rot)
    if s.get("front"): s["front"](im, t, p)
    im.alpha_composite(L["light"])
    if L.get("front") is not None and s["res"] < 1.6: im.alpha_composite(L["front"])
    if s.get("button") and "alarm" in s["button"] and t > s["button"]["alarm"]:
        a = int(70 + 60 * math.sin((t - s["button"]["alarm"]) * 18))
        im.alpha_composite(Image.new("RGBA", (W, H), (255, 30, 30, max(0, a))))
    im.alpha_composite(LOC["vig"])
    z, cx, cy, sh = s["cam"](t)
    im = camera(im, z, cx, cy, sh, T)
    if n > 0 and t < 0.07 and s["loc"] != G["scenes"][n - 1]["loc"]:
        im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 140)))
    if n == len(G["scenes"]) - 1:                       # cierre: invitación a suscribirse
        D = G["bounds"][n][1] - G["bounds"][n][0]
        big_text(im, "SUSCRIBITE", 330, 150, YEL, pop_in(t - (D - 1.5)))
        big_text(im, "PARA MÁS PATO CLIP", 470, 70, WHITE, pop_in(t - (D - 1.3)), 8)
    draw_sub(im, T, G["CH"])
    ImageDraw.Draw(im).text((40, 60), "MODO CLIP", font=E.F(52), fill=CYAN, stroke_width=5, stroke_fill=BLACK)
    return im.convert("RGB").tobytes()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder"); ap.add_argument("--out", default=None)
    ap.add_argument("--muestras", action="store_true", help="solo hoja de contacto (un cuadro por escena)")
    a = ap.parse_args()
    t0 = time.time()
    voice, events, total, env = prepare(a.folder)
    print(f"escenas {len(G['scenes'])}, duración {total:.1f} s, cuadros {len(G['frames'])}", flush=True)
    if a.muestras:
        idx = []
        for n, (b0, b1) in enumerate(G["bounds"]):
            for u in (0.3, 0.75):
                idx.append(int((b0 + (b1 - b0) * u) * FPS))
        with Pool(4) as pool: imgs = pool.map(render_frame, idx)
        sheet = Image.new("RGB", (6 * 270, 4 * 480))
        for k, raw in enumerate(imgs):
            sheet.paste(Image.frombytes("RGB", (W, H), raw).resize((270, 480)), ((k % 6) * 270, (k // 6) * 480))
        out = a.out or f"{a.folder}/hoja.png"; sheet.save(out); print("ok", out); return
    out = a.out or f"{a.folder}/pato_dedos.mp4"
    vid = out.replace(".mp4", "_v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, raw in enumerate(pool.imap(render_frame, range(len(G["frames"])), chunksize=8)):
            ff.stdin.write(raw)
            if k % 300 == 0: print("cuadro", k, round(time.time() - t0), "s", flush=True)
    ff.stdin.close(); ff.wait()
    # audio: voz + efectos + música (con ducking y silencios en el giro)
    quiet = [G["bounds"][n] for n in QUIET]
    fx = sonido.sfx_track(events, total)
    mus = sonido.music_track(total, silences=quiet, voice_env=env)
    mix = fx * 0.55 + mus * 0.32
    mix = mix / max(1e-6, np.abs(mix).max()) * 0.6
    wav = out.replace(".mp4", "_fx.wav")
    with wave.open(wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sonido.SR); f.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", voice, "-i", wav, "-filter_complex",
                    "[1:a]aresample=48000,volume=1.0[v];[2:a]aresample=48000,volume=0.55[s];[v][s]amix=inputs=2:duration=longest:normalize=0,"
                    "loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-ar", "48000", "-shortest", out], check=True)
    print("ok", out, round(total, 1), "s, render", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()
