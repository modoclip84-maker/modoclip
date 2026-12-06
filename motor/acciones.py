"""Movimiento reutilizable de Pato Clip (mirar, alcanzar, agarrar, sostener, temblar, sujetar).

Todo trabaja en coordenadas de la capa del pato (600x900, cadera en 300,620) y devuelve valores
que se pasan a duck_layer(..., rig=...). Este modulo resuelve el COMO (trayectoria de la mano,
contacto de los dedos, el objeto pegado a la mano); la escena decide el QUE y el CUANDO
(que mano, a que velocidad, cuanto duda, cuando mira, cuanto tiembla).

Ejemplo minimo (la misma receta sirve para cualquier objeto):
    g = Agarre("der", objeto=(440, 548), inicio=1.4, alcance=0.5, duda=0.3,
               toma=(-40, 0), ang=0.0, ancho=62, levantar_en=2.1, destino=(400, 450))
    e = g.estado(t)
    rig = {"brazos": {"der": g.brazo(e)}, "objetos": [lambda d: vaso(d, *e["objeto"], 0.9)]}
"""
import math
from anim import ease, lerp, ik2, hombros, reposo_manos

REPOSO = reposo_manos()                          # manos en la pose "stand" (segun el cuerpo)
CARA = (300, 300)                                   # centro de la cabeza en la capa


def tramo(t, t0, dur):
    """0 antes de t0, 1 despues de t0+dur, curva suave en el medio."""
    return ease((t - t0) / dur) if dur > 0 else float(t >= t0)


