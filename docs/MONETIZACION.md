# Monetización de los videos horizontales de Pato Clip (política permanente)

Vale para **todos** los videos horizontales (16:9) del pato en YouTube, desde el 2026-12-07.
Los Shorts no llevan mid-rolls: esto no los toca.

## Reglas
1. **Duración 10 a 15 min, sin relleno.** Si la historia no llega, se suman beats (otra escalada, un giro, una subtrama), nunca silencios, repeticiones, intros ni "recapitulaciones". Si se pasa, se recortan las escenas más flojas.
2. **Pausas publicitarias solo en cortes naturales.** Nunca en medio de un chiste (entre planteo y remate), de un diálogo, antes de un giro o clímax, ni dentro de un bloque marcado. Nunca en el gancho (primeros 2 min) ni en el final (último minuto).
3. **Entretenimiento y retención primero.** Pocas pausas y buenas: ~1 cada 3 min útiles (10 min → 2, 12 → 3, 15 → 4), separadas al menos 2:30. Si no hay cortes seguros, se ponen menos o ninguna. Colocación automática de YouTube **desactivada**.
4. **Derechos.** Cada recurso (voz, música, efectos, fondos, clips, fuentes) figura en `docs/licencias.json` con uso comercial confirmado. Lo que no figura bloquea la monetización del video.
5. **Nada repetitivo ni producido en masa** (política de "contenido inauténtico" de YouTube, julio 2025): premisa, situación y desenlace nuevos en cada video; el pato no repite la misma historia con el mismo final; cada escena con dirección propia (no la plantilla por defecto).

## Cómo funciona en el motor
- `motor/pausas.py`: lee la línea de tiempo (escenas = frases, tiempos por palabra de Whisper), evalúa cada borde entre escenas con reglas duras y un puntaje (silencio, cambio de acto, fundido, cambio de lugar, fin de un remate; penaliza impactos, efectos y preguntas abiertas) y elige con programación dinámica las mejores pausas, separadas y repartidas parejo. Con `--video` mide el audio final (voz + música + efectos) y pone la marca en el punto más quieto del silencio.
- `motor/derechos.py`: cruza los recursos del proyecto con `docs/licencias.json`.
- `motor/originalidad.py`: repeticiones internas, look de plantilla y parecido con lo ya publicado (huellas en `docs/historial_videos.json`, sin guardar el guion).
- `motor/monetizacion.py`: junta todo y escribe `pausas_publicitarias.json` + `pausas_youtube_studio.txt`.
- `herramientas/a_remotion.py` lo corre solo al armar cada proyecto (`--sin-monetizacion` lo apaga; `--voz-origen` dice qué voz se usó).

### Marcar la historia (en `escenas.json`, Remotion lo ignora)
```json
{"momento": "chiste"}          // gancho | chiste | remate | dialogo | giro | climax | tension | respiro
{"bloque": "persecucion"}      // escenas seguidas con el mismo bloque nunca se separan
{"capitulo": "Acto 2"}         // abre un acto nuevo: el mejor lugar para una pausa
{"corte_publicitario": "prohibido"}   // o "preferido"
```
Sin marcas igual funciona (frases abiertas, conectores, comillas y transiciones se detectan solas), pero marcar chistes, diálogos y actos es obligatorio en cada guion largo.

## Flujo (después del paso 5 de CLAUDE.md)
```bash
python3 motor/monetizacion.py estudio/public/proyectos/NOMBRE/proyecto.json --video estudio/out/NOMBRE_final.mp4
```
- Revisar `pausas_youtube_studio.txt`: tiempos, contexto antes/después y `LISTO PARA MONETIZAR`.
- Si dice NO por duración, derechos u originalidad: corregir el video, no la regla.
- Después de publicar: `--registrar` guarda las huellas para comparar los próximos videos.

## YouTube Studio (las pausas se cargan a mano)
Ni vidIQ ni la YouTube Data API permiten crear pausas ni activar anuncios (ver `docs/estado_canal.json`).
Studio → Contenido → video → Monetización → Anuncios → mid-roll "Administrar" → desactivar colocación automática → "+ Pausa publicitaria" con cada `tiempo_studio` → Guardar.
Requiere que el canal esté en el Programa de Socios con anuncios (1.000 suscriptores + 4.000 h de videos largos en 12 meses, o 10 M de vistas de Shorts en 90 días). Hasta entonces el JSON se genera igual y queda listo para cuando se active.

## Verificar el canal
`vidiq_user_channels` (0 créditos) y reescribir `docs/estado_canal.json`. Estado al 2026-12-07: 17 suscriptores, 7.309 vistas, **sin monetización**.

## Pendiente del dueño
- **Voz:** `pepe_ref.wav` es audio de ElevenLabs (voz de su Voice Library). Su política prohíbe usar ese audio para otro modelo de IA, así que la voz clonada con Chatterbox queda en `revisar` y bloquea la monetización. Opciones: voz propia grabada por el dueño como referencia, una voz con licencia comercial explícita, o ElevenLabs con plan pago.
- **Música:** registrar cada pista en `docs/licencias.json` (por ejemplo, Biblioteca de audio de YouTube con su licencia) antes de usarla.
