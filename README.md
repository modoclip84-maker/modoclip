# Modo Clip – motor de Pato Clip

Motor de animación por código (Python + PIL + ffmpeg) de los videos de Pato Clip.

- `motor/anim.py`: dibujo del pato (`duck_layer`), fondos, utilidades y efectos.
- `motor/acciones.py`: movimiento reutilizable (mirar, alcanzar, agarrar, levantar, temblar, sujetar la muñeca, boca sincronizada).
- `motor/stories.py`: escenas e historias; render con subtítulos por palabra. `--solo 3,4` previsualiza escenas sueltas sin voz y `--fotos 1.5,2.0` guarda fotogramas de control.

## Actuar con las manos (rig)
`duck_layer(..., rig=...)` agrega al dibujo de siempre: inclinación y peso del torso (`lean`, `bob`), giro de cara (`mirar`), ojos sobre las gafas (`asomar`), brazos con IK y codo continuo, y manos con dedos (`grip` 0 abierta → 1 cerrada). Sin `rig` el pato es el de siempre. Cuerpo: `PATO_CUERPO=panza` (por defecto) o `palo` (original, idéntico píxel a píxel).

```python
from acciones import Agarre, claves, mirar_a, temblor
g = Agarre("der", objeto=(505, 548), inicio=1.5, alcance=0.45, duda=0.3,   # la escena decide mano, velocidad y duda
           toma=(-45, 4), ang=0.0, ancho=68, levantar_en=2.1, destino=(420, 446))
e = g.estado(t, extra=temblor(t, 4))           # el objeto sigue a la mano desde el contacto
rig = dict(lean=..., mirar=mirar_a(e["objeto"]), brazos={"der": Agarre.brazo(e)},
           objetos=[lambda d: vaso(d, *e["objeto"], 0.9)])
paste(im, duck_layer("stand", rig=rig, t=t), x, y, escala)
```
Ejemplo completo: escena `pulso` en `stories.py` (`S(..., dur=6.1)` alarga la escena después de la frase y mete silencio en la voz).
- `motor/tts_lines.py`, `motor/armar_voz.py`, `motor/tiempos_palabras.py`: voz local (Chatterbox) y tiempos por palabra (faster-whisper).
- `estudio/`: proyecto Remotion para videos horizontales 1920x1080 (ver `estudio/README.md`).
- `herramientas/`: puente voz → Remotion, poses del pato, escenarios de Blender, masterizado y limpieza.
- `CLAUDE.md`: reglas de producción (identidad del pato, voz, costos).

Este repositorio es **público**: la muestra de voz, los audios, los videos y cualquier clave quedan fuera (ver `.gitignore`) y se guardan aparte.
