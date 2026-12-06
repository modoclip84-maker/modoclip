#!/usr/bin/env bash
# Borra SOLO temporales regenerables (nunca voces, guiones, proyectos ni videos finales).
# Uso: herramientas/limpiar.sh [carpeta_de_trabajo ...]
set -u
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
antes=$(du -sm "$RAIZ" 2>/dev/null | cut -f1)
rm -rf "$RAIZ/estudio/.remotion-cache" "$RAIZ/estudio/node_modules/.cache" 2>/dev/null
find "$RAIZ" -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null
for c in "$@"; do  # intermedios de armar_voz.py: se rehacen desde linea_XX.wav
  rm -f "$c"/gap.wav "$c"/lead.wav "$c"/lista.txt 2>/dev/null
done
echo "limpieza ok (repo: ${antes} MB -> $(du -sm "$RAIZ" | cut -f1) MB, incluye node_modules)"
