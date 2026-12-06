"""Biblioteca de animación de Pato Clip: claves con easing + gestos reutilizables + movimiento secundario.

Uso:
    from gestos import Actor
    a = Actor(x=540, y=1500, scale=1.2)
    a.point(1.0, "b", (480, 455))        # señalar
    a.count(3.0, [3.2, 3.6, 4.0])        # contar 1, 2, 3
    poses = a.bake(n_frames, fps, voz_env)  # lista de diccionarios de pose (rápido, sin dibujar)
    capa = rig.draw(poses[i])            # dibujar un fotograma

Todo gesto entra con anticipación, llega con overshoot (ease "back") y se asienta;
los holds nunca quedan congelados porque se suman respiración, panza con resorte, cabeza con
retardo y micro movimiento de manos.
"""
import math
import rig

# ------------------------------------------------------------------ easing
def _smooth(u): return u * u * (3 - 2 * u)
def _out(u): return 1 - (1 - u) ** 3
def _in(u): return u ** 3
def _back(u, s=1.9):
    u -= 1; return u * u * ((s + 1) * u + s) + 1
def _elastic(u):
    if u <= 0 or u >= 1: return u
    return 2 ** (-9 * u) * math.sin((u - 0.075) * (2 * math.pi) / 0.3) + 1
EASE = {"lin": lambda u: u, "inout": _smooth, "out": _out, "in": _in, "back": _back,
        "elastic": _elastic, "hold": lambda u: 0.0 if u < 1 else 1.0}

ROOT = dict(x=540.0, y=1500.0, scale=1.0, flip=1.0, rot=0.0, walk=0.0, talk=1.0)

# posiciones de mano útiles (coordenadas de la capa, cadera en 300,620)
REST_A, REST_B = (198, 638), (402, 638)
OPEN = dict(f0=1, f1=1, f2=1)
MITT = dict(f0=0, f1=0, f2=0)
FIST = dict(f0=0.08, f1=0.08, f2=0.08)
POINT = dict(f0=0.05, f1=1, f2=0.05)

def _hand(tag, x=None, y=None, rot=None, f=None, spread=None, bend=None):
    d = {}
    if x is not None: d[tag + "_x"] = x
    if y is not None: d[tag + "_y"] = y
    if rot is not None: d[tag + "_rot"] = rot
    if spread is not None: d[tag + "_spread"] = spread
    if bend is not None: d[tag + "_bend"] = bend
    if f is not None:
        for k, v in f.items(): d[f"{tag}_{k}"] = v
    return d

