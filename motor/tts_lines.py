"""Narracion por frase con Chatterbox (voz del pato = pepe clonado expresivo).
Uso: tts_lines.py guion.txt carpeta_salida   (una frase por linea)
Genera linea_XX.wav (24 kHz) por frase."""
import sys, os, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voces", "pepe_ref.wav")
EXAG, CFG = 0.85, 0.3
lines = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
out = sys.argv[2]; os.makedirs(out, exist_ok=True)
# opcional: rehacer solo algunas frases con otra semilla -> tts_lines.py guion carpeta 4,7,8 semilla
only = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
torch.manual_seed(int(sys.argv[4]) if len(sys.argv) > 4 else 7)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
for i, l in enumerate(lines):
    if only is not None and i not in only: continue
    w = m.generate(l, language_id="es", audio_prompt_path=REF, exaggeration=EXAG, cfg_weight=CFG)
    ta.save(f"{out}/linea_{i:02d}.wav", w, m.sr); print("ok", i, round(w.shape[1] / m.sr, 2), l, flush=True)
