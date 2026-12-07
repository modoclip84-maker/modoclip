"""Planificador de pausas publicitarias (mid-rolls) para los videos horizontales de Pato Clip.

Lee la linea de tiempo del proyecto (escenas = frases de la voz, con tiempos por palabra) y elige
los cortes naturales donde YouTube puede poner un anuncio sin romper un chiste, un dialogo ni un
momento importante. No toca el video: solo devuelve tiempos exactos y el motivo de cada uno.

Reglas duras (un corte que rompe una se descarta siempre):
  - nunca dentro de una frase ni de una palabra: solo en el silencio entre dos escenas;
  - nunca entre el planteo y el remate de un chiste, dentro de un dialogo, antes de un giro/climax
    ni dentro de un `bloque` marcado;
  - nunca en el gancho (primeros 120 s) ni en el final (ultimos 60 s);
  - nunca si la frase queda abierta (termina en coma, dos puntos o puntos suspensivos sin cierre)
    o la siguiente arranca con un conector ("y", "pero", "porque"...): es la misma idea;
  - separacion minima entre pausas (150 s por defecto): mejor menos anuncios que perder al espectador.

Campos opcionales por escena (van en escenas.json de a_remotion.py y Remotion los ignora):
  momento: "gancho" | "chiste" | "remate" | "dialogo" | "giro" | "climax" | "tension" | "respiro"
  bloque: texto; escenas seguidas con el mismo bloque no se separan nunca
  capitulo: titulo; la escena abre un acto nuevo (el mejor lugar para una pausa)
  corte_publicitario: "preferido" | "prohibido"
"""
import json, math, re, subprocess, wave, array

PROTEGIDOS = {"chiste", "remate", "dialogo", "giro", "climax", "gancho", "tension"}
ANTES_DE_PAGO = {"remate", "giro", "climax"}          # nunca separar el planteo de su pago
CONECTORES = {"y", "e", "pero", "porque", "entonces", "que", "o", "u", "ni", "aunque", "mientras",
              "pues", "asi", "así", "sino", "cuando", "como", "donde", "hasta", "despues", "después"}
MIN_INICIO, MIN_FINAL, MIN_SEPARACION, INTERVALO = 120.0, 60.0, 150.0, 180.0
UMBRAL = 1.5          # puntaje minimo para proponer una pausa
FPS = 30


def hms(t):
    t = max(0.0, t)
    h, r = divmod(int(t), 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _limpio(texto):
    return re.sub(r"[*_]", "", texto or "").strip()


def linea_de_tiempo(proyecto):
    """Escenas con inicio/fin absolutos y voz real (primera y ultima palabra)."""
    t, out = 0.0, []
    for i, e in enumerate(proyecto["escenas"]):
        d = float(e["duracion"]); pw = e.get("palabras") or []
        voz_ini = t + (pw[0][0] if pw else 0.0)
        voz_fin = t + (pw[-1][1] if pw else d)
        out.append({"i": i, "ini": t, "fin": t + d, "voz_ini": voz_ini, "voz_fin": min(voz_fin, t + d),
                    "texto": _limpio(e.get("texto", "")), "e": e})
        t += d
    return out, t


class Audio:
    """Energia del audio final (voz + musica + sfx) para afinar el punto dentro del silencio."""

    def __init__(self, ruta, sr=8000):
        self.sr, self.m = sr, None
        try:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                                 capture_output=True, check=True).stdout
            self.m = array.array("h", raw)
        except Exception:
            self.m = None

    def rms(self, a, b):
        if not self.m:
            return None
        i, j = max(0, int(a * self.sr)), min(len(self.m), int(b * self.sr))
        if j <= i:
            return 0.0
        s = sum(x * x for x in self.m[i:j:4]) / max(1, len(range(i, j, 4)))
        return math.sqrt(s) / 32768.0

    def punto_mas_quieto(self, a, b, paso=0.1, ventana=0.2):
        if not self.m or b - a < ventana:
            return None
        mejor, tmejor = None, None
        t = a
        while t + ventana <= b + 1e-9:
            r = self.rms(t, t + ventana)
            if mejor is None or r < mejor:
                mejor, tmejor = r, t + ventana / 2
            t += paso
        return tmejor, mejor


