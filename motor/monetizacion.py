"""Optimizacion de monetizacion de los videos horizontales de Pato Clip (YouTube, 1920x1080).

Uso:
  python3 motor/monetizacion.py estudio/public/proyectos/NOMBRE/proyecto.json \
      [--video out/NOMBRE_final.mp4] [--salida carpeta] [--registrar]

Escribe en la carpeta del proyecto (o --salida):
  pausas_publicitarias.json   tiempos exactos de cada pausa + verificaciones (duracion, derechos,
                              originalidad, estado del canal) y `listo_para_monetizar`
  pausas_youtube_studio.txt   lo mismo en texto, para cargarlo a mano en YouTube Studio
--video: el MP4 final masterizado; con el se elige el punto mas quieto del audio real dentro del silencio.
--registrar: despues de publicar, guarda las huellas del guion en docs/historial_videos.json.

Politica (permanente, ver docs/MONETIZACION.md): 10 a 15 minutos sin relleno; nunca cortar un chiste,
un dialogo ni un momento clave; entretenimiento y retencion primero; todo recurso con derechos
comerciales; nada repetitivo ni producido en masa."""
import argparse, datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pausas, derechos, originalidad  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTADO_CANAL = os.path.join(RAIZ, "docs", "estado_canal.json")
DUR_MIN, DUR_MAX = 600, 900           # 10 a 15 minutos
PPM_MIN = 95                           # palabras por minuto sobre el total; por debajo se siente estirado


def revisar_duracion(proyecto):
    plan_total = sum(float(e["duracion"]) for e in proyecto["escenas"])
    r = pausas.ritmo(proyecto)
    avisos = []
    if plan_total < DUR_MIN:
        avisos.append(f"dura {pausas.hms(plan_total)}: faltan {int(DUR_MIN - plan_total)} s para 10 min. "
                      "Sumar beats de historia (otra escalada, un giro, una subtrama), nunca silencios, repeticiones ni intros.")
    if plan_total > DUR_MAX:
        avisos.append(f"dura {pausas.hms(plan_total)}: sobran {int(plan_total - DUR_MAX)} s. Recortar las escenas mas flojas.")
    if r["palabras_por_minuto"] and r["palabras_por_minuto"] < PPM_MIN:
        avisos.append(f"ritmo lento ({r['palabras_por_minuto']} palabras/min < {PPM_MIN}): posible relleno")
    if r["silencios_largos"]:
        avisos.append(f"{r['silencios_largos']} silencios de mas de 2,5 s ({r['segundos_en_silencios_largos']} s en total) "
                      "sin cambio de acto: revisar que no sean relleno")
    return {"ok": DUR_MIN <= plan_total <= DUR_MAX and not any("relleno" in a for a in avisos),
            "duracion_s": round(plan_total, 2), "rango_s": [DUR_MIN, DUR_MAX], **r, "avisos": avisos}


def estado_canal():
    if not os.path.exists(ESTADO_CANAL):
        return {"verificado": False, "nota": "sin verificar: correr la verificacion del canal (docs/MONETIZACION.md)"}
    return json.load(open(ESTADO_CANAL, encoding="utf-8"))


def instrucciones_studio(plan):
    return [
        "YouTube Studio > Contenido > el video > Monetizacion (requiere estar en el Programa de Socios con anuncios).",
        "Activar anuncios: pre-roll y post-roll los decide YouTube; en 'Anuncios durante el video (mid-roll)' entrar a 'Administrar'.",
        "Desactivar 'Colocacion automatica' para que YouTube no meta pausas en medio de un chiste.",
        "'+ Pausa publicitaria' y escribir cada tiempo de la lista (tiempo_studio). Si Studio pide cuadro exacto, usar 'frame'.",
        f"Cargar las {len(plan['pausas'])} pausas, revisar en la linea de tiempo que cada marca caiga en el silencio y Guardar.",
    ]


