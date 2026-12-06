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


# ------------------------------------------------------------------ caminar
class Caminata:
    """Caminar de costado mirando a camara: un pie se adelanta, el peso pasa, el otro lo alcanza.
    Los pies apoyados quedan clavados en el piso (no patinan): solo se mueve el pie que esta en el aire.
    desde, hasta: x de la cadera en PANTALLA. escala: px de pantalla por px de la capa (el PS de la escena).
    inicio: cuando arranca. paso: largo maximo de cada ciclo (px de capa). t_paso: segundos por pie.
    alto: cuanto levanta el pie (px de capa). balanceo: 0..1.5 cuanto se mece el cuerpo hacia el pie de apoyo.
    estado(t) -> x (pantalla), rig parcial (pies, pies_giro, bob, lean, cabeza, brazos, copete) y andando (0..1).
    pisadas: tiempos en que un pie toca el piso (para el sonido)."""
    PIE = {"izq": -55.0, "der": 55.0}
    Y = 785.0

    def __init__(self, desde, hasta, inicio, escala=1.0, paso=80, t_paso=0.26, alto=34, balanceo=1.0):
        self.x0, self.t0, self.k, self.tp, self.alto, self.bal = desde, inicio, escala, t_paso, alto, balanceo
        dist = abs(hasta - desde) / escala
        self.dir = 1 if hasta >= desde else -1
        self.ciclos = max(1, math.ceil(dist / paso))
        self.s = dist / self.ciclos
        self.medios = 2 * self.ciclos
        self.fin = inicio + self.medios * t_paso
        self.guia = "der" if self.dir > 0 else "izq"          # el pie del lado hacia donde va sale primero
        self.otro = "izq" if self.guia == "der" else "der"
        self.pisadas = [inicio + (j + 1) * t_paso for j in range(self.medios)]

    def _avance(self, t):
        """(medio paso j, fase u 0..1) o None si esta quieto."""
        if t < self.t0 or t >= self.fin:
            return None
        v = (t - self.t0) / self.tp
        return int(v), v - int(v)

    def estado(self, t):
        a = self._avance(t)
        quieto = a is None
        j, u = a if a else ((self.medios, 0.0) if t >= self.fin else (0, 0.0))
        c, par = j // 2, j % 2 == 0
        # cuerpo: viaja mas durante el paso del pie guia (los pies se abren) y se centra cuando llega el otro
        if quieto:
            cuerpo = float(self.ciclos if t >= self.fin else 0)
        else:
            cuerpo = c + (0.6 * ease(u) if par else 0.6 + 0.4 * ease(u))
        bw = self.dir * self.s * cuerpo
        # pies en el "mundo" (capa, con signo): cada pie avanza un ciclo entero cuando le toca
        pies, giro = {}, {}
        for lado in ("izq", "der"):
            mueve = (lado == self.guia) == par and not quieto
            if quieto:
                hechos = self.ciclos if t >= self.fin else 0
            elif lado == self.guia:
                hechos = c + (0 if par else 1)
            else:
                hechos = c
            w = self.PIE[lado] + self.dir * self.s * (hechos + (ease(u) if mueve else 0.0))
            lev = self.alto * math.sin(math.pi * u) if mueve else 0.0
            pies[lado] = (300 + w - bw, self.Y - lev)
            giro[lado] = self.dir * 14 * math.sin(math.pi * u) if mueve else 0.0
        # peso: baja al apoyar, sube en el paso; se mece hacia el pie que sostiene; la cabeza compensa
        if quieto:
            dt = t - self.fin
            asienta = 7 * math.exp(-7 * dt) * math.cos(12 * dt) if t >= self.fin else 0.0
            bob, sway, andando = asienta, 0.0, 0.0
        else:
            bob = 4 - 10 * math.sin(math.pi * u)
            apoyo = -1 if ((self.guia == "der") == par) else 1   # lado del pie de apoyo (-1 izq, +1 der)
            sway = self.bal * 4.0 * apoyo * math.sin(math.pi * u)
            andando = min(1.0, (t - self.t0) / 0.2, (self.fin - t) / 0.2)
        lean = sway + self.dir * 2.5 * andando
        # brazos: se balancean alternados, relajados
        ph = math.pi * ((j + u) if not quieto else 0.0)
        brazos = {}
        for n, lado in enumerate(("izq", "der")):
            sgn = 1 if n == 0 else -1
            sw = math.sin(ph) * sgn * andando
            x0, y0 = REPOSO[lado]
            brazos[lado] = {"mano": (x0 + self.dir * 16 * sw, y0 - 14 * abs(sw) - 4 * andando), "ang": 1.57 - 0.3 * self.dir * sw,
                            "dedos": GESTOS["relajada"]}
        return dict(x=self.x0 + bw * self.k, pies=pies, pies_giro=giro, bob=bob, lean=lean, cabeza=-0.6 * sway,
                    brazos=brazos, copete=-self.dir * 9 * andando - 1.5 * sway, copete_esc=1.0 + 0.012 * bob,
                    andando=andando)
