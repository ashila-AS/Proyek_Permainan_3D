import bpy
import os

# GANTI dengan lokasi folder repo di laptopmu
FOLDER_REPO = r"C:\GANTI\Proyek_Permainan_3D"


# 1. Bersihkan scene supaya skrip bisa dijalankan ulang
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(
        obj,
        do_unlink=True
    )

for mesh in list(bpy.data.meshes):
    bpy.data.meshes.remove(mesh)

for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)


# 2. Fungsi pembantu
def bahan(nama, warna, metalik, kasar):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Metallic"].default_value = metalik
    bsdf.inputs["Roughness"].default_value = kasar
    return mat


def rapikan(obj, nama, mat):
    obj.name = nama
    obj.data.materials.append(mat)

    # Tepi sedikit tumpul supaya tidak terlihat seperti kubus
    bevel = obj.modifiers.new(
        "bevel",
        "BEVEL"
    )
    bevel.width = 0.015
    bevel.segments = 2
    bpy.ops.object.modifier_apply(modifier=bevel.name)

    return obj


def balok(nama, ukuran, posisi, mat):
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=posisi
    )
    obj = bpy.context.active_object
    obj.scale = ukuran
    bpy.ops.object.transform_apply(
        location=True,
        rotation=True,
        scale=True
    )
    return rapikan(obj, nama, mat)


def silinder(nama, radius, tinggi, posisi, mat):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16,
        radius=radius,
        depth=tinggi,
        location=posisi
    )
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(
        location=True,
        rotation=True,
        scale=True
    )
    return rapikan(obj, nama, mat)


# 3. Warna sesuai tema GDD (emas pudar dan abu-biru)
emas = bahan(
    "emas_pudar",
    (0.55, 0.38, 0.12, 1),
    0.6,
    0.4
)

batu = bahan(
    "abu_biru",
    (0.18, 0.24, 0.34, 1),
    0.0,
    0.8
)


# 4. Bentuk pedestal (tinggi total 1.0 m)
alas = balok(
    "alas",
    (0.6, 0.6, 0.1),
    (0, 0, 0.05),
    emas
)

badan = silinder(
    "badan",
    0.2,
    0.8,
    (0, 0, 0.5),
    batu
)

dudukan = balok(
    "dudukan",
    (0.55, 0.55, 0.1),
    (0, 0, 0.95),
    emas
)


# 5. Gabungkan jadi satu objek bernama "pedestal"
bpy.ops.object.select_all(action='DESELECT')

for obj in (alas, badan, dudukan):
    obj.select_set(True)

bpy.context.view_layer.objects.active = alas
bpy.ops.object.join()

pedestal = bpy.context.active_object
pedestal.name = "pedestal"


# 6. Ekspor ke GLB
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "pedestal" 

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