def evaluar_corte(prev, sig, total, audio=None):
    """Devuelve (puntaje, motivos, bloqueos, tiempo) del corte entre la escena prev y sig."""
    ep, es = prev["e"], sig["e"]
    motivos, bloqueos, p = [], [], 0.0
    t_ini, t_fin = prev["voz_fin"], sig["voz_ini"]
    hueco = t_fin - t_ini
    t = prev["fin"]                                   # borde entre escenas (cae en el silencio)

    # --- reglas duras ---
    if t < MIN_INICIO: bloqueos.append(f"dentro del gancho (antes de {int(MIN_INICIO)} s)")
    if t > total - MIN_FINAL: bloqueos.append(f"en el final (ultimos {int(MIN_FINAL)} s)")
    if hueco < 0.25: bloqueos.append(f"sin silencio entre frases ({hueco:.2f} s)")
    mp, ms = ep.get("momento"), es.get("momento")
    if ep.get("corte_publicitario") == "prohibido" or es.get("corte_publicitario") == "prohibido":
        bloqueos.append("marcado como prohibido")
    if ep.get("bloque") and ep.get("bloque") == es.get("bloque"):
        bloqueos.append(f"dentro del bloque '{ep['bloque']}'")
    if ms in ANTES_DE_PAGO and not es.get("capitulo"):
        bloqueos.append(f"separaria el planteo de su {ms}")
    if mp in PROTEGIDOS and ms in PROTEGIDOS and mp != "remate" and not es.get("capitulo"):
        bloqueos.append(f"en medio de un momento protegido ({mp} -> {ms})")
    if mp == "dialogo" and ms == "dialogo":
        bloqueos.append("en medio de un dialogo")
    if es.get("silencio"):
        bloqueos.append("la escena siguiente es un giro (baja la musica)")
    texto = prev["texto"]
    if re.search(r"(,|:|;|—|-|\.\.\.|…)\s*$", texto) or not re.search(r"[.!?¡¿\"”»)]\s*$", texto):
        bloqueos.append("la frase queda abierta")
    primera = (sig["texto"].split() or [""])[0].lower().strip("¿¡\"“«(,.")
    if primera in CONECTORES:
        bloqueos.append(f"la frase siguiente continua la idea ('{primera}...')")
    if re.search(r"[\"“«—]", sig["texto"]) and re.search(r"[\"”»]\s*$", texto):
        bloqueos.append("parece un dialogo (comillas en las dos frases)")

    # --- puntaje (solo orienta entre cortes validos) ---
    p += min(hueco, 1.5) * 2; motivos.append(f"silencio de {hueco:.2f} s")
    if es.get("capitulo"): p += 4; motivos.append(f"empieza un acto nuevo: {es['capitulo']}")
    if ep.get("corte_publicitario") == "preferido" or es.get("corte_publicitario") == "preferido":
        p += 3; motivos.append("marcado como preferido")
    if mp == "remate": p += 1.5; motivos.append("el chiste ya termino (despues del remate)")
    if mp == "respiro" or ms == "respiro": p += 1; motivos.append("momento de respiro")
    ent = es.get("entrada")
    if ent == "fundido": p += 1.5; motivos.append("transicion por fundido")
    elif ent in ("corte", "deslizar"): p += 0.5; motivos.append(f"transicion '{ent}'")
    elif ent in ("flash", "golpe"): p -= 1; motivos.append(f"transicion de impacto '{ent}' (penaliza)")
    if (es.get("fondo"), es.get("video")) != (ep.get("fondo"), ep.get("video")) and (es.get("fondo") or es.get("video")):
        p += 1; motivos.append("cambia el lugar (fondo nuevo)")
    if es.get("sfx"): p -= 1; motivos.append("la escena siguiente arranca con efecto (penaliza)")
    if texto.endswith("?"): p -= 1.5; motivos.append("termina en pregunta sin responder (penaliza)")
    if texto.endswith((".", "!")): p += 0.5
    if es.get("temblor"): p -= 0.5

    # --- tiempo exacto: centro del silencio, o el punto mas quieto del audio final ---
    a, b = t_ini + 0.08, t_fin - 0.08
    t = (a + b) / 2 if b > a else t
    if audio is not None and b > a:
        q = audio.punto_mas_quieto(a, b)
        if q:
            t = q[0]
            if q[1] is not None and q[1] > 0.12:
                p -= 1; motivos.append(f"musica o efectos fuertes en el silencio (rms {q[1]:.2f})")
    # YouTube Studio se edita al segundo: premiar si un segundo entero cae dentro del silencio
    seg = math.ceil(a) if b > a else None
    if seg is not None and seg <= b:
        p += 0.5; t_studio = float(seg)
    else:
        t_studio = None
    return round(p, 2), motivos, bloqueos, t, t_studio


