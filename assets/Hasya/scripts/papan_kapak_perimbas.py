import bpy
import math

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

def mat(name, color, metallic=0.0, roughness=0.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    return m

def box(name, loc, dims, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Soft plaque edge", "BEVEL")
        b.width = bevel
        b.segments = 3
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=b.name)
    return o

def label(body, loc, size, material):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.name = "Information lettering"
    o.data.body = body
    o.data.size = size
    o.data.align_x = "LEFT"
    o.data.extrude = 0.0004
    o.data.materials.append(material)
    return o

backing = mat("Dark walnut backing", (0.105, 0.047, 0.025), 0.08, 0.3)
stone_face = mat("Light limestone face", (0.78, 0.75, 0.67), 0.0, 0.66)
bronze = mat("Aged bronze edge", (0.37, 0.27, 0.15), 0.66, 0.28)
ink = mat("Charcoal lettering", (0.07, 0.075, 0.073), 0.02, 0.5)
box("Large plaque backing", (0, 0, 0.26), (0.94, 0.055, 0.52), backing, 0.025)
box("Large plaque face", (0, -0.032, 0.26), (0.89, 0.025, 0.47), stone_face, 0.015)
box("Bronze top rule", (0, -0.048, 0.47), (0.80, 0.009, 0.012), bronze, 0.003)
box("Bronze bottom rule", (0, -0.048, 0.055), (0.80, 0.009, 0.012), bronze, 0.003)
label("Kapak Perimbas", (-0.37, -0.051, 0.39), 0.046, ink)
label("Periode Paleolitikum  |  Batuan Keras", (-0.37, -0.051, 0.32), 0.034, ink)
teks = (
    "Berbentuk tidak beraturan dengan satu bagian tepi yang dipangkas \n"
    "hingga tajam. Bagian lainnya biasanya masih mempertahankan \n"
    "permukaan alami batu.\n\n"
    "Biasa digunakan untuk erimbas kayu, memotong, dan mengolah \n"
    "hasil buruan."
)

label(teks, (-0.37, -0.051, 0.25), 0.026, ink)

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
bpy.context.object.name = "Papan Keterangan Besar"
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")

# Miringkan untuk ditempel di atas pedestal (sudut dihitung dari bidang datar)
from mathutils import Matrix
MIRING = 30
papan = bpy.context.object
r = math.radians(MIRING - 90)
angkat = 0.0275 * abs(math.sin(r))
papan.data.transform(Matrix.Translation((0, 0, angkat)) @ Matrix.Rotation(r, 4, "X"))

# Ganjal segitiga di bawah papan
def belakang(z):
    return (0.0275 * math.cos(r) - z * math.sin(r), 0.0275 * math.sin(r) + z * math.cos(r) + angkat)

y0, z0 = belakang(0)
y1, z1 = belakang(0.44)
verts = [(x, y, z) for x in (-0.36, 0.36) for y, z in ((y0, 0), (y1, 0), (y1, z1))]
faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
mesh = bpy.data.meshes.new("Ganjal")
mesh.from_pydata(verts, [], faces)
mesh.materials.append(backing)
mesh.update()
ganjal = bpy.data.objects.new("Ganjal", mesh)
bpy.context.collection.objects.link(ganjal)
ganjal.select_set(True)
bpy.ops.object.join()