class Actor:
    def __init__(self, **root):
        self.keys = {}
        self.base = dict(rig.REST); self.base.update(ROOT); self.base.update(root)
        self.events = []      # (nombre_sfx, t) que los gestos piden (whoosh, pop, ...)

    # ------------------------------------------------------------- claves
    def key(self, t, ease="inout", **kv):
        for k, v in kv.items():
            self.keys.setdefault(k, []).append((t, v, ease))
        return self

    def value(self, k, t):
        ks = self.keys.get(k)
        if not ks: return self.base[k]
        ks = sorted(ks, key=lambda z: z[0])
        if t <= ks[0][0]:
            # antes de la primera clave: valor base (si la clave es de un gesto) -> interpola desde base
            return self.base[k] if t < ks[0][0] - 1e-9 and False else (ks[0][1] if t >= ks[0][0] else self.base[k])
        for (t0, v0, _), (t1, v1, e1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                return v0 + (v1 - v0) * EASE[e1](u)
        return ks[-1][1]

    def first(self, k, t, dur=0.0):
        """Asegura que el parámetro tenga clave de partida en t (su valor actual)."""
        self.key(t, "inout", **{k: self.value(k, t)})

    def to(self, t0, dur, ease="inout", **kv):
        """Transición desde el valor actual en t0 hasta kv en t0+dur."""
        for k in kv: self.first(k, t0)
        self.key(t0 + dur, ease, **kv)
        return t0 + dur

    # ------------------------------------------------------------- gestos
    def rest_arms(self, t0, dur=0.35, side="ab"):
        kv = {}
        if "a" in side: kv.update(_hand("a", *REST_A, rot=0, f=MITT, spread=1, bend=1))
        if "b" in side: kv.update(_hand("b", *REST_B, rot=0, f=MITT, spread=1, bend=1))
        return self.to(t0, dur, "inout", **kv)

    def neutral_face(self, t0, dur=0.3):
        return self.to(t0, dur, brow_a=0.2, brow_b=0.2, smile=0.6, blush=0.0, sweat=0.0, htilt=0.0, hdy=0.0, lean=0.0)

    def point(self, t0, side="b", target=(480, 455), rot=0.0, sfx=True, cocky=True):
        """Señalar con el índice: anticipación (mano atrás, puño) + golpe con overshoot."""
        tg = side
        back = (330 if tg == "b" else 270, 520)
        self.to(t0, 0.14, "out", **_hand(tg, *back, f=FIST), lean=(-4 if tg == "b" else 4))
        self.to(t0 + 0.14, 0.24, "back", **_hand(tg, *target, rot=rot, f=POINT), lean=(3 if tg == "b" else -3))
        if cocky:
            self.to(t0 + 0.1, 0.3, "back", **{("brow_b" if tg == "b" else "brow_a"): 1.0}, smile=0.9, htilt=(5 if tg == "b" else -5))
        if sfx: self.events.append(("whoosh", t0 + 0.08))
        return t0 + 0.38

    def count(self, t0, beats, side="b", pos=(418, 405)):
        """Contar con los dedos: levanta la mano y suma un dedo en cada beat (tiempos absolutos)."""
        tg = side
        self.to(t0, 0.25, "back", **_hand(tg, *pos, rot=-8, f=FIST, spread=0.9, bend=1))
        order = ["f1", "f0", "f2"]
        for n, bt in enumerate(beats[:3]):
            self.to(bt - 0.04, 0.16, "back", **{f"{tg}_{order[n]}": 1.0}, **{tg + "_y": pos[1] - 6 * (n + 1)})
            self.to(bt - 0.04, 0.16, "back", hdy=-6.0)
            self.to(bt + 0.12, 0.2, "inout", hdy=0.0)
            self.events.append(("pop", bt))
        return beats[-1] + 0.2

    def confused_hand(self, t0, side="b"):
        """Mira la mano incrédulo: la acerca a la cara, inclina la cabeza, una ceja arriba."""
        tg = side
        self.to(t0, 0.45, "inout", **_hand(tg, 425, 385, rot=-30, f=OPEN, spread=1.1, bend=1))
        self.to(t0, 0.5, "inout", htilt=12.0, lean=4.0, brow_a=-0.4, brow_b=1.0, smile=0.0, hdx=10.0)
        return t0 + 0.5

    def palms(self, t0, dur=0.3, wide=1.0):
        """Mostrar las palmas (abrir los brazos)."""
        self.to(t0, dur, "back", **_hand("a", 300 - 140 * wide, 520, rot=-70, f=OPEN, spread=1.15),
                **_hand("b", 300 + 140 * wide, 520, rot=70, f=OPEN, spread=1.15), brow_a=1.0, brow_b=1.0, hdy=-8.0)
        return t0 + dur

    def shrug(self, t0):
        self.palms(t0, 0.28, 0.85)
        self.to(t0, 0.28, "back", hdy=-14.0, htilt=-6.0, smile=0.2)
        self.to(t0 + 0.6, 0.3, "inout", hdy=0.0)
        return t0 + 0.9

    def facepalm(self, t0, side="b"):
        """Taparse la cara: anticipación hacia atrás y palmada con impacto."""
        tg = side
        self.to(t0, 0.16, "out", lean=-6.0, htilt=-6.0, **_hand(tg, 430, 380, f=OPEN, spread=0.6))
        self.to(t0 + 0.16, 0.14, "in", **_hand(tg, 322, 262, rot=-25, f=OPEN, spread=0.5),
                lean=5.0, htilt=10.0, sq=0.95, smile=-0.6, brow_a=-0.2, brow_b=-0.2)
        self.to(t0 + 0.30, 0.25, "back", sq=1.0)
        self.events.append(("slap", t0 + 0.29))
        return t0 + 0.55

    def hands_head(self, t0):
        """Manos a la cabeza (pánico)."""
        self.to(t0, 0.22, "back", **_hand("a", 182, 262, rot=-20, f=OPEN, spread=0.8, bend=1),
                **_hand("b", 418, 262, rot=20, f=OPEN, spread=0.8, bend=1),
                brow_a=1.0, brow_b=1.0, mouth=0.0, sweat=1.0, hsq=1.07, sq=1.04)
        self.to(t0 + 0.22, 0.3, "inout", hsq=1.0, sq=1.0)
        return t0 + 0.5

    def fists(self, t0, angry=True):
        """Cerrar los puños (bronca o entusiasmo)."""
        self.to(t0, 0.12, "out", body_dy=18.0, sq=0.93)
        self.to(t0, 0.25, "back", **_hand("a", 232, 450, rot=-90, f=FIST, bend=1),
                **_hand("b", 368, 450, rot=90, f=FIST, bend=1),
                brow_a=-1.0 if angry else 1.0, brow_b=-1.0 if angry else 1.0, smile=-0.8 if angry else 1.0)
        self.to(t0 + 0.25, 0.3, "back", body_dy=0.0, sq=1.0)
        return t0 + 0.55

    def fist_pump(self, t0, side="b"):
        tg = side
        self.to(t0, 0.12, "out", **_hand(tg, 380, 520, f=FIST), body_dy=20.0, sq=0.92)
        self.to(t0 + 0.12, 0.22, "back", **_hand(tg, 420, 300, rot=-10, f=FIST, bend=1), body_dy=-6.0, sq=1.08,
                smile=1.0, brow_a=1.0, brow_b=1.0)
        self.to(t0 + 0.34, 0.3, "inout", body_dy=0.0, sq=1.0)
        self.events.append(("whoosh", t0 + 0.1))
        return t0 + 0.64

    def grab(self, t0, side, target, carry=None):
        """Agarrar: estira la mano abierta, cierra los dedos alrededor del objeto (curvados)."""
        tg = side
        self.to(t0, 0.3, "inout", **_hand(tg, *target, rot=0, f=OPEN, spread=1.2))
        self.to(t0 + 0.3, 0.14, "back", **_hand(tg, f=dict(f0=0.42, f1=0.42, f2=0.42), spread=1.35))
        if carry:
            self.to(t0 + 0.5, 0.4, "back", **_hand(tg, *carry))
        return t0 + 0.9

    def surprise(self, t0, hands=True):
        """Toma cómica de sorpresa: squash (anticipación), stretch (salto corto), asentar."""
        self.to(t0, 0.1, "out", body_dy=26.0, sq=0.86, hsq=0.94)
        self.to(t0 + 0.1, 0.16, "out", body_dy=-30.0, sq=1.16, hsq=1.12, brow_a=1.0, brow_b=1.0, mouth=0.0)
        if hands:
            self.palms(t0 + 0.1, 0.18, 0.9)
        self.to(t0 + 0.26, 0.4, "back", body_dy=0.0, sq=1.0, hsq=1.0)
        self.events.append(("boing", t0 + 0.08))
        return t0 + 0.66

    def embarrassed(self, t0):
        self.to(t0, 0.5, "inout", blush=1.0, htilt=12.0, lean=-3.0, sq=0.95, smile=-0.15, brow_a=0.7, brow_b=0.7,
                **_hand("a", 268, 590, rot=40, f=dict(f0=0.6, f1=0.7, f2=0.6), spread=0.6, bend=1),
                **_hand("b", 332, 590, rot=-40, f=dict(f0=0.6, f1=0.7, f2=0.6), spread=0.6, bend=1))
        return t0 + 0.5

    def wave(self, t0, dur=1.2, side="b"):
        tg = side
        self.to(t0, 0.25, "back", **_hand(tg, 450, 340, rot=-20, f=OPEN, spread=1.1, bend=1), smile=1.0)
        n = int(dur / 0.25)
        for k in range(n):
            self.to(t0 + 0.25 + k * 0.25, 0.25, "inout", **{tg + "_rot": 25 if k % 2 == 0 else -25})
        return t0 + 0.25 + n * 0.25

    def beat(self, t0, side="b", strength=1.0):
        """Gesto de diálogo sobre una palabra acentuada (no al azar): mano abierta corta + cabeza."""
        tg = side
        sx = 1 if tg == "b" else -1
        self.to(t0 - 0.12, 0.12, "out", **_hand(tg, 300 + sx * 120, 520, rot=sx * 60, f=OPEN, spread=1.0), hdy=4.0)
        self.to(t0, 0.18, "back", **_hand(tg, 300 + sx * 135 * strength, 505, rot=sx * 75), hdy=-6.0 * strength,
                htilt=sx * 4.0 * strength)
        self.to(t0 + 0.3, 0.3, "inout", hdy=0.0, htilt=0.0)
        return t0 + 0.6

    def turn(self, t0, to=-1.0, dur=0.2):
        """Giro 2D: la capa se espeja pasando por canto, con un pequeño squash."""
        self.to(t0, dur, "inout", flip=to)
        self.to(t0, dur / 2, "out", sq=0.94)
        self.to(t0 + dur / 2, dur / 2, "back", sq=1.0)
        self.events.append(("whoosh", t0))
        return t0 + dur

    def jump(self, t0, height=260.0, x1=None, air=0.55):
        """Salto completo: anticipación (agacharse), despegue estirado, vuelo, aterrizaje con squash."""
        y0 = self.value("y", t0); xs = self.value("x", t0)
        self.to(t0, 0.16, "out", body_dy=48.0, sq=0.84)
        self.to(t0 + 0.16, 0.08, "out", body_dy=-10.0, sq=1.18)
        self.to(t0 + 0.16, air / 2, "out", y=y0 - height)
        self.key(t0 + 0.16 + air, "in", y=y0)
        if x1 is not None:
            self.to(t0 + 0.16, air, "inout", x=x1)
        self.to(t0 + 0.24, air - 0.1, "inout", sq=1.05, body_dy=0.0)
        self.to(t0 + 0.16 + air, 0.07, "out", sq=0.8, body_dy=36.0)
        self.to(t0 + 0.23 + air, 0.34, "back", sq=1.0, body_dy=0.0)
        self.events += [("whoosh", t0 + 0.14), ("thud", t0 + 0.16 + air)]
        return t0 + 0.6 + air

    def walk_to(self, t0, x1, dur):
        self.to(t0, 0.15, "inout", walk=1.0)
        self.to(t0, dur, "inout", x=x1)
        self.to(t0 + dur - 0.15, 0.15, "inout", walk=0.0)
        return t0 + dur

    # --------------------------------------------------------- horneado
    def bake(self, nframes, fps=30, voice=None, talk_mask=None):
        """Calcula la pose final de cada fotograma: claves + respiración + resortes + caminata + lip sync.
        voice: lista con la envolvente (0..1) de la voz por fotograma. talk_mask(t) -> bool."""
        dt = 1 / fps
        names = list(self.base)
        out = []
        bel, belv = 0.0, 0.0
        hlag, hlagv = 0.0, 0.0
        prev_y = prev_vy = None; prev_x = None; prev_lean = 0.0
        phase = 0.0; mouth = 0.0
        for i in range(nframes):
            t = i * dt
            p = {k: self.value(k, t) for k in names}
            # caminata procedural
            w = p["walk"]
            if prev_x is not None:
                phase += abs(p["x"] - prev_x) / (p["scale"] * 58.0)
            if w > 0.01:
                s, c = math.sin(phase), math.cos(phase)
                p["fa_x"] += -42 * s * w; p["fb_x"] += 42 * s * w
                p["fa_y"] -= 34 * max(0.0, c) * w; p["fb_y"] -= 34 * max(0.0, -c) * w
                p["body_dy"] += -10 * abs(c) * w + 6 * w
                if p["a_f1"] < 0.5 and p["a_y"] > 560: p["a_x"] += 36 * s * w; p["a_y"] -= 10 * abs(s) * w
                if p["b_f1"] < 0.5 and p["b_y"] > 560: p["b_x"] -= 36 * s * w; p["b_y"] -= 10 * abs(s) * w
                p["lean"] += 4 * w * (1 if p["flip"] > 0 else -1)
                p["htilt"] += 2.5 * math.sin(phase * 2) * w
            # respiración
            br = math.sin(2 * math.pi * t / 3.1)
            p["sq"] *= 1 + 0.013 * br
            p["hdy"] += -2.0 * br
            # micro movimiento de manos (nunca congelado)
            for tag, ph in (("a", 0.0), ("b", 1.7)):
                p[tag + "_x"] += 2.2 * math.sin(t * 1.9 + ph)
                p[tag + "_y"] += 2.6 * math.sin(t * 2.3 + ph * 1.3)
            # panza: resorte excitado por aceleración vertical y por el squash
            ytot = p["y"] + p["body_dy"] * p["scale"]
            if prev_y is not None:
                vy = (ytot - prev_y) / dt
                ay = 0.0 if prev_vy is None else (vy - prev_vy) / dt
                prev_vy = vy
            else:
                ay = 0.0
            prev_y = ytot
            force = max(-2.5, min(2.5, ay / 2500.0)) + (1 - p["sq"]) * 6
            belv += (-90 * bel - 7 * belv + force * 60) * dt
            bel += belv * dt
            p["belly"] += max(-0.9, min(1.2, bel)) + 0.12 * (1 + br) / 2
            # cabeza con retardo (secundario) frente a giros del cuerpo y desplazamientos
            vx = 0.0 if prev_x is None else (p["x"] - prev_x) / dt
            dlean = (p["lean"] - prev_lean) / dt
            target = -vx * 0.012 - dlean * 0.05
            hlagv += (-60 * (hlag - target) - 9 * hlagv) * dt
            hlag += hlagv * dt
            p["htilt"] += max(-14, min(14, hlag))
            prev_x = p["x"]; prev_lean = p["lean"]
            # lip sync con la envolvente de la voz (ataque rápido, caída suave)
            if voice is not None and i < len(voice) and p["talk"] > 0.5 and (talk_mask is None or talk_mask(t)):
                tgt = voice[i]
                mouth = tgt if tgt > mouth else mouth * 0.55 + tgt * 0.45
                p["mouth"] = max(p["mouth"], min(1.0, mouth))
                p["hdy"] += -5 * mouth
            out.append(p)
        return out

def voice_envelope(wav_path, fps, nframes):
    """Envolvente 0..1 de la voz por fotograma (RMS con compuerta), para el pico."""
    import wave, numpy as np
    with wave.open(wav_path) as f:
        sr = f.getframerate(); n = f.getnframes(); ch = f.getnchannels()
        x = np.frombuffer(f.readframes(n), np.int16).astype(np.float32)
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    hop = sr / fps; env = []
    for i in range(nframes):
        a = int(i * hop); seg = x[a:a + int(hop)]
        env.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
    env = np.array(env); ref = np.percentile(env[env > 0], 95) if (env > 0).any() else 1
    env = np.clip((env / ref - 0.12) / 0.75, 0, 1)
    return list(env)