def _mix(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return lerp(a, b, k)


def claves(t, keys):
    """Interpola una lista de claves [(tiempo, valor), ...] con curvas suaves. Valor: numero o tupla.
    Es la herramienta de actuacion: cada escena escribe sus claves (mirada, inclinacion, cejas...)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return _mix(v0, v1, tramo(t, t0, t1 - t0))
    return keys[-1][1]


def mirar_a(p, fuerza=1.0):
    """Vector `mirar` del rig para que la cara apunte al punto p (coordenadas de la capa)."""
    dx, dy = (p[0] - CARA[0]) / 220, (p[1] - CARA[1]) / 260
    k = max(1.0, math.hypot(dx, dy))
    return (fuerza * dx / k, fuerza * dy / k)


def temblor(t, amp, f=9.0, seed=0.0):
    """Desplazamiento (dx, dy) de un temblor nervioso de amplitud amp px (dos frecuencias, no periodico)."""
    if amp <= 0:
        return (0.0, 0.0)
    w = 2 * math.pi * f
    return (amp * (0.7 * math.sin(w * t + seed) + 0.3 * math.sin(1.47 * w * t + 2.1 + seed)),
            amp * 0.45 * (0.6 * math.sin(1.21 * w * t + 0.7 + seed) + 0.4 * math.sin(1.83 * w * t + seed)))


def boca(t, palabras, desde=0.0, abierta=0.75):
    """Apertura del pico sincronizada con los tiempos por palabra (palabras.json): [[ini, fin], ...]."""
    if not palabras:
        return 0.0
    for a, b in palabras:
        a, b = a + desde, b + desde
        if a <= t <= b:
            u = (t - a) / max(0.05, b - a)
            return abierta * (0.55 + 0.45 * abs(math.sin(u * math.pi * max(1, round((b - a) / 0.13)))))
    return 0.0


def muneca(mano, lado, lean=0.0, bob=0.0, atras=50):
    """Punto de la muneca del brazo `lado` cuya mano esta en `mano` (para sujetarla con la otra mano)."""
    e, h = ik2(hombros(lean, bob)[lado], mano, lado=-1 if lado == "izq" else 1)
    L = math.hypot(e[0] - h[0], e[1] - h[1]) or 1
    return (h[0] + (e[0] - h[0]) * atras / L, h[1] + (e[1] - h[1]) * atras / L)


class Agarre:
    """Alcanzar -> (dudar) -> contacto -> cerrar los dedos -> (levantar) -> sostener.

    mano: "izq" | "der" (lado de la PANTALLA).
    objeto: (x, y) o funcion t -> (x, y) (objetivos que se mueven, por ejemplo una muneca).
    inicio, alcance: cuando empieza a estirar el brazo y cuanto tarda (velocidad).
    duda: segundos que la mano se frena cerca del objeto antes de tocarlo (0 = sin duda).
    cierre: segundos que tardan los dedos en cerrarse desde el contacto.
    toma: posicion de la palma relativa al centro del objeto; ang: direccion de los dedos (rad);
    ancho: largo de los dedos cerrados (lo que abarcan).
    levantar_en, levantar, destino: cuando se lleva el objeto, cuanto tarda y adonde va la mano.
    soltar_objeto=False: el objeto queda pegado a la mano desde el contacto (lo agarrado viaja con ella).
    """

    def __init__(self, mano, objeto, inicio, alcance=0.5, duda=0.0, cierre=0.12, toma=(0, 0), ang=0.0,
                 ancho=40, levantar_en=None, levantar=0.5, destino=None, reposo=None, arco=28, anticipa=10):
        self.mano, self.obj, self.t0, self.dur, self.duda = mano, objeto, inicio, alcance, duda
        self.cierre, self.toma, self.ang, self.ancho = cierre, toma, ang, ancho
        self.t_lev, self.d_lev, self.dest = levantar_en, levantar, destino
        self.reposo = reposo or REPOSO[mano]
        self.arco, self.anticipa = arco, anticipa
        self.contacto = inicio + alcance + duda

    def _obj(self, t):
        return self.obj(t) if callable(self.obj) else self.obj

    def estado(self, t, extra=(0.0, 0.0)):
        """Estado en el tiempo t. extra: desplazamiento sumado a la mano (temblor, sacudidas):
        si el objeto ya esta tomado, lo sigue. Devuelve mano, ang, grip, ancho, objeto, tomado, peso."""
        o = self._obj(min(t, self.contacto))
        meta = (o[0] + self.toma[0], o[1] + self.toma[1])
        if t < self.contacto:
            # alcance: anticipacion hacia atras, arco hacia arriba, frenada (duda) al 80 %
            if self.duda > 0:
                a1 = tramo(t, self.t0, self.dur * 0.8)
                k = 0.8 * a1 + 0.2 * tramo(t, self.t0 + self.dur * 0.8 + self.duda, self.dur * 0.2)
                k -= 0.04 * math.sin(math.pi * min(1, max(0, (t - self.t0 - self.dur * 0.8) / self.duda)))
            else:
                k = tramo(t, self.t0, self.dur)
            back = self.anticipa * math.sin(math.pi * min(1, max(0, (t - self.t0 + 0.12) / 0.24))) * (t < self.t0 + 0.12)
            dx = self.reposo[0] - meta[0]
            p = (lerp(self.reposo[0], meta[0], k) + back * (1 if dx > 0 else -1),
                 lerp(self.reposo[1], meta[1], k) - self.arco * math.sin(math.pi * k))
            ab = tramo(t, self.t0 - 0.05, self.dur * 0.5)                  # puño (mano redonda) -> abierta
            ang = lerp(math.pi / 2, self.ang, tramo(t, self.t0, self.dur * 0.7))
            return dict(mano=p, ang=ang, grip=1 - ab, ancho=4, objeto=o, tomado=False, peso=0.0)
        grip = tramo(t, self.contacto, self.cierre)
        p = meta
        peso = 0.0
        if self.t_lev is not None and self.dest is not None:
            k = tramo(t, self.t_lev, self.d_lev)
            p = (lerp(meta[0], self.dest[0], k), lerp(meta[1], self.dest[1], k))
            peso = math.sin(math.pi * min(1, max(0, (t - self.t_lev) / (self.d_lev * 1.4)))) if t > self.t_lev else 0.0
        if callable(self.obj) and (self.t_lev is None):     # agarre de algo que se mueve: la mano lo sigue
            o = self._obj(t); p = (o[0] + self.toma[0], o[1] + self.toma[1])
        p = (p[0] + extra[0], p[1] + extra[1])
        obj = (p[0] - self.toma[0], p[1] - self.toma[1]) if not callable(self.obj) else self._obj(t)
        return dict(mano=p, ang=self.ang, grip=grip, ancho=self.ancho, objeto=obj, tomado=True, peso=peso)

    @staticmethod
    def brazo(e):
        """Entrada del rig (duck_layer rig["brazos"][lado]) a partir de un estado."""
        return {"mano": e["mano"], "ang": e["ang"], "grip": e["grip"], "ancho": e["ancho"]}


# ------------------------------------------------------------------ gestos de manos
# Curvatura por dedo: (pulgar, indice, medio, menique); 0 = estirado, 1 = doblado en la palma.
GESTOS = {
    "abierta": (0.0, 0.0, 0.0, 0.0),   # mostrar la palma, "pará", explicar
    "relajada": (0.35, 0.3, 0.35, 0.45),
    "puno": (1.0, 1.0, 1.0, 1.0),
    "senalar": (0.9, 0.0, 1.0, 1.0),
    "pulgar": (0.0, 1.0, 1.0, 1.0),    # pulgar arriba: usar ang 0 o pi (dedos horizontales)
    "uno": (1.0, 0.0, 1.0, 1.0),
    "dos": (1.0, 0.0, 0.0, 1.0),
    "tres": (1.0, 0.0, 0.0, 0.0),
    "garra": (0.5, 0.55, 0.55, 0.6),   # frustracion / tension
}


def gesto(t, keys):
    """Curvaturas de los dedos en el tiempo t a partir de claves [(tiempo, "gesto" o tupla), ...].
    Entre gestos cada dedo se mueve por su cuenta (no hay saltos). Devuelve la tupla para rig brazos[...]["dedos"]."""
    return claves(t, [(tk, GESTOS[g] if isinstance(g, str) else g) for tk, g in keys])


# ------------------------------------------------------------------ resortes (follow through / overlap)
class Resorte:
    """Oscilador amortiguado que persigue un objetivo: lo que cuelga o rebota llega tarde y se pasa (copete,
    panza, cola de un objeto). objetivo: funcion t -> valor. frec (Hz) y amort (0..1, 1 = sin rebote).
    Se integra con paso fijo desde t=0 (determinista: el mismo t da siempre el mismo valor, en cualquier orden)."""

    def __init__(self, objetivo, frec=2.5, amort=0.25, dt=1 / 240):
        self.obj, self.w, self.z, self.dt = objetivo, 2 * math.pi * frec, amort, dt
        self._t, self._x, self._v = 0.0, objetivo(0.0), 0.0

    def __call__(self, t):
        if t < self._t:
            self._t, self._x, self._v = 0.0, self.obj(0.0), 0.0
        while self._t + self.dt <= t:
            a = self.w * self.w * (self.obj(self._t) - self._x) - 2 * self.z * self.w * self._v
            self._v += a * self.dt; self._x += self._v * self.dt; self._t += self.dt
        return self._x

    def atraso(self, t):
        """Cuanto se queda atras (valor del resorte menos el objetivo): sirve como angulo de inercia."""
        return self(t) - self.obj(t)


# ------------------------------------------------------------------ salto con anticipacion y aterrizaje
class Salto:
    """Anticipacion (se agacha y se aplasta) -> impulso (se estira) -> vuelo (arco) -> aterrizaje (se aplasta)
    -> asentarse (rebote chico). La escena decide cuando, que tan alto y cuanto dura el vuelo.
    estado(t) devuelve: alto (px de pantalla hacia arriba), baja, squash, recoger, en_aire."""

    def __init__(self, inicio, alto=220, vuelo=0.55, prepara=0.22, asienta=0.45, fuerza=1.0):
        self.t0, self.alto, self.vuelo, self.prep, self.asienta, self.k = inicio, alto, vuelo, prepara, asienta, fuerza
        self.despega = inicio + prepara
        self.aterriza = self.despega + vuelo

    def estado(self, t):
        k = self.k
        if t < self.t0 or t > self.aterriza + self.asienta:
            return dict(alto=0.0, baja=0.0, squash=0.0, recoger=0.0, en_aire=False)
        if t < self.despega:                                     # anticipacion: baja con ease in
            u = (t - self.t0) / self.prep
            e = math.sin(u * math.pi / 2) ** 2
            return dict(alto=0.0, baja=46 * k * e, squash=-0.12 * k * e, recoger=0.0, en_aire=False)
        if t < self.aterriza:                                    # vuelo: parabola; se estira al salir y al caer
            u = (t - self.despega) / self.vuelo
            h = 4 * u * (1 - u)
            st = 0.12 * k * (max(0.0, 1 - u / 0.35) ** 2) + 0.07 * k * (max(0.0, (u - 0.75) / 0.25) ** 2)
            rec = 34 * k * math.sin(math.pi * min(1.0, u * 1.15))
            return dict(alto=self.alto * h, baja=0.0, squash=st, recoger=rec, en_aire=True)
        u = (t - self.aterriza) / self.asienta                  # aterrizaje: aplasta y rebota amortiguado
        osc = math.exp(-5.5 * u) * math.cos(u * 2.6 * math.pi)
        return dict(alto=0.0, baja=40 * k * max(0.0, osc), squash=-0.13 * k * osc, recoger=0.0, en_aire=False)


# ------------------------------------------------------------------ emociones de cuerpo completo
# Cada emocion mueve TODO el cuerpo (no solo la cara): inclinacion, cabeza, peso, cejas, mirada, manos y ritmo.
# manos: (izq, der) como (x, y, gesto, ang) en coordenadas de la capa; None = brazo de la pose.
EMOCIONES = {
    "neutral":      dict(lean=0, cabeza=0, bob=0, baja=0, brow=0.2, mirar=(0, 0), squash=0.0, temblor=0, ritmo=1.0,
                         manos=(None, None)),
    "alegria":      dict(lean=-2, cabeza=-6, bob=-4, baja=0, brow=0.9, mirar=(0, -0.1), squash=0.05, temblor=0, ritmo=2.2,
                         manos=((170, 470, "abierta", -2.4), (430, 470, "abierta", -0.7))),
    "entusiasmo":   dict(lean=0, cabeza=-4, bob=-6, baja=0, brow=1.0, mirar=(0, -0.15), squash=0.08, temblor=0, ritmo=3.0,
                         manos=((180, 400, "puno", -1.6), (420, 400, "puno", -1.6))),
    "enojo":        dict(lean=6, cabeza=4, bob=6, baja=14, brow=-1.0, mirar=(0.1, 0.1), squash=-0.05, temblor=2.5, ritmo=0.8,
                         manos=((205, 600, "puno", 1.57), (395, 600, "puno", 1.57))),
    "confusion":    dict(lean=-3, cabeza=-12, bob=0, baja=0, brow=0.5, mirar=(-0.2, -0.3), squash=0.0, temblor=0, ritmo=0.7,
                         manos=(None, (360, 250, "garra", -2.2))),   # se rasca la cabeza
    "sarcasmo":     dict(lean=-5, cabeza=7, bob=2, baja=0, brow=0.6, mirar=(0.5, 0), squash=0.0, temblor=0, ritmo=0.6,
                         manos=((190, 560, "relajada", 2.6), (420, 540, "abierta", -0.4))),
    "sorpresa":     dict(lean=-6, cabeza=-3, bob=-8, baja=0, brow=1.4, mirar=(0, 0), squash=0.12, temblor=0, ritmo=1.5,
                         manos=((160, 430, "abierta", -2.2), (440, 430, "abierta", -0.9))),
    "verguenza":    dict(lean=3, cabeza=10, bob=10, baja=8, brow=0.3, mirar=(-0.3, 0.4), squash=-0.06, temblor=0, ritmo=0.5,
                         manos=((265, 300, "abierta", -1.4), (335, 300, "abierta", -1.7))),   # se tapa la cara
    "frustracion":  dict(lean=4, cabeza=6, bob=8, baja=6, brow=-0.7, mirar=(0, 0.2), squash=-0.04, temblor=1.5, ritmo=0.9,
                         manos=((200, 380, "garra", -1.8), (400, 380, "garra", -1.3))),
    "aburrimiento": dict(lean=-4, cabeza=12, bob=14, baja=6, brow=-0.2, mirar=(-0.4, 0.3), squash=-0.07, temblor=0, ritmo=0.35,
                         manos=(None, None)),
    "preocupacion": dict(lean=2, cabeza=-5, bob=4, baja=4, brow=0.8, mirar=(0.3, 0.1), squash=-0.03, temblor=1.0, ritmo=1.2,
                         manos=((270, 520, "relajada", -0.3), (330, 520, "relajada", -2.8))),
}
_NUM = ("lean", "cabeza", "bob", "baja", "brow", "squash", "temblor", "ritmo")


def emocion(nombre, t, intensidad=1.0, base="neutral"):
    """Rig parcial de una emocion (mezclada con `base` segun intensidad) con su movimiento de espera propio:
    cada emocion se balancea a su ritmo (aburrido lento, entusiasmado rapido). Devuelve dict con lean, cabeza,
    bob, baja, brow, mirar, squash y brazos (con dedos); la escena puede pisar cualquier valor."""
    a, b = EMOCIONES[base], EMOCIONES[nombre]
    k = max(0.0, min(1.0, intensidad))
    r = {c: lerp(a[c], b[c], k) for c in _NUM}
    r["mirar"] = tuple(lerp(x, y, k) for x, y in zip(a["mirar"], b["mirar"]))
    w = r["ritmo"]
    r["lean"] += 1.5 * math.sin(t * 1.3 * w); r["cabeza"] += 2.0 * math.sin(t * 1.7 * w + 0.6)
    r["bob"] += 2.5 * max(0.0, math.sin(t * 2.0 * w)) * (w > 1.6)
    tb = temblor(t, r["temblor"]); r["lean"] += 0.3 * tb[0]
    brazos = {}
    for lado, m in zip(("izq", "der"), b["manos"]):
        if m is None:
            continue
        x, y, g, ang = m
        x0, y0 = REPOSO[lado]
        x, y = lerp(x0, x, k) + tb[0] + 3 * math.sin(t * 2.1 * w + (lado == "der")), lerp(y0, y, k) + tb[1]
        brazos[lado] = {"mano": (x, y), "ang": ang, "dedos": tuple(lerp(p, q, k) for p, q in zip(GESTOS["relajada"], GESTOS[g]))}
    r["brazos"] = brazos
    return r


def mezclar_emociones(t, keys, trans=0.3):
    """Pasa de una emocion a otra con transicion suave: keys [(tiempo, "emocion"), ...].
    Mezcla tambien las manos (una mano que no participa vuelve al reposo con la mano relajada)."""
    prev, cur, t1 = keys[0][1], keys[0][1], keys[0][0]
    for tk, e in keys:
        if t >= tk:
            prev, cur, t1 = cur, e, tk
    k = tramo(t, t1, trans) if prev != cur else 1.0
    a, b = emocion(prev, t), emocion(cur, t)
    r = {c: lerp(a[c], b[c], k) for c in _NUM}
    r["mirar"] = tuple(lerp(x, y, k) for x, y in zip(a["mirar"], b["mirar"]))
    br = {}
    for lado in ("izq", "der"):
        x = a["brazos"].get(lado); y = b["brazos"].get(lado)
        if x is None and y is None:
            continue
        rel = {"mano": REPOSO[lado], "ang": 1.57, "dedos": GESTOS["relajada"]}
        x, y = x or rel, y or rel
        br[lado] = {"mano": _mix(x["mano"], y["mano"], k), "ang": lerp(x["ang"], y["ang"], k), "dedos": _mix(x["dedos"], y["dedos"], k)}
    r["brazos"] = br
    return r


# ------------------------------------------------------------------ lanzar un objeto
class Lanzamiento:
    """Tirar algo con una mano: carga (la mano va atras y arriba, el cuerpo se inclina hacia atras) -> latigazo
    (arco hacia adelante) -> suelta -> el objeto vuela en parabola -> la mano sigue de largo (follow through) y vuelve.
    mano: "izq" | "der". inicio: cuando empieza a cargar. carga: segundos de anticipacion. suelta: segundos del
    latigazo hasta soltar. objetivo: (x, y) en PANTALLA donde cae; vuelo: segundos en el aire; altura: px del arco.
    a_pantalla: funcion (x, y) de la capa -> pantalla (la escena sabe donde esta el pato).
    estado(t) -> mano (capa), ang, dedos, lean (extra), objeto ("mano" | (x, y) pantalla | None), rot (giro del objeto)."""

    def __init__(self, mano, inicio, objetivo, a_pantalla, carga=0.35, suelta=0.12, vuelo=0.7, altura=260,
                 atras=(-50, -120), adelante=(120, -60), sostener=(70, 30)):
        self.lado, self.t0, self.obj, self.ap = mano, inicio, objetivo, a_pantalla
        self.carga, self.dsu, self.vuelo, self.alt = carga, suelta, vuelo, altura
        s = 1 if mano == "der" else -1
        r = REPOSO[mano]
        self.p_sost = (r[0] + s * sostener[0] * 0.4, r[1] - 90 + sostener[1])       # sostiene el objeto adelante
        self.p_atras = (r[0] + s * atras[0], r[1] + atras[1] - 90)
        self.p_ade = (r[0] + s * adelante[0], r[1] + adelante[1] - 90)
        self.t_suelta = inicio + carga + suelta

    def estado(self, t):
        t0, tc, ts = self.t0, self.t0 + self.carga, self.t_suelta
        if t < t0:
            return dict(mano=self.p_sost, ang=-1.4, dedos=GESTOS["puno"], lean=0.0, objeto="mano", rot=0.0)
        if t < tc:                                                    # carga: ease in hacia atras
            k = math.sin((t - t0) / self.carga * math.pi / 2) ** 2
            return dict(mano=_mix(self.p_sost, self.p_atras, k), ang=-1.4 - 0.8 * k, dedos=GESTOS["puno"],
                        lean=-5 * k, objeto="mano", rot=0.0)
        if t < ts:                                                    # latigazo: arco rapido hacia adelante
            k = ((t - tc) / self.dsu) ** 2
            m = _mix(self.p_atras, self.p_ade, k)
            m = (m[0], m[1] - 40 * math.sin(math.pi * k))
            return dict(mano=m, ang=-2.2 + 2.0 * k, dedos=GESTOS["puno"], lean=-5 + 11 * k, objeto="mano", rot=0.0)
        u = t - ts                                                    # soltó: dedos se abren, brazo sigue y vuelve
        k = tramo(t, ts, 0.5)
        m = _mix(self.p_ade, REPOSO[self.lado], k)
        ab = gesto(u, [(0, "puno"), (0.08, "abierta"), (0.45, "abierta"), (0.6, "relajada")])
        lean = 6 * (1 - k) * math.exp(-2 * u)
        if u < self.vuelo:
            f = u / self.vuelo
            a = self.ap(self.p_ade); b = self.obj
            p = (lerp(a[0], b[0], f), lerp(a[1], b[1], f) - self.alt * 4 * f * (1 - f))
            return dict(mano=m, ang=-0.2, dedos=ab, lean=lean, objeto=p, rot=720 * f)
        return dict(mano=m, ang=-0.2 if k < 1 else 1.57, dedos=ab, lean=lean, objeto=None, rot=0.0)


# ------------------------------------------------------------------ andar: caminar, para atras, trotar, correr
# Marcha como la de una persona (piernas en tijera, de perfil aunque el pato mire a camara): cada pie apoyado queda
# clavado en el piso mientras el cuerpo pasa por encima; el que esta en el aire se adelanta con aceleracion suave.
# duty: fraccion del ciclo con el pie en el piso (>0.5 caminar: siempre hay un pie apoyado; <0.5 correr: hay vuelo).
# zancada: lo que avanza el cuerpo en un ciclo (dos pasos), en px de la capa; ciclo: segundos por ciclo.
MODOS_ANDAR = {
    "caminar": dict(duty=0.62, zancada=170, ciclo=0.80, alto_pie=24, vaiven=4.0, lean=3.0, brazo=26, corre=False,
                    copete=5, acelera=0.35, frena=0.45),
    "atras":   dict(duty=0.66, zancada=110, ciclo=0.95, alto_pie=18, vaiven=3.0, lean=1.5, brazo=16, corre=False,
                    copete=4, acelera=0.35, frena=0.4, atras=True),
    "trotar":  dict(duty=0.42, zancada=300, ciclo=0.60, alto_pie=44, vaiven=11.0, lean=6.0, brazo=30, corre=True,
                    copete=12, acelera=0.3, frena=0.35),
    "correr":  dict(duty=0.30, zancada=440, ciclo=0.42, alto_pie=64, vaiven=15.0, lean=11.0, brazo=38, corre=True,
                    copete=20, acelera=0.3, frena=0.4),
}


class Andar:
    """Desplazarse de `desde` a `hasta` (x de la cadera en PANTALLA) con el modo elegido, arrancando en `inicio`.
    Arranca y frena con aceleracion (no hay saltos de velocidad) y termina parado con los pies juntos.
    escala: px de pantalla por px de capa (el PS de la escena). Cualquier valor de MODOS_ANDAR se puede ajustar.
    estado(t) -> x (pantalla), alto (px de capa que sube todo el cuerpo: restarlo al pegar), y el rig parcial:
    pies, pies_giro, rodillas, bob, baja, lean, cabeza, mirar, brazos, copete, copete_esc; ademas velocidad (0..1).
    pisadas: [(tiempo, lado)] de cada apoyo (sonido, polvo). agitado(t): 0..1 despues de correr (para jadear)."""
    Y = 785.0
    LADO = {"izq": -14.0, "der": 14.0}

    def __init__(self, desde, hasta, inicio, modo="caminar", escala=1.0, **ajustes):
        p = dict(MODOS_ANDAR[modo]); p.update(ajustes); self.p, self.modo = p, modo
        self.x0, self.t0, self.k = desde, inicio, escala
        self.dir = 1 if hasta >= desde else -1
        self.f = -self.dir if p.get("atras") else self.dir           # hacia donde mira / apunta el cuerpo
        D = abs(hasta - desde) / escala
        n = max(1, round(2 * D / p["zancada"]))                      # medios ciclos: termina con un pie en apoyo medio
        self.S, self.C = 2 * D / n, 0.5 * n
        self.b = p["duty"]; self.r0 = 1.0 / p["ciclo"]
        self.acc, self.dec = p["acelera"], p["frena"]
        self.Tm = self.C / self.r0 - (self.acc + self.dec) / 2
        if self.Tm < 0:                                              # tramo corto: todo es arrancar y frenar
            k = (self.C / self.r0) / ((self.acc + self.dec) / 2); self.acc *= k; self.dec *= k; self.Tm = 0.0
        self.fin = inicio + self.acc + self.Tm + self.dec
        self.A = "izq" if self.dir > 0 else "der"                    # arranca apoyado; el otro pie da el primer paso
        self.B = "der" if self.A == "izq" else "izq"
        self.pisadas = []
        prev = None; tt = inicio
        while tt <= self.fin + 1e-9:
            cc, sp = self._c(tt); c = self.b / 2 + cc
            ph = {self.A: c % 1.0, self.B: (c + 0.5) % 1.0}
            if prev:
                for l in ph:
                    if ph[l] < prev[l] and sp > 0.05: self.pisadas.append((tt, l))
            prev = ph; tt += 1 / 240
        self.pisadas.append((self.fin, self.B if (n % 2) else self.A))  # el ultimo pie baja junto al otro

    def _c(self, t):
        """Ciclos recorridos desde el inicio y velocidad relativa (0..1), con arranque y frenada suaves."""
        u = t - self.t0; r0, a, m, dd = self.r0, self.acc, self.Tm, self.dec
        if u <= 0: return 0.0, 0.0
        if u < a:
            x = u / a; return r0 * a * (x ** 3 - x ** 4 / 2), 3 * x * x - 2 * x ** 3
        if u < a + m: return r0 * (a / 2 + (u - a)), 1.0
        if u < a + m + dd:
            x = (u - a - m) / dd; return r0 * (a / 2 + m + dd * (x - x ** 3 + x ** 4 / 2)), 1 - (3 * x * x - 2 * x ** 3)
        return self.C, 0.0

    def _pie(self, ph):
        """(adelanto respecto de la cadera en px de capa, alto del pie, fase del vuelo o None si esta apoyado)."""
        b, S = self.b, self.S
        if ph < b:
            return b * S / 2 - ph * S, 0.0, None
        u = (ph - b) / (1 - b)
        e = (1 - math.cos(math.pi * u)) / 2                            # el pie acelera y frena en el aire
        lev = math.sin(math.pi * (u ** 0.8 if self.p["corre"] else u))  # al correr la rodilla sube antes
        return -b * S / 2 + S * e - (1 - b) * S * u, lev, u

    def estado(self, t):
        p = self.p
        cc, sp = self._c(t)
        c = self.b / 2 + cc
        corre = p["corre"]
        w = 4 * math.pi * cc                                           # dos pasos por ciclo
        # alto del cuerpo: correr = arriba en el vuelo; caminar = arriba en el apoyo medio, abajo al apoyar el pie
        alto = p["vaiven"] * ((1 - math.cos(w)) / 2 if corre else (math.cos(w) - 1) / 2) * sp
        pies, giro, rel = {}, {}, {}
        for lado, off in ((self.A, 0.0), (self.B, 0.5)):
            r, lev, u = self._pie((c + off) % 1.0)
            rel[lado] = r
            h = p["alto_pie"] * lev * min(1.0, 1.6 * sp)
            pies[lado] = (300 + self.LADO[lado] + self.dir * r, self.Y + alto - h)
            giro[lado] = self.f * (38 if corre else 26) * math.sin(math.pi * u) * min(1.0, 1.6 * sp) if u is not None else 0.0
        baja = (8 * (1 + math.cos(w)) / 2 * sp) if corre else 0.0       # al correr se comprime en el apoyo
        bob = (5 if corre else 2.5) * math.cos(w - 0.9) * sp            # la parte de arriba llega un poco tarde
        lean = self.f * (p["lean"] * sp + (1.2 if not corre else 0.6) * math.sin(w) * sp)
        cabeza = -0.45 * lean + self.f * (2.0 if corre else 0.0) * sp
        mir = (0.35 * self.f * min(1.0, 2 * sp), 0.0)
        if p.get("atras"):                                             # camina para atras: mira por encima del hombro
            mira = max(0.0, math.sin(math.pi * cc * 0.8)) ** 6 * min(1.0, 2 * sp)
            mir = (lerp(0.35 * self.f, 0.9 * self.dir, mira), 0.0)
            cabeza += self.dir * 6 * mira
        # brazos opuestos a las piernas; al correr con el codo doblado y el puno cerrado
        brazos = {}
        for lado in ("izq", "der"):
            otro = self.B if lado == self.A else self.A
            a = max(-1.0, min(1.0, rel[otro] / (self.b * self.S / 2 + 1e-6))) * sp
            x0, y0 = REPOSO[lado]
            if corre:
                bx, by = (188, 555) if lado == "izq" else (412, 555)
                k = min(1.0, 2 * sp)
                bx, by = lerp(x0, bx, k), lerp(y0, by, k)
                brazos[lado] = {"mano": (bx + self.dir * p["brazo"] * a, by - 22 * abs(a)),
                                "ang": -1.57 + 0.6 * self.dir * a, "dedos": _mix(GESTOS["relajada"], GESTOS["puno"], k),
                                "codo": "abajo"}
            else:
                brazos[lado] = {"mano": (x0 + self.dir * p["brazo"] * a, y0 + 22 - 9 * abs(a)), "ang": 1.57 - 0.3 * self.dir * a,
                                "dedos": GESTOS["relajada"]}
        return dict(x=self.x0 + self.dir * self.S * cc * self.k, alto=alto * self.k, alto_capa=alto, pies=pies, pies_giro=giro,
                    rodillas=self.f, bob=bob, baja=baja, lean=lean, cabeza=cabeza, mirar=mir, brazos=brazos,
                    copete=-self.dir * p["copete"] * sp - 3 * math.sin(w) * sp, copete_esc=1.0 + 0.012 * bob,
                    velocidad=sp)

    def agitado(self, t, dura=2.2):
        """Despues de correr queda jadeando (0..1, se apaga solo)."""
        if not self.p["corre"] or t < self.fin: return 0.0
        return max(0.0, 1 - (t - self.fin) / dura) * (1.0 if self.modo == "correr" else 0.5)


Caminata = Andar   # nombre anterior
