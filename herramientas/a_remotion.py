"""Puente motor de voz -> Remotion (video horizontal 1920x1080).
Lee de la carpeta de trabajo: guion.txt (o subs.txt), voz.wav, voz.bounds.json y palabras.json
(salidas de tts_lines.py, armar_voz.py y tiempos_palabras.py) y escribe
estudio/public/proyectos/<nombre>/proyecto.json + copia de voz.wav.

Uso: python3 herramientas/a_remotion.py CARPETA NOMBRE [--escenas escenas.json] [--musica archivo]
  --escenas: lista JSON opcional, un objeto por frase, con campos de EscenaPato a sobreescribir
             (pato, color, fondo, video, entrada, zoom, temblor, sfx, silencio). Lo que falte toma valores por defecto.
  subs.txt (opcional): mismo numero de lineas y de palabras que guion.txt, con *claves* para el amarillo.
Render: cd estudio && npx remotion render PatoHorizontal out/NOMBRE.mp4 --props=public/proyectos/NOMBRE/proyecto.json"""
import argparse, json, os, shutil

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROT_POSES = ["point", "thumbs", "stand", "press", "jump", "run"]
ROT_ENTRADAS = ["flash", "golpe", "deslizar", "flash"]
ROT_COLORES = [["#9fd3f0", "#e8f4fa"], ["#f5d6a8", "#fff3e0"], ["#c9e7b5", "#f1faea"], ["#f3b9b0", "#fde9e5"]]

ap = argparse.ArgumentParser()
ap.add_argument("carpeta"); ap.add_argument("nombre")
ap.add_argument("--escenas"); ap.add_argument("--musica"); ap.add_argument("--titulo")
ap.add_argument("--voz-origen", default="voz:chatterbox-pepe", help="clave de la voz en docs/licencias.json")
ap.add_argument("--sin-monetizacion", action="store_true", help="no generar pausas_publicitarias.json")
a = ap.parse_args()
c = a.carpeta
leer = lambda f: [l.strip() for l in open(os.path.join(c, f), encoding="utf-8") if l.strip()]
guion = leer("guion.txt")
subs = leer("subs.txt") if os.path.exists(os.path.join(c, "subs.txt")) else guion
bounds = json.load(open(os.path.join(c, "voz.bounds.json")))
pal_path = os.path.join(c, "palabras.json")
palabras = json.load(open(pal_path)) if os.path.exists(pal_path) else [None] * len(bounds)
extra = json.load(open(a.escenas)) if a.escenas else []
if not (len(guion) == len(subs) == len(bounds) == len(palabras)):
    raise SystemExit(f"cantidades distintas: guion {len(guion)}, subs {len(subs)}, bounds {len(bounds)}, palabras {len(palabras)}")
for i, (g, s) in enumerate(zip(guion, subs)):
    if len(g.split()) != len(s.split()):
        raise SystemExit(f"frase {i}: guion y subs deben tener la misma cantidad de palabras")

dest_rel = f"proyectos/{a.nombre}"
dest = os.path.join(RAIZ, "estudio", "public", dest_rel); os.makedirs(dest, exist_ok=True)
shutil.copy(os.path.join(c, "voz.wav"), os.path.join(dest, "voz.wav"))
escenas = []
for i, ((ini, fin), texto, pw) in enumerate(zip(bounds, subs, palabras)):
    e = {
        "duracion": round(fin - ini, 3), "texto": texto, "palabras": pw,
        "color": ROT_COLORES[i % len(ROT_COLORES)], "entrada": "fundido" if i == 0 else ROT_ENTRADAS[i % len(ROT_ENTRADAS)],
        "zoom": [1.0, 1.08], "pato": {"pose": ROT_POSES[i % len(ROT_POSES)], "gesto": "neutral", "hablaConVoz": True, "x": 0.5 if i % 2 == 0 else 0.35},
    }
    if i < len(extra) and extra[i]: e.update(extra[i])
    escenas.append(e)
proyecto = {"titulo": a.titulo or a.nombre, "voz": f"{dest_rel}/voz.wav", "voz_origen": a.voz_origen,
            "subtitulos": True, "escenas": escenas}
if a.musica:
    shutil.copy(a.musica, os.path.join(dest, os.path.basename(a.musica)))
    proyecto["musica"] = f"{dest_rel}/{os.path.basename(a.musica)}"; proyecto["volumenMusica"] = 0.12
json.dump(proyecto, open(os.path.join(dest, "proyecto.json"), "w"), ensure_ascii=False, indent=1)
total = sum(e["duracion"] for e in escenas)
print(f"ok {len(escenas)} escenas, {total:.1f} s -> estudio/public/{dest_rel}/proyecto.json")

# Monetizacion (politica permanente, docs/MONETIZACION.md): pausas publicitarias + verificaciones.
# Nunca frena el render: si algo falla, avisa y sigue.
if not a.sin_monetizacion:
    try:
        import sys
        sys.path.insert(0, os.path.join(RAIZ, "motor"))
        import monetizacion
        r = monetizacion.analizar(proyecto, a.nombre)
        monetizacion.guardar(r, dest)
        print(f"monetizacion: {len(r['pausas'])} pausas ({', '.join(p['tiempo_studio'] for p in r['pausas']) or '-'}); "
              f"listo para monetizar: {'si' if r['listo_para_monetizar'] else 'no (' + '; '.join(r['pendientes']) + ')'}")
        for av in r["verificaciones"]["duracion"]["avisos"]:
            print("  aviso duracion:", av)
    except Exception as ex:  # noqa: BLE001
        print(f"aviso: no se pudo analizar la monetizacion ({ex})")
