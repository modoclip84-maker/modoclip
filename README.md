# Modo Clip – motor de Pato Clip

Motor de animación por código (Python + PIL + ffmpeg) de los videos de Pato Clip.

- `motor/anim.py`: dibujo del pato (`duck_layer`), fondos, utilidades y efectos.
- `motor/stories.py`: escenas e historias; render con subtítulos por palabra.
- `motor/tts_lines.py`, `motor/armar_voz.py`, `motor/tiempos_palabras.py`: voz local (Chatterbox) y tiempos por palabra (faster-whisper).
- `estudio/`: proyecto Remotion para videos horizontales 1920x1080 (ver `estudio/README.md`).
- `herramientas/`: puente voz → Remotion, poses del pato, escenarios de Blender, masterizado y limpieza.
- `CLAUDE.md`: reglas de producción (identidad del pato, voz, costos).

Este repositorio es **público**: la muestra de voz, los audios, los videos y cualquier clave quedan fuera (ver `.gitignore`) y se guardan aparte.
