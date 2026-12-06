#!/usr/bin/env bash
# Entrega final para YouTube horizontal: audio a -14 LUFS (2 pasadas, true peak -1.5 dB),
# AAC 320k 48 kHz estereo, video H.264 High 1080p sin recodificar si ya viene bien.
# Uso: herramientas/masterizar.sh entrada.mp4 salida.mp4 [--recodificar]
set -euo pipefail
IN="$1"; OUT="$2"; MODO="${3:-}"
command -v ffmpeg >/dev/null || { echo "falta ffmpeg"; exit 1; }
# pasada 1: medir
J=$(ffmpeg -hide_banner -nostats -i "$IN" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g() { echo "$J" | sed -n "s/.*\"$1\" : \"\([^\"]*\)\".*/\1/p"; }
AF="loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000"
if [ "$MODO" = "--recodificar" ]; then
  V=(-c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2")
else
  V=(-c:v copy)
fi
# pasada 2: aplicar
ffmpeg -hide_banner -loglevel error -y -i "$IN" "${V[@]}" -af "$AF" -c:a aac -b:a 320k -ac 2 -movflags +faststart "$OUT"
echo "ok $OUT (entrada $(g input_i) LUFS -> -14 LUFS)"