def cantidad_objetivo(total, intervalo=INTERVALO):
    if total < 480:
        return 0
    util = total - MIN_INICIO - MIN_FINAL
    return max(1, int(util // intervalo)) if util > 0 else 1


def elegir(cands, k, total, separacion=MIN_SEPARACION):
    """Programacion dinamica: hasta k pausas validas, separadas, con el mayor puntaje y repartidas parejo."""
    cands = sorted(cands, key=lambda c: c["tiempo_s"])
    n = len(cands)
    if not n or not k:
        return []
    ideal = (total - MIN_INICIO - MIN_FINAL) / (k + 1) if k else 0
    def valor(c): return c["puntaje"]
    best = {}  # (j, m) -> (valor, camino)
    for j, c in enumerate(cands):
        best[(j, 1)] = (valor(c) - 0.004 * abs(c["tiempo_s"] - (MIN_INICIO + ideal)), [j])
        for m in range(2, k + 1):
            mejor = None
            for i in range(j):
                if (i, m - 1) not in best: continue
                d = c["tiempo_s"] - cands[i]["tiempo_s"]
                if d < separacion: continue
                v = best[(i, m - 1)][0] + valor(c) - 0.004 * abs(d - ideal)
                if mejor is None or v > mejor[0]:
                    mejor = (v, best[(i, m - 1)][1] + [j])
            if mejor: best[(j, m)] = mejor
    # prefiere mas pausas solo si todas son buenas (cada una ya supero el umbral)
    for m in range(k, 0, -1):
        opciones = [v for (j, mm), v in best.items() if mm == m]
        if opciones:
            return [cands[j] for j in max(opciones, key=lambda x: x[0])[1]]
    return []


def planificar(proyecto, audio_final=None, fps=FPS, intervalo=INTERVALO, separacion=MIN_SEPARACION):
    escenas, total = linea_de_tiempo(proyecto)
    audio = Audio(audio_final) if audio_final else None
    validos, descartes = [], []
    for prev, sig in zip(escenas, escenas[1:]):
        p, motivos, bloqueos, t, t_studio = evaluar_corte(prev, sig, total, audio)
        info = {"tiempo_s": round(t, 3), "escena_antes": prev["i"], "escena_despues": sig["i"],
                "texto_antes": prev["texto"][-90:], "texto_despues": sig["texto"][:90],
                "silencio_s": round(sig["voz_ini"] - prev["voz_fin"], 3), "puntaje": p}
        if bloqueos:
            if prev["fin"] >= MIN_INICIO and prev["fin"] <= total - MIN_FINAL:
                descartes.append({**info, "bloqueos": bloqueos})
        elif p < UMBRAL:
            descartes.append({**info, "bloqueos": [f"puntaje bajo ({p} < {UMBRAL})"], "motivos": motivos})
        else:
            validos.append({**info, "motivos": motivos, "tiempo_studio_s": t_studio})
    k = cantidad_objetivo(total, intervalo)
    elegidas = elegir(validos, k, total, separacion)
    pausas = []
    for n, c in enumerate(elegidas, 1):
        ts = c.pop("tiempo_studio_s")
        pausas.append({"n": n, **c, "tiempo_hms": hms(c["tiempo_s"]), "frame": int(round(c["tiempo_s"] * fps)),
                       "tiempo_studio": hms(ts) if ts is not None else hms(c["tiempo_s"]),
                       "nota_studio": None if ts is not None else
                       "el silencio no contiene un segundo entero: en Studio usar el cuadro exacto (frame)"})
    return {"duracion_s": round(total, 3), "duracion_hms": hms(total), "fps": fps,
            "elegible_midroll": total >= 480, "pausas_objetivo": k, "pausas": pausas,
            "cortes_validos": len(validos), "cortes_descartados": len(descartes),
            "descartes_ejemplo": sorted(descartes, key=lambda d: -d["puntaje"])[:8],
            "reglas": {"inicio_protegido_s": MIN_INICIO, "final_protegido_s": MIN_FINAL,
                       "separacion_minima_s": separacion, "intervalo_objetivo_s": intervalo, "umbral": UMBRAL}}


def ritmo(proyecto):
    """Señales de relleno: palabras por minuto, silencios largos y frases repetidas."""
    escenas, total = linea_de_tiempo(proyecto)
    palabras = sum(len(e["texto"].split()) for e in escenas)
    ppm = palabras / (total / 60) if total else 0
    huecos = [round(b["voz_ini"] - a["voz_fin"], 2) for a, b in zip(escenas, escenas[1:])
              if b["voz_ini"] - a["voz_fin"] > 2.5 and not b["e"].get("capitulo") and not a["e"].get("silencio")]
    return {"palabras": palabras, "palabras_por_minuto": round(ppm, 1), "silencios_largos": len(huecos),
            "segundos_en_silencios_largos": round(sum(huecos), 1)}


if __name__ == "__main__":
    import sys
    pr = json.load(open(sys.argv[1], encoding="utf-8"))
    print(json.dumps(planificar(pr, sys.argv[2] if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1))
