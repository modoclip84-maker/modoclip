"""Escenario 3D reutilizable para fondos de Pato Clip (Blender en modo consola, sin GPU).
Renderiza un fondo 1920x1080 (piso + pared + luz suave) a PNG, para usar como `fondo` en Remotion.
Uso: blender -b -P herramientas/blender_escenario.py -- salida.png [color_pared_hex] [muestras]
Motor EEVEE no anda sin GPU en la nube: se usa Cycles en CPU (denoise si el build lo trae)."""
import sys, bpy
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
salida = args[0] if args else "/tmp/escenario.png"
hexcol = (args[1] if len(args) > 1 else "9fd3f0").lstrip("#")
muestras = int(args[2]) if len(args) > 2 else 32
col = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
esc.render.engine = "CYCLES"; esc.cycles.device = "CPU"; esc.cycles.samples = muestras
# el Blender de apt (Ubuntu) viene sin OpenImageDenoise: denoise solo si existe
esc.cycles.use_denoising = bool(getattr(bpy.app.build_options, "openimagedenoise", False))
if not esc.cycles.use_denoising: esc.cycles.samples = max(muestras, 64)
esc.render.resolution_x, esc.render.resolution_y, esc.render.resolution_percentage = 1920, 1080, 100
esc.render.image_settings.file_format = "PNG"; esc.render.filepath = salida
esc.view_settings.view_transform = "Standard"  # colores planos, coherentes con el estilo 2D

def material(nombre, rgba):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    return m

bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
bpy.context.object.data.materials.append(material("piso", (0.55, 0.42, 0.32, 1)))
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 10), rotation=(1.5708, 0, 0))
bpy.context.object.data.materials.append(material("pared", col))
bpy.ops.object.light_add(type="AREA", location=(0, -4, 8)); luz = bpy.context.object
luz.data.energy = 2500; luz.data.size = 10
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
bpy.ops.object.camera_add(location=(0, -14, 3.2), rotation=(1.48, 0, 0)); esc.camera = bpy.context.object
bpy.ops.render.render(write_still=True)
print("ok", salida)