def analizar(proyecto, nombre, video=None):
    plan = pausas.planificar(proyecto, video)
    dur = revisar_duracion(proyecto)
    der = derechos.verificar(proyecto)
    ori = originalidad.revisar(proyecto, nombre)
    canal = estado_canal()
    motivos_no = []
    if not dur["ok"]: motivos_no.append("duracion o ritmo fuera de la politica")
    if not der["ok"]: motivos_no.append("recursos sin derechos comerciales confirmados")
    if not ori["ok"]: motivos_no.append("contenido demasiado parecido a videos anteriores")
    if not plan["elegible_midroll"]: motivos_no.append("menos de 8 min: YouTube no permite mid-rolls")
    if not canal.get("monetizacion_activa"): motivos_no.append("el canal todavia no tiene anuncios habilitados")
    return {
        "version": "1.0", "generado": datetime.datetime.now().isoformat(timespec="seconds"),
        "video": nombre, "titulo": proyecto.get("titulo"), "audio_analizado": bool(video),
        **plan,
        "configuracion": {"modo": "manual en YouTube Studio",
                          "por_que": "ni la integracion vidIQ ni la YouTube Data API permiten crear pausas publicitarias; "
                                     "solo se cargan a mano en YouTube Studio",
                          "colocacion_automatica": "desactivada (puede cortar chistes)",
                          "pasos": instrucciones_studio(plan)},
        "verificaciones": {"duracion": dur, "derechos": der, "originalidad": ori, "canal": canal},
        "listo_para_monetizar": not motivos_no, "pendientes": motivos_no,
    }


def texto_studio(r):
    l = [f"PAUSAS PUBLICITARIAS - {r['titulo']} ({r['duracion_hms']})", ""]
    if not r["pausas"]:
        l.append("Sin pausas: " + ("el video dura menos de 8 min." if not r["elegible_midroll"]
                                   else "no hay cortes naturales seguros; mejor sin mid-rolls que cortar un chiste."))
    for p in r["pausas"]:
        l.append(f"{p['n']}. {p['tiempo_studio']}   (exacto {p['tiempo_s']:.3f} s, cuadro {p['frame']} a {r['fps']} fps)")
        l.append(f"   antes:   ...{p['texto_antes'][-60:]}")
        l.append(f"   despues: {p['texto_despues'][:60]}...")
        l.append(f"   por que: {'; '.join(p['motivos'][:3])}")
    l += ["", "Como cargarlas:"] + [f"- {s}" for s in r["configuracion"]["pasos"]]
    l += ["", "LISTO PARA MONETIZAR: " + ("SI" if r["listo_para_monetizar"] else "NO -> " + "; ".join(r["pendientes"]))]
    for b in r["verificaciones"]["derechos"]["bloquean"]:
        l.append(f"  derechos: {b['recurso']} ({b['estado']}) {b.get('nota') or ''}")
    for a in r["verificaciones"]["duracion"]["avisos"] + r["verificaciones"]["originalidad"]["avisos"] + r["verificaciones"]["originalidad"]["bloqueos"]:
        l.append(f"  aviso: {a}")
    return "\n".join(l) + "\n"


def guardar(r, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    j = os.path.join(carpeta, "pausas_publicitarias.json")
    json.dump(r, open(j, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(carpeta, "pausas_youtube_studio.txt"), "w", encoding="utf-8").write(texto_studio(r))
    return j


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("proyecto"); ap.add_argument("--video"); ap.add_argument("--salida"); ap.add_argument("--nombre")
    ap.add_argument("--registrar", action="store_true"); ap.add_argument("--premisa")
    a = ap.parse_args(argv)
    proyecto = json.load(open(a.proyecto, encoding="utf-8"))
    nombre = a.nombre or os.path.basename(os.path.dirname(os.path.abspath(a.proyecto)))
    r = analizar(proyecto, nombre, a.video)
    j = guardar(r, a.salida or os.path.dirname(os.path.abspath(a.proyecto)))
    print(f"{len(r['pausas'])} pausas ({', '.join(p['tiempo_studio'] for p in r['pausas']) or '-'}) en {r['duracion_hms']} -> {j}")
    print("listo para monetizar: " + ("si" if r["listo_para_monetizar"] else "no (" + "; ".join(r["pendientes"]) + ")"))
    if a.registrar:
        n = originalidad.registrar(proyecto, nombre, premisa=a.premisa)
        print(f"huellas registradas ({n} videos en el historial)")
    return r


if __name__ == "__main__":
    main()
