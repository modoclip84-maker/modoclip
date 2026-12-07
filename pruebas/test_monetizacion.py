"""Pruebas del sistema de monetizacion (pausas, derechos, originalidad) y de su integracion en a_remotion.py.
Uso: python3 pruebas/test_monetizacion.py"""
import json, os, random, shutil, subprocess, sys, tempfile, wave

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "motor"))
import pausas, derechos, originalidad, monetizacion  # noqa: E402

FRASES = ["El pato abrio la puerta del sotano con total confianza.", "Adentro habia algo que respiraba.",
          "Obvio, dijo, seguro es el lavarropas.", "El lavarropas no tenia ojos.", "Corrio sin mirar atras.",
          "Tropezo con una escoba dramatica.", "Se levanto como si nada hubiera pasado.", "Nadie lo vio, por suerte."]
OK, FALLAS = 0, []


def chequear(cond, msg):
    global OK
    if cond: OK += 1
    else: FALLAS.append(msg)


def escena(texto, dur=6.0, gap_ini=0.4, gap_fin=0.5, **kw):
    n = len(texto.split()); paso = (dur - gap_ini - gap_fin) / n
    pw = [[round(gap_ini + i * paso, 3), round(gap_ini + (i + 1) * paso - 0.05, 3)] for i in range(n)]
    return {"duracion": dur, "texto": texto, "palabras": pw, **kw}


def proyecto_largo(segundos=720, semilla=1):
    rnd = random.Random(semilla); esc, t = [], 0.0
    while t < segundos:
        esc.append(escena(rnd.choice(FRASES) + f" Parte {len(esc)}.", dur=rnd.choice([4.0, 4.5, 5.0])))
        t += esc[-1]["duracion"]
    return {"titulo": "prueba", "voz": "proyectos/x/voz.wav", "voz_origen": "voz:propia", "escenas": esc}


def tiempos(pr):
    esc, total = pausas.linea_de_tiempo(pr); return esc, total


# 1) video de 12 min: cantidad, separacion, limites y silencio
pr = proyecto_largo(720)
plan = pausas.planificar(pr)
esc, total = tiempos(pr)
chequear(plan["elegible_midroll"], "12 min debe ser elegible")
chequear(2 <= len(plan["pausas"]) <= 4, f"12 min: se esperaban 2-4 pausas, hubo {len(plan['pausas'])}")
ts = [p["tiempo_s"] for p in plan["pausas"]]
chequear(all(b - a >= pausas.MIN_SEPARACION for a, b in zip(ts, ts[1:])), f"separacion minima rota: {ts}")
chequear(all(pausas.MIN_INICIO - 1 <= t <= total - pausas.MIN_FINAL + 1 for t in ts), f"pausa en gancho o final: {ts}")
for p in plan["pausas"]:
    a, b = esc[p["escena_antes"]], esc[p["escena_despues"]]
    chequear(a["voz_fin"] < p["tiempo_s"] < b["voz_ini"], f"pausa {p['n']} no cae en el silencio")
    chequear(p["frame"] == round(p["tiempo_s"] * 30), "frame mal calculado")

# 2) chistes, dialogos, giros, bloques, frases abiertas y conectores nunca se cortan
pr2 = proyecto_largo(720, semilla=2)
for i, e in enumerate(pr2["escenas"]):
    if i % 5 == 1: e["momento"] = "chiste"
    if i % 5 == 2: e["momento"] = "remate"
    if i % 7 == 3: e["momento"] = "dialogo"; pr2["escenas"][i + 1]["momento"] = "dialogo"
    if i % 11 == 4: e["texto"] = "Y entonces " + e["texto"]
    if i % 13 == 5: e["texto"] = e["texto"].rstrip(".") + ","
    if i % 17 == 6: e["momento"] = "giro"
    if i % 19 == 8: e["bloque"] = "escena-x"; pr2["escenas"][i + 1]["bloque"] = "escena-x"
plan2 = pausas.planificar(pr2)
for p in plan2["pausas"]:
    a, b = pr2["escenas"][p["escena_antes"]], pr2["escenas"][p["escena_despues"]]
    chequear(b.get("momento") not in ("remate", "giro", "climax"), f"corto antes de un {b.get('momento')}")
    chequear(not (a.get("momento") == "dialogo" and b.get("momento") == "dialogo"), "corto un dialogo")
    chequear(not (a.get("momento") == "chiste" and b.get("momento") == "remate"), "corto un chiste")
    chequear(not b["texto"].lower().startswith("y entonces"), "corto antes de un conector")
    chequear(not a["texto"].endswith(","), "corto una frase abierta")
    chequear(not (a.get("bloque") and a.get("bloque") == b.get("bloque")), "corto un bloque")

# 3) capitulos y 'preferido' atraen la pausa; 'prohibido' la repele
pr3 = proyecto_largo(720, semilla=3)
idx = next(i for i, (a, b) in enumerate(zip(*[tiempos(pr3)[0]] * 2)) if a["fin"] > 300)
pr3["escenas"][idx]["capitulo"] = "Acto 2"; pr3["escenas"][idx]["entrada"] = "fundido"
plan3 = pausas.planificar(pr3)
chequear(any(p["escena_despues"] == idx for p in plan3["pausas"]), "no eligio el inicio del acto 2")
pr3["escenas"][idx]["corte_publicitario"] = "prohibido"
chequear(all(p["escena_despues"] != idx for p in pausas.planificar(pr3)["pausas"]), "respeto de 'prohibido'")

