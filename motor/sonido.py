"""Efectos de sonido y música sintetizados (gratis, sin archivos externos) para Pato Clip.

sfx_track(eventos, duracion) -> np.array mono 44.1 kHz
music_track(duracion, silencios, voz_env) -> base musical juguetona que baja sola cuando habla el pato
Los efectos son cortos y con envolvente (sin clics); la música se apaga en los silencios cómicos.
"""
import numpy as np

SR = 44100
_rng = np.random.default_rng(3)

def _t(d): return np.arange(int(d * SR)) / SR
def _env(n, a=0.004, r=0.08):
    e = np.ones(n); na, nr = max(1, int(a * SR)), max(1, min(n - 1, int(r * SR)))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e
def _sweep(f0, f1, d, shape="sin"):
    f = np.geomspace(max(f0, 1), max(f1, 1), int(d * SR)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) if shape == "sin" else np.sign(np.sin(ph)) * 0.5
def _noise(d): return _rng.uniform(-1, 1, int(d * SR))
def _lp(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, mode="same")
def _bp(x, lo, hi):
    """Pasa banda simple por FFT."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def _whoosh():
    d = 0.42; n = _noise(d); t = np.linspace(0, 1, len(n))
    out = np.zeros_like(n)
    for k, (lo, hi) in enumerate([(300, 900), (700, 1800), (1500, 3500)]):
        out += _bp(n, lo, hi) * np.sin(np.pi * np.clip(t * 1.3 - k * 0.1, 0, 1)) ** 2
    return out * 2.2
def _pop(): return _sweep(400, 1400, 0.09) * _env(int(0.09 * SR), 0.001, 0.07) * 0.8
def _pop_finger():                     # "plop" de dedo que aparece
    return (_sweep(900, 1800, 0.07) * 0.6 + _bp(_noise(0.07), 2000, 6000) * 0.3) * _env(int(0.07 * SR), 0.001, 0.06)
def _slap():
    n = int(0.22 * SR)
    return (_bp(_noise(0.22), 800, 5000) * np.exp(-np.linspace(0, 22, n)) * 2.2 + _sweep(220, 90, 0.22) * np.exp(-np.linspace(0, 14, n)) * 0.6)
def _thud():
    n = int(0.35 * SR)
    return (_sweep(140, 45, 0.35) * 1.2 + _lp(_noise(0.35), 30) * 0.8) * np.exp(-np.linspace(0, 9, n))
def _boing():
    n = int(0.7 * SR); x = np.linspace(0, 1, n)
    f = 200 + 120 * np.sin(x * 38) * np.exp(-x * 4) + 60 * x
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 4) * 0.8
def _ding():
    n = int(1.0 * SR); x = np.linspace(0, 1, n)
    return (np.sin(2 * np.pi * 1318 * _t(1.0)) + 0.4 * np.sin(2 * np.pi * 2637 * _t(1.0)) + 0.2 * np.sin(2 * np.pi * 3951 * _t(1.0))) * np.exp(-x * 5) * 0.5
def _sparkle():
    out = np.zeros(int(0.8 * SR))
    for k, f in enumerate([1568, 1976, 2349, 2637, 3136]):
        s = np.sin(2 * np.pi * f * _t(0.35)) * np.exp(-np.linspace(0, 8, int(0.35 * SR))) * 0.25
        i = int(k * 0.08 * SR); out[i:i + len(s)] += s
    return out
def _splash():
    d = 0.9; n = int(d * SR)
    return (_bp(_noise(d), 600, 4000) * np.exp(-np.linspace(0, 5, n)) * 1.6 + _sweep(300, 80, d) * np.exp(-np.linspace(0, 10, n)) * 0.4)
def _alarm():
    seg = np.concatenate([_sweep(880, 880, 0.25, "sq"), _sweep(660, 660, 0.25, "sq")] * 4)
    return _lp(seg, 6) * _env(len(seg), 0.01, 0.1) * 0.6
def _tick(): return _sweep(1800, 900, 0.04) * _env(int(0.04 * SR), 0.001, 0.03) * 0.6
def _record_scratch():
    d = 0.35; return _lp(_noise(d), 3) * _sweep(900, 150, d) * _env(int(d * SR), 0.005, 0.1) * 1.4
def _crickets():
    out = []
    for k in range(30):
        out.append(np.sin(2 * np.pi * 4300 * _t(0.04)) * _env(int(0.04 * SR), 0.004, 0.02) if k % 5 < 3 else np.zeros(int(0.04 * SR)))
    return np.concatenate(out) * 0.25
def _rimshot():
    a = _bp(_noise(0.05), 1500, 7000) * _env(int(0.05 * SR), 0.001, 0.04)
    c = (_bp(_noise(0.6), 3000, 9000) * 0.6 + np.sin(2 * np.pi * 330 * _t(0.6)) * 0.3) * np.exp(-np.linspace(0, 6, int(0.6 * SR)))
    return np.concatenate([a, np.zeros(int(0.09 * SR)), a, np.zeros(int(0.07 * SR)), c])
def _rise():
    d = 1.2; return (_bp(_noise(d), 1000, 6000) * 0.5 + _sweep(200, 1200, d) * 0.3) * np.linspace(0, 1, int(d * SR)) ** 2
def _stretch():                         # "estiramiento" de goma (brazo)
    d = 0.3; return _sweep(150, 420, d) * _env(int(d * SR), 0.01, 0.1) * 0.5
def _bell():
    x = np.linspace(0, 1, int(1.2 * SR))
    return (np.sin(2 * np.pi * 988 * _t(1.2)) + 0.5 * np.sin(2 * np.pi * 1976 * _t(1.2)) * np.exp(-x * 3)) * np.exp(-x * 3.5) * 0.5

SFX = {"whoosh": _whoosh, "pop": _pop, "plop": _pop_finger, "slap": _slap, "thud": _thud, "boing": _boing, "ding": _ding,
       "sparkle": _sparkle, "splash": _splash, "alarm": _alarm, "tick": _tick, "scratch": _record_scratch,
       "crickets": _crickets, "rimshot": _rimshot, "rise": _rise, "stretch": _stretch, "bell": _bell}

def sfx_track(events, total):
    """events: [(nombre, t, ganancia)]"""
    out = np.zeros(int(SR * (total + 2)))
    cache = {}
    for name, t, g in events:
        if name not in cache: cache[name] = SFX[name]()
        s = cache[name]; i = int(max(0, t) * SR); j = min(len(out), i + len(s))
        out[i:j] += s[: j - i] * g
    return out[: int(SR * total)]

# ------------------------------------------------------------------ música
def _pluck(f, d, bright=0.5):
    """Nota tipo marimba/pizzicato (síntesis aditiva con caída)."""
    x = _t(d); e = np.exp(-x * (6 + 4 * bright))
    s = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 4 * f * x) * np.exp(-x * 25) + 0.2 * np.sin(2 * np.pi * 2 * f * x)
    return s * e * _env(len(x), 0.002, 0.03)

def music_track(total, bpm=112, silences=(), voice_env=None, fps=30):
    """Base juguetona en Do mayor: bajo saltarín + marimba + shaker suave. Baja (ducking) bajo la voz."""
    beat = 60 / bpm
    out = np.zeros(int(SR * (total + 2)))
    def add(s, t, g):
        i = int(t * SR); j = min(len(out), i + len(s))
        if 0 <= i < len(out): out[i:j] += s[: j - i] * g
    prog = [(130.81, [261.6, 329.6, 392.0]), (110.0, [220.0, 261.6, 329.6]), (87.31, [174.6, 220.0, 261.6]), (98.0, [196.0, 246.9, 293.7])]
    mel = [0, 2, 1, 2, 0, 1, 2, 1]
    n_beats = int(total / beat) + 1
    for b in range(n_beats):
        t = b * beat
        if any(a <= t < z for a, z in silences): continue
        root, chord = prog[(b // 4) % 4]
        add(_pluck(root if b % 2 == 0 else root * 1.5, beat * 0.9, 0.2), t, 0.55)                 # bajo
        if b % 2 == 1: add(_pluck(chord[mel[b % 8]] * 2, beat * 0.7, 0.8), t + beat * 0.5, 0.22)   # marimba
        add(_pluck(chord[(b + 1) % 3] * 2, beat * 0.5, 0.8), t, 0.12)
        sh = _bp(_noise(0.05), 5000, 11000) * _env(int(0.05 * SR), 0.002, 0.04)
        add(sh, t + beat * 0.5, 0.08); add(sh, t, 0.05)
    out = out[: int(SR * total)]
    if voice_env is not None:                       # ducking: la música baja cuando habla
        e = np.interp(np.arange(len(out)) / SR, np.arange(len(voice_env)) / fps, np.array(voice_env))
        e = _lp(e, int(SR * 0.12))
        out *= 1 - 0.55 * np.clip(e * 2, 0, 1)
    return out
