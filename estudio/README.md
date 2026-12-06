# Estudio horizontal de Pato Clip (Remotion, 1920x1080, 30 fps)

Proyecto Remotion **separado** del motor Python (`../motor`), que sigue intacto para los Shorts verticales.

- `src/pato/PatoHorizontal.tsx`: composición `PatoHorizontal`. Duración = suma de escenas = frases de la voz (nunca se desincroniza).
- `src/pato/Escena.tsx`: fondo (degradado, imagen, video), el pato, zoom lento, temblor y entradas (`flash`, `fundido`, `deslizar`, `golpe`, `corte`).
- `src/pato/Subtitulos.tsx`: 1 a 3 palabras por vez, Anton blanco con borde, `*claves*` en amarillo, tiempos de Whisper.
- `public/personaje/`: poses del pato exportadas del motor con `python3 ../herramientas/exportar_pato.py` (no se redibuja).
- `public/fuentes/Anton-Regular.ttf`: fuente local (SIL OFL 1.1), el render no depende de internet.
- `.claude/skills` y `.agents/skills`: Agent Skills oficiales de Remotion (`npx remotion skills add`).

## Uso
```bash
npm ci                                   # una vez por máquina
NODE_USE_ENV_PROXY=1 npx remotion browser ensure   # navegador de render (en la nube hace falta el proxy)
python3 ../herramientas/exportar_pato.py # poses del pato
npx remotion studio                      # previsualizar
npx remotion render PatoHorizontal out/demo.mp4 --is-production=false   # demo sin voz
npx remotion render PatoHorizontal out/NOMBRE.mp4 --props=public/proyectos/NOMBRE/proyecto.json --crf=17
../herramientas/masterizar.sh out/NOMBRE.mp4 out/NOMBRE_final.mp4   # -14 LUFS, AAC 320k
```
Licencia de Remotion: gratis para equipos de hasta 3 personas.