# 4) menos de 8 min: sin mid-rolls; sin cortes seguros: mejor ninguna pausa
corto = proyecto_largo(400)
chequear(pausas.planificar(corto)["pausas"] == [] and not pausas.planificar(corto)["elegible_midroll"], "video corto con pausas")
sin_silencio = proyecto_largo(700)
for e in sin_silencio["escenas"]:
    e["palabras"] = [[0.0, e["duracion"]]]
chequear(pausas.planificar(sin_silencio)["pausas"] == [], "puso pausas sin silencios")

# 5) duracion: 10-15 min y deteccion de relleno
chequear(monetizacion.revisar_duracion(proyecto_largo(720))["ok"], "12 min deberia pasar")
chequear(not monetizacion.revisar_duracion(proyecto_largo(500))["ok"], "8 min no deberia pasar")
chequear(not monetizacion.revisar_duracion(proyecto_largo(1000))["ok"], "16 min no deberia pasar")
lento = proyecto_largo(720)
for e in lento["escenas"]:
    e["duracion"] *= 2.2
    e["palabras"] = [[a * 2.2, b * 2.2] for a, b in e["palabras"]]
chequear(any("relleno" in a for a in monetizacion.revisar_duracion(lento)["avisos"]), "no detecto ritmo de relleno")

# 6) derechos: voz propia + sfx del motor ok; musica sin registro y voz clonada bloquean
pr6 = proyecto_largo(720); pr6["escenas"][3]["sfx"] = "sfx/motor_golpe.wav"
chequear(derechos.verificar(pr6)["ok"], f"recursos propios bloquearon: {derechos.verificar(pr6)['bloquean']}")
pr6["musica"] = "proyectos/x/pista_bajada_de_internet.mp3"
d = derechos.verificar(pr6)
chequear(not d["ok"] and any(b["tipo"] == "musica" for b in d["bloquean"]), "musica sin registro no bloqueo")
pr6.pop("musica"); pr6["voz_origen"] = "voz:chatterbox-pepe"
chequear(not derechos.verificar(pr6)["ok"], "la voz clonada (revisar) deberia bloquear")

# 7) originalidad: copia de un video anterior bloquea, uno distinto pasa, repeticiones internas avisan
base = proyecto_largo(720, semilla=7)
hist = [{"nombre": "viejo", "huellas": originalidad.huellas([e["texto"] for e in base["escenas"]]), "estructura": []}]
chequear(not originalidad.revisar(base, "nuevo", hist)["ok"], "no detecto la copia")
distinto = {"escenas": [{"texto": f"Frase unica numero {i} sobre un tema totalmente diferente {i * 7}."} for i in range(80)]}
chequear(originalidad.revisar(distinto, "otro", hist)["ok"], "marco como copia un guion distinto")
chequear(originalidad.revisar(base, "nuevo", [])["avisos"], "no aviso de frases repetidas internas")

# 8) salida completa y archivo para YouTube Studio
tmp = tempfile.mkdtemp()
r = monetizacion.analizar(proyecto_largo(720), "prueba")
monetizacion.guardar(r, tmp)
j = json.load(open(os.path.join(tmp, "pausas_publicitarias.json")))
chequear(all(k in j for k in ("pausas", "verificaciones", "listo_para_monetizar", "configuracion")), "faltan campos en el JSON")
chequear(not j["listo_para_monetizar"], "con el canal sin monetizar no puede estar listo")
chequear("PAUSAS PUBLICITARIAS" in open(os.path.join(tmp, "pausas_youtube_studio.txt")).read(), "txt de Studio")

# 9) integracion: a_remotion.py sigue generando el mismo proyecto.json (+ voz_origen) y suma las pausas
c = os.path.join(tmp, "trabajo"); os.makedirs(c)
pr9 = proyecto_largo(660)
open(os.path.join(c, "guion.txt"), "w").write("\n".join(e["texto"] for e in pr9["escenas"]))
t, bounds = 0.0, []
for e in pr9["escenas"]:
    bounds.append([t, t + e["duracion"]]); t += e["duracion"]
json.dump(bounds, open(os.path.join(c, "voz.bounds.json"), "w"))
json.dump([e["palabras"] for e in pr9["escenas"]], open(os.path.join(c, "palabras.json"), "w"))
with wave.open(os.path.join(c, "voz.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 8000)
nombre = "_prueba_monetizacion"
dest = os.path.join(RAIZ, "estudio", "public", "proyectos", nombre)
try:
    out = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "a_remotion.py"), c, nombre],
                         capture_output=True, text=True)
    chequear(out.returncode == 0, f"a_remotion fallo: {out.stderr}")
    pj = json.load(open(os.path.join(dest, "proyecto.json")))
    chequear(len(pj["escenas"]) == len(pr9["escenas"]) and pj["escenas"][0]["entrada"] == "fundido", "proyecto.json cambio")
    chequear(set(pj) == {"titulo", "voz", "voz_origen", "subtitulos", "escenas"}, f"campos inesperados: {set(pj)}")
    chequear(os.path.exists(os.path.join(dest, "pausas_publicitarias.json")), "a_remotion no genero las pausas")
    out2 = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "a_remotion.py"), c, nombre, "--sin-monetizacion"],
                          capture_output=True, text=True)
    chequear(out2.returncode == 0 and "monetizacion:" not in out2.stdout, "--sin-monetizacion no funciona")
finally:
    shutil.rmtree(dest, ignore_errors=True); shutil.rmtree(tmp, ignore_errors=True)

print(f"{OK} comprobaciones ok, {len(FALLAS)} fallas")
for f in FALLAS:
    print("  FALLA:", f)
sys.exit(1 if FALLAS else 0)
