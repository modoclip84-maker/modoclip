# Modo Clip: estudio de producción de Pato Clip

Repo **público**: nunca subir voces, audios, videos, claves ni `.env` (ver `.gitignore`).

## Estructura
- `motor/`: motor Python + PIL + ffmpeg de los Shorts verticales (1080x1920). No romperlo.
- `estudio/`: Remotion para videos **horizontales de YouTube 1920x1080 a 30 fps** (composición `PatoHorizontal`). Ver `estudio/README.md`.
- `herramientas/`: puentes y utilidades (`exportar_pato.py`, `a_remotion.py`, `blender_escenario.py`, `masterizar.sh`, `limpiar.sh`).

## Identidad del pato (no cambiar nunca)
- El pato se dibuja SOLO con `duck_layer` de `motor/anim.py`. En Remotion se usan sus PNG exportados (`herramientas/exportar_pato.py`), nunca un pato redibujado ni generado por IA.
- Rasgos: cabeza blanca redonda, copete de 3 plumas, cejas gruesas, gafas negras con remaches dorados, pico naranja, cuerpo de palito con panza chica (desde 2026-12-06; `PATO_CUERPO=palo` vuelve al original), manos blancas (con dedos solo cuando agarra algo), patas naranjas.
- Para actuar (mirar, agarrar, sostener, temblar) usar `rig` de `duck_layer` y `motor/acciones.py`; la escena solo decide tiempos y parámetros (ver README).
- Si se generan imágenes o video con IA (Runway, ElevenLabs, vidIQ), el pato no se genera: se compone encima el PNG oficial.

## Voz (no reemplazar sin prueba A/B aprobada por el dueño)
- Voz oficial gratis: "pepe" clonado con Chatterbox (`motor/tts_lines.py`, exaggeration 0.85, cfg 0.3, acelerada 1.2x). Referencia `motor/voces/pepe_ref.wav` (privada, fuera de git; copia en la skill `pato-clip-shorts`).
- ElevenLabs "pepe" (`h2Ku7nlz8fVIwOpIc0wk`) solo si hay créditos y el dueño lo pide.

## Flujo horizontal
1. Guion (`guion.txt`, una frase por línea; `subs.txt` opcional con `*claves*`).
2. Voz: `tts_lines.py` → `armar_voz.py carpeta 1.2` → `tiempos_palabras.py carpeta`.
3. `python3 herramientas/a_remotion.py CARPETA NOMBRE [--escenas escenas.json] [--musica pista]`.
4. `cd estudio && npx remotion render PatoHorizontal out/NOMBRE.mp4 --props=public/proyectos/NOMBRE/proyecto.json --crf=17`.
5. `herramientas/masterizar.sh out/NOMBRE.mp4 out/NOMBRE_final.mp4` (-14 LUFS, true peak -1.5 dB, AAC 320k 48 kHz).
6. Control de calidad: un fotograma por escena en hoja de contacto; mirar pato, subtítulos y encuadre.
7. Monetización: `python3 motor/monetizacion.py estudio/public/proyectos/NOMBRE/proyecto.json --video estudio/out/NOMBRE_final.mp4` → `pausas_publicitarias.json` + `pausas_youtube_studio.txt`. Después de publicar, `--registrar`.

## Monetización (política permanente, ver `docs/MONETIZACION.md`)
- Videos horizontales de **10 a 15 min sin relleno**; pausas publicitarias solo en cortes naturales, **nunca** en medio de un chiste, diálogo, giro o momento clave; retención primero (~1 pausa cada 3 min, colocación automática apagada).
- Marcar en `escenas.json` `momento` (chiste, remate, dialogo, giro, climax...), `bloque` y `capitulo`.
- Todo recurso con derechos comerciales registrado en `docs/licencias.json`; nada repetitivo ni de plantilla (`docs/historial_videos.json`).
- Las pausas se cargan a mano en YouTube Studio (ni vidIQ ni la API de YouTube pueden). Estado del canal en `docs/estado_canal.json`.

## Costos y recursos
- Por defecto todo es gratis y local (Python, Remotion, Blender, Chatterbox, Whisper).
- **Pedir autorización al dueño antes de cualquier generación paga** (Runway, ElevenLabs, vidIQ, Higgsfield, Canva IA). Nunca reintentar una generación paga para "probar otra vez".
- Reutilizar: poses del pato, escenarios de Blender (`estudio/public/escenarios/`, ~2 min por fondo en CPU) y tomas ya generadas. No regenerar lo que ya existe.
- Máquina en la nube: 4 CPU, 15 GB RAM, sin GPU. Remotion `--concurrency=4`; Blender con Cycles CPU (el de apt no trae OpenImageDenoise).
- Render de prueba: `--is-production=false`. Borrar temporales con `herramientas/limpiar.sh` (nunca borra voces, guiones ni finales).
- En la nube, Node necesita `NODE_USE_ENV_PROXY=1` para descargar (por ejemplo `npx remotion browser ensure`).
