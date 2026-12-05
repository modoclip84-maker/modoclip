"""Une las frases: acelera (atempo, sin cambiar el tono), recorta silencios, junta con pausas cortas
y guarda voz.wav + voz.bounds.json (inicio/fin de cada escena). Uso: armar_voz.py carpeta [velocidad]"""
import sys, glob, json, subprocess, os
d = sys.argv[1]; sp = float(sys.argv[2]) if len(sys.argv) > 2 else 1.2
GAP, LEAD = 0.22, 0.10
files = sorted(glob.glob(f"{d}/linea_*.wav")); parts = []; bounds = []; t = 0.0
for i, f in enumerate(files):
    o = f"{d}/rapida_{i:02d}.wav"
    trim = "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.08,areverse"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-af", f"{trim},atempo={sp},aresample=44100", "-ac", "1", o], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", o], capture_output=True, text=True).stdout)
    start = t; t += (LEAD if i == 0 else 0) + dur + GAP
    bounds.append([start, t]); parts.append((o, (LEAD if i == 0 else 0)))
bounds[-1][1] += 0.8   # aire para el remate final
lst = f"{d}/lista.txt"; sil = f"{d}/gap.wav"; lead = f"{d}/lead.wav"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono", "-t", str(GAP), sil], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono", "-t", str(LEAD), lead], check=True)
with open(lst, "w") as fh:
    fh.write(f"file '{os.path.abspath(lead)}'\n")
    for o, _ in parts: fh.write(f"file '{os.path.abspath(o)}'\nfile '{os.path.abspath(sil)}'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", f"{d}/voz.wav"], check=True)
json.dump(bounds, open(f"{d}/voz.bounds.json", "w"))
print("ok", round(t, 2), "s,", len(bounds), "escenas")
