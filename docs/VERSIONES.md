# Registro de versiones del motor de Pato Clip

Protocolo: cada sesion de mejoras deja una version recuperable (tag git), pruebas de regresion y un video
demostrativo de 5 s (1920x1080, 60 fps) generado con `python3 motor/demo.py <version> demos`.
Los videos NO se suben a este repo publico: se guardan en Google Drive (carpeta "claude/Modo Clip demos").
Estable para publicar: rama `claude/motor-pato-inicial`. Experimental: ramas `claude/...` de cada sesion.


## Monetización 1.0 — 2026-12-07
Sistema permanente de monetización de los videos horizontales (política en `docs/MONETIZACION.md`).
- `motor/pausas.py`: planificador de pausas publicitarias (reglas duras: nunca dentro de frase, chiste, diálogo, bloque, antes de giro/clímax, en gancho o final; puntaje por silencio, acto nuevo, fundido, cambio de lugar; programación dinámica con separación mínima 150 s y ~1 pausa cada 180 s útiles; afinado con el audio final y al segundo entero para Studio).
- `motor/derechos.py` + `docs/licencias.json`: derechos de cada recurso; la voz clonada queda en `revisar`.
- `motor/originalidad.py` + `docs/historial_videos.json`: repetición interna, look de plantilla y parecido con videos anteriores.
- `motor/monetizacion.py`: duración 10-15 min, ritmo (relleno), estado del canal (`docs/estado_canal.json`), JSON + texto para YouTube Studio.
- `herramientas/a_remotion.py`: lo corre solo (`--sin-monetizacion`, `--voz-origen`); `tipos.ts`: campos opcionales `momento`, `bloque`, `capitulo`, `corte_publicitario`, `voz_origen`.
Pruebas: `pruebas/test_monetizacion.py` (50 comprobaciones ok, incluye a_remotion de punta a punta); regresión del pato 46/46 idénticos; `tsc` sin errores; still de Remotion con los campos nuevos renderiza igual. Motor vertical sin cambios.

## v0.7 — 2026-12-06 (andar como una persona: caminar, para atrás, trotar, correr)
Reemplaza la caminata de costado de v0.6 (se veía rara: pasos "de cangrejo" y el cuerpo avanzaba a tirones).
- **`Andar(desde, hasta, inicio, modo)`** (acciones.py; `Caminata` queda como alias). Marcha en tijera como una
  persona: el pie apoyado queda clavado (verificado: 0 px de deslizamiento en los 4 modos) mientras el cuerpo avanza
  a velocidad constante; el pie en el aire se adelanta acelerando y frenando. Arranque y frenada suaves, termina
  parado con los pies juntos. Modos en `MODOS_ANDAR` (todos ajustables):
  `caminar` (siempre un pie en el piso, sube en el apoyo medio y baja al apoyar), `atras` (pasos cortos, mira por
  encima del hombro de vez en cuando), `trotar` y `correr` (fase de vuelo, se comprime al apoyar, codos doblados y
  puños, rodilla que sube antes, más inclinación e inercia del copete). `pisadas` para sonido/polvo y `agitado(t)`
  para jadear después de correr.
- anim.py: `rig["rodillas"]` (las rodillas se doblan hacia donde mira, no hacia afuera).
- demo.py: escena `andar` (13 s): camina, camina para atrás, trota, corre con polvo y líneas de velocidad, llega
  sin aire (manos en las rodillas, jadea) y cierra con pulgar arriba.
Pruebas: regresión 46/46 idénticos. Render 82 s.

## v0.6 — 2026-12-06 (ciclo de caminata)
- **`Caminata`** (acciones.py): camina de costado mirando a cámara. Sale primero el pie del lado hacia donde va, el
  peso pasa (el cuerpo viaja 60 % en ese paso), el otro pie lo alcanza. Los pies apoyados quedan clavados en el piso
  (verificado numéricamente: misma posición en el mundo durante todo el apoyo). Rebote (baja al apoyar, sube en el
  paso), balanceo hacia el pie de apoyo con la cabeza compensando, brazos alternados y relajados, inercia del copete,
  punta del pie que gira al levantarlo y asentamiento amortiguado al frenar. `pisadas` da los tiempos para el sonido.
- anim.py: `rig["pies"]` (tobillos con rodilla de largo fijo que se dobla hacia afuera) y `rig["pies_giro"]`.
- stories.py: sonido `paso`. demo.py: escena `caminata` (cruza el cuadro, frena, mira a cámara, pulgar arriba).
Pruebas: regresión 46/46 idénticos. Prueba: `python3 motor/demo.py v0.6 demos --escena caminata` (5 s, 1920x1080,
60 fps, render 47 s). Aún no aplicado al piloto (esperando aprobación visual).

