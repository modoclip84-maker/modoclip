"""Control contra contenido repetitivo o "producido en masa" (politica de contenido inautentico de
YouTube, julio 2025): compara el guion con los videos ya publicados y revisa que el video no sea
una plantilla repetida.

Huellas en docs/historial_videos.json (solo huellas numericas y la estructura, no el guion):
  [{"nombre", "fecha", "titulo", "huellas": [int...], "estructura": [...], "premisa": ...}]"""
import datetime, hashlib, json, os, re, unicodedata
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORIAL = os.path.join(RAIZ, "docs", "historial_videos.json")
N = 5                       # largo de los fragmentos que se comparan (palabras)
ALERTA, BLOQUEO = 0.20, 0.40


def _norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-zñ0-9]+", re.sub(r"[*_]", "", t))


def huellas(frases, n=N):
    pal = [w for f in frases for w in _norm(f)]
    return sorted({int(hashlib.md5(" ".join(pal[i:i + n]).encode()).hexdigest()[:8], 16)
                   for i in range(max(0, len(pal) - n + 1))})


def estructura(proyecto):
    return [e.get("momento") or "-" for e in proyecto.get("escenas", [])]


def _jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / max(1, min(len(a), len(b)))


def _seq_sim(a, b):
    """Parecido de la secuencia de momentos (solo si los dos videos estan etiquetados)."""
    if not a or not b or all(x == "-" for x in a) or all(x == "-" for x in b):
        return None
    ga = [x for i, x in enumerate(a) if x != "-" and (i == 0 or x != a[i - 1])]
    gb = [x for i, x in enumerate(b) if x != "-" and (i == 0 or x != b[i - 1])]
    m = [[0] * (len(gb) + 1) for _ in range(len(ga) + 1)]
    for i in range(len(ga)):
        for j in range(len(gb)):
            m[i + 1][j + 1] = m[i][j] + 1 if ga[i] == gb[j] else max(m[i][j + 1], m[i + 1][j])
    return m[-1][-1] / max(1, max(len(ga), len(gb)))


def cargar_historial(ruta=HISTORIAL):
    return json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else []


def revisar(proyecto, nombre=None, historial=None):
    frases = [e.get("texto", "") for e in proyecto.get("escenas", [])]
    avisos, bloqueos = [], []
    # 1) repeticion dentro del mismo video
    norm = [" ".join(_norm(f)) for f in frases if _norm(f)]
    rep = [f for f, c in Counter(norm).items() if c > 1 and len(f.split()) >= 4]
    if rep:
        avisos.append(f"{len(rep)} frase(s) repetidas dentro del video: {rep[:3]}")
    pal = [w for f in frases for w in _norm(f)]
    tri = Counter(tuple(pal[i:i + 4]) for i in range(len(pal) - 3))
    muletillas = [" ".join(k) for k, c in tri.items() if c >= 4]
    if muletillas:
        avisos.append(f"formulas que se repiten 4+ veces: {muletillas[:3]}")
    # 2) video armado con la plantilla por defecto (sin dirección de escena)
    esc = proyecto.get("escenas", [])
    if esc:
        dirigidas = sum(1 for e in esc if e.get("momento") or e.get("fondo") or e.get("video") or e.get("capitulo"))
        if dirigidas / len(esc) < 0.3:
            avisos.append("menos del 30% de las escenas tiene direccion propia (momento/fondo/clip): se ve como plantilla; "
                          "dirigir escenas con escenas.json")
        fondos = {e.get("fondo") or e.get("video") or tuple(e.get("color") or []) for e in esc}
        if len(esc) > 20 and len(fondos) < 4:
            avisos.append(f"solo {len(fondos)} fondos distintos en {len(esc)} escenas: poca variacion visual")
    # 3) comparacion con lo ya publicado
    h = huellas(frases); est = estructura(proyecto)
    parecidos = []
    for v in historial if historial is not None else cargar_historial():
        if nombre and v.get("nombre") == nombre:
            continue
        texto = _jaccard(h, v.get("huellas", []))
        es = _seq_sim(est, v.get("estructura"))
        if texto >= ALERTA or (es is not None and es >= 0.85):
            parecidos.append({"video": v.get("nombre"), "texto_compartido": round(texto, 2),
                              "estructura": None if es is None else round(es, 2)})
            if texto >= BLOQUEO:
                bloqueos.append(f"comparte {texto:.0%} del texto con '{v.get('nombre')}'")
            else:
                avisos.append(f"se parece a '{v.get('nombre')}' (texto {texto:.0%}, estructura {es})")
    return {"ok": not bloqueos, "avisos": avisos, "bloqueos": bloqueos, "parecidos": parecidos,
            "regla": "Cada video: premisa, situacion y desenlace nuevos; el pato no puede repetir la misma historia con el mismo final."}


def registrar(proyecto, nombre, titulo=None, premisa=None, ruta=HISTORIAL):
    hist = [v for v in cargar_historial(ruta) if v.get("nombre") != nombre]
    hist.append({"nombre": nombre, "fecha": datetime.date.today().isoformat(), "titulo": titulo or proyecto.get("titulo"),
                 "premisa": premisa, "estructura": estructura(proyecto),
                 "huellas": huellas([e.get("texto", "") for e in proyecto.get("escenas", [])])})
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    json.dump(hist, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    return len(hist)
