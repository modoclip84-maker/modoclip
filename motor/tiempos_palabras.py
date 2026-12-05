"""Tiempos por palabra de cada frase (Whisper) para subtitulos exactos.
Uso: tiempos_palabras.py carpeta  -> carpeta/palabras.json: [[ [ini,fin], ... por palabra del guion ], ... por frase]
Los tiempos son relativos al inicio de la escena (usa rapida_XX.wav, ya aceleradas y recortadas)."""
import sys, glob, json, re, subprocess
import numpy as np
from faster_whisper import WhisperModel
d = sys.argv[1]
lines = [l.strip() for l in open(f"{d}/guion.txt", encoding="utf-8") if l.strip()]
m = WhisperModel("small", device="cpu", compute_type="int8")
out = []
for i, line in enumerate(lines):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{d}/rapida_{i:02d}.wav", "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language="es", word_timestamps=True, initial_prompt=None)
    rec = [w for s in segs for w in s.words]
    sw = line.split()
    if not rec:
        out.append(None); continue
    # mapear por posicion de caracteres: palabra del guion -> tiempo en el audio reconocido
    rc = []; acc = 0
    for w in rec:
        L = len(re.sub(r"\W", "", w.word)) or 1; rc.append((acc, acc + L, w.start, w.end)); acc += L
    total_r = acc; sc = []; acc = 0
    for w in sw:
        L = len(re.sub(r"\W", "", w)) or 1; sc.append((acc, acc + L)); acc += L
    total_s = acc
    def at(pos):
        p = pos / total_s * total_r
        for a, b, s0, e0 in rc:
            if p <= b: return s0 + (e0 - s0) * max(0, min(1, (p - a) / max(1, b - a)))
        return rc[-1][3]
    out.append([[round(at(a), 3), round(at(b), 3)] for a, b in sc])
    print(i, "".join(r.word for r in rec), flush=True)
json.dump(out, open(f"{d}/palabras.json", "w"))
print("ok")
