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
