"""Control de derechos para monetizar: cada recurso que usa un video (voz, musica, efectos,
fondos, clips, fuentes, el pato) tiene que figurar en docs/licencias.json con una licencia que
permita uso comercial en YouTube. Lo que no figura, o figura como "revisar"/"no", bloquea
`listo_para_monetizar` hasta que el dueño lo resuelva.

docs/licencias.json:
  {"recursos": {"<clave>": {"tipo": ..., "licencia": ..., "monetizable": "si"|"no"|"revisar",
                            "fuente": ..., "nota": ...}},
   "patrones": [{"patron": "sfx/motor_*", "clave": "<clave>"}]}
La clave de un archivo es su ruta relativa a estudio/public (como la usa proyecto.json)."""
import fnmatch, json, os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRO = os.path.join(RAIZ, "docs", "licencias.json")
FIJOS = [("pato", "personaje"), ("motor", "animacion"), ("remotion", "render"), ("fuente:Anton-Regular.ttf", "fuente")]


def cargar(ruta=REGISTRO):
    if not os.path.exists(ruta):
        return {"recursos": {}, "patrones": []}
    return json.load(open(ruta, encoding="utf-8"))


def recursos_del_proyecto(proyecto):
    """Lista (clave, tipo, ruta) de todo lo que el render va a usar."""
    out = [(c, t, None) for c, t in FIJOS]
    voz = proyecto.get("voz")
    if voz:
        out.append((proyecto.get("voz_origen") or "voz:desconocida", "voz", voz))
    if proyecto.get("musica"):
        out.append((proyecto["musica"], "musica", proyecto["musica"]))
    for e in proyecto.get("escenas", []):
        for campo, tipo in (("sfx", "efecto"), ("fondo", "fondo"), ("video", "clip")):
            v = e.get(campo)
            if v:
                out.append((v, tipo, v))
    vistos, unicos = set(), []
    for r in out:
        if r[0] not in vistos:
            vistos.add(r[0]); unicos.append(r)
    return unicos


def _buscar(clave, reg):
    rec = reg.get("recursos", {})
    if clave in rec:
        return clave, rec[clave]
    base = os.path.basename(clave)
    for p in reg.get("patrones", []):
        if fnmatch.fnmatch(clave, p["patron"]) or fnmatch.fnmatch(base, p["patron"]):
            return p["clave"], rec.get(p["clave"])
    return None, None


def verificar(proyecto, reg=None):
    reg = reg or cargar()
    items, bloquean = [], []
    for clave, tipo, ruta in recursos_del_proyecto(proyecto):
        k, info = _buscar(clave, reg)
        estado = (info or {}).get("monetizable", "sin registro")
        item = {"recurso": clave, "tipo": tipo, "registro": k, "estado": estado,
                "licencia": (info or {}).get("licencia"), "nota": (info or {}).get("nota")}
        items.append(item)
        if estado != "si":
            bloquean.append(item)
    return {"ok": not bloquean, "recursos": items, "bloquean": bloquean,
            "accion": None if not bloquean else
            "Registrar en docs/licencias.json la licencia de cada recurso que bloquea (o reemplazarlo por uno propio/con licencia comercial) antes de activar anuncios."}
