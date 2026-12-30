import bpy
import bmesh
import math
import os

# GANTI dengan lokasi folder repo di laptopmu
FOLDER_REPO = r"C:\GANTI\Proyek_Permainan_3D"


# Bersihkan scene
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(
        obj,
        do_unlink=True
    )

for mesh in list(bpy.data.meshes):
    bpy.data.meshes.remove(mesh)

for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)


def bahan(nama, warna, metalik=0.0, kasar=0.6):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = warna
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Metallic"].default_value = metalik
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Alpha"].default_value = warna[3]
    return mat


def selesai(nama, mat=None):
    obj = bpy.context.active_object
    obj.name = nama

    if mat:
        obj.data.materials.append(mat)

    bpy.ops.object.transform_apply(
        location=True,
        rotation=True,
        scale=True
    )
    return obj


NAMA = "kotak_pajangan"

kayu = bahan(
    "kayu_gelap",
    (0.12, 0.05, 0.02, 1),
    0.0,
    0.4
)

emas = bahan(
    "emas_pudar",
    (0.55, 0.38, 0.12, 1),
    0.6,
    0.4
)

# Angka keempat (0.2) membuat kaca tembus pandang
kaca = bahan(
    "kaca",
    (0.6, 0.75, 0.9, 0.2),
    0.0,
    0.05
)

if hasattr(kaca, "surface_render_method"):
    kaca.surface_render_method = 'BLENDED'
else:
    kaca.blend_method = 'BLEND'

bagian = []


def balok(nama, ukuran, posisi, mat):
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=posisi
    )
    bpy.context.active_object.scale = ukuran
    obj = selesai(nama, mat)
    bagian.append(obj)
    return obj


# Alas (permukaan atasnya di 0.05 m)
balok("alas", (0.52, 0.52, 0.05), (0, 0, 0.025), kayu)

# Sisi kaca
balok("sisi_depan", (0.47, 0.01, 0.6), (0, -0.24, 0.35), kaca)
balok("sisi_belakang", (0.47, 0.01, 0.6), (0, 0.24, 0.35), kaca)
balok("sisi_kiri", (0.01, 0.47, 0.6), (-0.24, 0, 0.35), kaca)
balok("sisi_kanan", (0.01, 0.47, 0.6), (0.24, 0, 0.35), kaca)

# Tiang sudut
for x in (-0.24, 0.24):
    for y in (-0.24, 0.24):
        balok("tiang", (0.025, 0.025, 0.6), (x, y, 0.35), emas)

# Penutup
balok("penutup", (0.52, 0.52, 0.04), (0, 0, 0.67), kayu)


# Gabungkan jadi satu objek
bpy.ops.object.select_all(action='DESELECT')

for obj in bagian:
    obj.select_set(True)

bpy.context.view_layer.objects.active = bagian[0]

if len(bagian) > 1:
    bpy.ops.object.join()

hasil = bpy.context.active_object
hasil.name = NAMA


# Ekspor ke GLB
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "kotak_pajangan" 

os.makedirs(folder_glb, exist_ok=True)

bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        obj.select_set(True)

bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, nama + ".glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)