## v0.5 — 2026-12-06 (piloto "El tiro imposible")
Agregado para el piloto vertical (1080x1920) y reutilizable:
1. **Mano escondida detrás del cuerpo**: `rig["brazos"][lado]["detras"] = True` dibuja ese brazo, su mano y sus
   `objetos` antes del torso (lo que sobresale del cuerpo se ve: el pedazo de florero asoma por el costado).
2. **`Lanzamiento`** (acciones.py): carga hacia atrás → latigazo en arco → suelta (los dedos se abren) → el objeto vuela
   en parábola hasta un punto de pantalla → la mano sigue de largo y vuelve. Devuelve mano, ángulo, dedos, inclinación
   extra del cuerpo, posición y giro del objeto.
3. **`rig["en_cabeza"]`**: función que dibuja algo pegado a la cabeza (gira con ella): la flor en el copete.
4. stories.py: escenas con `dur` y sonidos calculados desde los tiempos por palabra (callables), sonidos `crash` y
   `swish`, opción `--fps 60`, historia `florero` (10 escenas, utilería: bollo, tacho, estante, florero, pedazos, libro).
Pruebas: regresión pixel a pixel contra v0.3: 46/46 idénticos (las opciones nuevas solo actúan si se usan).

## v0.4 — 2026-12-06
Mejoras (las 3 de mayor impacto visual que faltaban):
1. **Manos con dedos independientes** (`mano(..., dedos=)`, `GESTOS`, `gesto()` en acciones.py): abierta, relajada, puño,
   señalar, pulgar arriba, contar uno/dos/tres, garra. Cada dedo interpola por su cuenta; los doblados dejan el nudillo.
2. **Cuerpo elástico**: `squash` (volumen constante, ancla en los pies), `baja` (rodillas que se doblan con largo fijo y
   pies en el piso), `recoger` (piernas en el aire) y la acción `Salto` (anticipación → impulso estirado → vuelo →
   aterrizaje aplastado → rebote amortiguado).
3. **Movimiento secundario y emociones de cuerpo completo**: `Resorte` (oscilador amortiguado determinista) para
   follow-through/overlap del copete (`copete`, `copete_esc`), rebote de panza (`panza`) y cámara suave; `EMOCIONES`
   (11: neutral, alegría, entusiasmo, enojo, confusión, sarcasmo, sorpresa, vergüenza, frustración, aburrimiento,
   preocupación) con `emocion()` y `mezclar_emociones()`: postura, cabeza, peso, cejas, mirada, manos y ritmo de espera.
   Extra: sombra de contacto que se achica con la altura, temblor de cámara al aterrizar.

Archivos: `motor/anim.py`, `motor/acciones.py`, `motor/demo.py` (nuevo), `pruebas/test_regresion.py` (nuevo),
`pruebas/hoja_visual.py` (nuevo), `docs/VERSIONES.md` (nuevo).
Pruebas: regresión pixel a pixel contra v0.3 (sin rig y con rig viejo, cuerpo panza y palo): 46/46 idénticos.
Escena `pulso` (v0.3) renderiza igual. Hoja visual de gestos/emociones/salto revisada. Demo: 300 cuadros, 5,00 s,
1920x1080, 60 fps, audio -16 LUFS aprox. (pico -1,5 dB).
Prueba extra (fuera de la cola de publicación): `python3 motor/demo.py v0.4 demos --escena agarre` → alcanza un vaso, cierra los dedos, lo levanta y reacciona con un salto elástico y pulgar arriba (render 58 s). Corregido: pico con valor complejo por redondeo (max(0, sin)).
Render del demo: 48 s en CPU (4 núcleos) ≈ 6 cuadros/s.
Demo: `demos/Demo_v0.4_2026-12-06.mp4` (local, fuera de git) + Google Drive.
Pendiente: gestos en manos sincronizados con la voz automáticamente; caminar con ciclo de pasos y transferencia de
peso; sentarse/levantarse con rig; objetos con puntos de anclaje genéricos (además del vaso); motion blur;
render en paralelo (multiproceso) para bajar tiempos; llevar el rig nuevo a `herramientas/exportar_pato.py` (Remotion).

## v0.3 — 2026-12-06 (sesión anterior)
Rig con IK de brazos, manos con dedos para agarrar (`grip`), mirada, ojos sobre las gafas, respiración, `Agarre`, panza.
