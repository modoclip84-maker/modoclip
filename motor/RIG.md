# Rig articulado de Pato Clip (2026-12-06)

Mejora del motor sin cambiar la identidad: la cabeza es la misma de `duck_layer`, con el torso ovalado aprobado y manos de tres dedos.

| Archivo | Qué hace |
|---|---|
| `rig.py` | Dibuja al pato por pose. Torso ovalado con panza, IK de brazos y piernas, brazos de goma, manos de 3 dedos con extensión 0..1, cara con cejas independientes, sonrisa/enojo, rubor y sudor. Supermuestreo para bordes suaves; `res` para planos cerrados nítidos. Misma capa 600x900 con la cadera en (300,620). |
| `gestos.py` | Claves con easing (inout, out, back con overshoot, elastic) y gestos reutilizables. `bake()` suma movimiento secundario. |
| `escenarios.py` | Fondos 2D con luz (haz de ventana, focos, brillos), sombras, oclusión, piso en perspectiva, primer plano desenfocado y viñeta. Incluye accesorios: taza, charco, pedestal con botón y rayos. |
| `sonido.py` | Efectos sintetizados (whoosh, plop, slap, thud, boing, splash, alarm, crickets, rimshot, sparkle, bell, stretch, rise, scratch, tick) y música juguetona que baja sola bajo la voz (ducking) y se calla en los silencios cómicos. |
| `video_dedos.py` | Video de prueba vertical de unos 46 s que usa todo lo anterior. Renderiza en paralelo con 4 procesos. |

## Gestos de `gestos.Actor`
**Gestos:** point, count, confused_hand, palms, shrug, facepalm, hands_head, fists, fist_pump, grab (con carry), surprise, embarrassed, wave, beat, turn, jump, walk_to, rest_arms, neutral_face.

**Movimiento secundario automático en `bake`:**
- Respiración.
- Panza con resorte (reacciona a saltos y squash).
- Cabeza con retardo.
- Micro movimiento de manos, para que nunca queden congeladas.
- Caminata procedural.
- Lip sync con la envolvente de la voz.

## Uso
```
python3 motor/video_dedos.py CARPETA_VOZ             # video completo
python3 motor/video_dedos.py CARPETA_VOZ --muestras  # hoja de contacto (2 cuadros por escena)
```
`CARPETA_VOZ` sale de `tts_lines.py`, `armar_voz.py 1.2` y `tiempos_palabras.py`.

Los gestos se sincronizan con palabras concretas mediante `wt(frase, palabra)`, nunca al azar.

## Respaldos
`respaldos/anim_antes_rig_2026-12-06.py` y `respaldos/stories_antes_rig_2026-12-06.py`.

`anim.py` y `stories.py` no se modificaron: los Shorts diarios siguen funcionando igual.
