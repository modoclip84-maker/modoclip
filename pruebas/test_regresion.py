"""Regresion: el pato sin rig, y con el rig de la version anterior, debe salir identico pixel a pixel.
Uso: python3 pruebas/test_regresion.py RUTA_MOTOR_ANTERIOR"""
import sys, importlib.util, math, os
import numpy as np
prev_dir = sys.argv[1]; sys.argv = ["x", "nosubs"]
def cargar(nombre, carpeta):
    sys.path.insert(0, carpeta)
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(carpeta, "anim.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); sys.path.pop(0); return m
nuevo = cargar("anim_nuevo", os.path.join(os.path.dirname(__file__), "..", "motor"))
viejo = cargar("anim_viejo", prev_dir)
casos = [dict(pose=p, mouth=m, brow=b, t=t) for p in ("stand", "press", "thumbs", "float", "cling", "sit", "flat", "run", "point", "jump")
         for m, b, t in ((0, 0, 0.3), (0.7, 1, 1.1))]
rig = dict(lean=3, bob=4, mirar=(0.4, 0.1), asomar=0.6, cabeza=4,
           brazos={"der": {"mano": (440, 500), "ang": 0.2, "grip": 0.6, "ancho": 60}, "izq": {"mano": (220, 560), "grip": 1.0, "ancho": 4}})
casos += [dict(pose="stand", t=t, rig=rig) for t in (0.0, 0.7, 2.3)]
mal = 0
for c in casos:
    for body in ("panza", "palo"):
        a = np.asarray(nuevo.duck_layer(body=body, **c)); b = np.asarray(viejo.duck_layer(body=body, **c))
        if not np.array_equal(a, b):
            mal += 1; print("DIFERENTE", body, {k: v for k, v in c.items() if k != "rig"}, "rig" in c, int((a != b).any(-1).sum()), "px")
print(f"{len(casos) * 2 - mal}/{len(casos) * 2} casos identicos")
sys.exit(1 if mal else 0)
