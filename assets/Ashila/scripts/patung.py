import bpy
import bmesh
import math
import os
from mathutils import Vector

# GANTI dengan lokasi folder repo di laptopmu
FOLDER_REPO = r"C:\GANTI\Proyek_Permainan_3D"


# Bersihkan scene
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(
        obj,
        do_unlink=True
    )

for kumpulan in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    for data in list(kumpulan):
        kumpulan.remove(data)

bagian = []


def bahan(nama, warna, metalik=0.0, kasar=0.6):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    mat.diffuse_color = warna
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Metallic"].default_value = metalik
    bsdf.inputs["Roughness"].default_value = kasar
    return mat


def simpan(obj, mat):
    obj.data.materials.append(mat)
    bpy.ops.object.transform_apply(
        location=True,
        rotation=True,
        scale=True
    )
    bagian.append(obj)
    return obj


def bola(skala, posisi, mat, putaran=(0, 0, 0), detail=2):
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=detail,
        radius=1,
        location=posisi,
        rotation=putaran
    )
    obj = bpy.context.active_object
    obj.scale = skala
    return simpan(obj, mat)


def balok(ukuran, posisi, mat, putaran=(0, 0, 0), tumpul=0.004):
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=posisi,
        rotation=putaran
    )
    obj = bpy.context.active_object
    obj.scale = ukuran
    simpan(obj, mat)

    if tumpul > 0:
        bevel = obj.modifiers.new(
            "bevel",
            "BEVEL"
        )
        bevel.width = tumpul
        bevel.segments = 2
        bpy.ops.object.modifier_apply(modifier=bevel.name)

    return obj


def batang(awal, akhir, radius_awal, radius_akhir, mat, sisi=10):
    awal = Vector(awal)
    akhir = Vector(akhir)
    arah = akhir - awal
    bpy.ops.mesh.primitive_cone_add(
        vertices=sisi,
        radius1=radius_awal,
        radius2=radius_akhir,
        depth=arah.length,
        location=(awal + akhir) / 2
    )
    obj = bpy.context.active_object
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = arah.to_track_quat('Z', 'Y')
    return simpan(obj, mat)


def garis(titik, tebal, mat):
    kurva = bpy.data.curves.new(
        "garis",
        'CURVE'
    )
    kurva.dimensions = '3D'
    kurva.bevel_depth = tebal
    kurva.bevel_resolution = 1
    kurva.use_fill_caps = True

    jalur = kurva.splines.new('POLY')
    jalur.points.add(len(titik) - 1)

    for i, (x, y, z) in enumerate(titik):
        jalur.points[i].co = (x, y, z, 1)

    obj = bpy.data.objects.new(
        "garis",
        kurva
    )
    bpy.context.collection.objects.link(obj)

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')

    obj = bpy.context.active_object
    obj.data.materials.clear()
    return simpan(obj, mat)


# Membentuk benda bulat dari garis samping: (radius, tinggi)
def putar(profil, mat, segmen=32):
    titik = []
    sisi = []

    for radius, tinggi in profil:
        for j in range(segmen):
            sudut = 2 * math.pi * j / segmen
            titik.append((
                radius * math.cos(sudut),
                radius * math.sin(sudut),
                tinggi
            ))

    for i in range(len(profil) - 1):
        for j in range(segmen):
            k = (j + 1) % segmen
            sisi.append((
                i * segmen + j,
                i * segmen + k,
                (i + 1) * segmen + k,
                (i + 1) * segmen + j
            ))

    mesh = bpy.data.meshes.new("putar")
    mesh.from_pydata(
        titik,
        [],
        sisi
    )

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(
        bm,
        verts=bm.verts,
        dist=0.0001
    )
    bmesh.ops.recalc_face_normals(
        bm,
        faces=bm.faces
    )
    bm.to_mesh(mesh)
    bm.free()

    mesh.materials.append(mat)
    obj = bpy.data.objects.new(
        "putar",
        mesh
    )
    bpy.context.collection.objects.link(obj)
    bagian.append(obj)
    return obj

# PATUNG: figurin perunggu duduk bersimpuh, tangan menyembah
NAMA = "patung"

perunggu = bahan("perunggu", (0.085, 0.068, 0.028, 1), 0.8, 0.45)
gelap = bahan("perunggu_gelap", (0.025, 0.020, 0.010, 1), 0.7, 0.55)

# Alas
balok((0.26, 0.19, 0.035), (0, 0, 0.0175), perunggu, tumpul=0.015)

# Kaki terlipat
for s in (1, -1):
    batang((s * 0.095, 0.045, 0.060), (s * 0.075, -0.055, 0.060), 0.036, 0.032, perunggu)
    batang((s * 0.075, -0.055, 0.058), (-s * 0.030, -0.070, 0.055), 0.030, 0.020, perunggu)
    bola((0.040, 0.040, 0.035), (s * 0.085, -0.040, 0.060), perunggu)

bola((0.085, 0.065, 0.045), (0, 0.020, 0.070), perunggu, detail=3)

# Badan
batang((0, 0.020, 0.070), (0, 0.010, 0.190), 0.058, 0.048, perunggu, 16)
bola((0.078, 0.050, 0.070), (0, 0.008, 0.220), perunggu, detail=3)

# Leher dan kepala
batang((0, 0.005, 0.265), (0, 0, 0.320), 0.026, 0.024, perunggu)
bola((0.056, 0.056, 0.066), (0, -0.002, 0.362), perunggu, detail=4)
bola((0.030, 0.030, 0.024), (0, 0.004, 0.420), perunggu)

# Wajah
for s in (1, -1):
    bola((0.011, 0.020, 0.030), (s * 0.058, 0.004, 0.350), perunggu)
    garis([(s * 0.008, -0.056, 0.376), (s * 0.022, -0.055, 0.381), (s * 0.038, -0.046, 0.376)], 0.0035, gelap)
    bola((0.010, 0.005, 0.004), (s * 0.022, -0.053, 0.366), gelap)

batang((0, -0.050, 0.372), (0, -0.066, 0.346), 0.006, 0.011, perunggu, 8)
bola((0.018, 0.006, 0.005), (0, -0.052, 0.326), gelap)

# Lengan
for s in (1, -1):
    bola((0.031, 0.030, 0.030), (s * 0.068, 0.006, 0.245), perunggu, detail=3)
    batang((s * 0.072, 0.005, 0.248), (s * 0.090, -0.020, 0.160), 0.025, 0.020, perunggu)
    bola((0.021, 0.021, 0.021), (s * 0.090, -0.020, 0.160), perunggu)
    batang((s * 0.090, -0.020, 0.160), (s * 0.012, -0.065, 0.200), 0.019, 0.013, perunggu)

    # Telapak dan jari
    batang((s * 0.012, -0.065, 0.195), (s * 0.006, -0.068, 0.235), 0.016, 0.014, perunggu)
    for i in range(3):
        x = s * (0.004 + i * 0.008)
        batang((x, -0.069, 0.230), (s * 0.002 + x * 0.3, -0.064, 0.278 - i * 0.006), 0.0045, 0.0035, perunggu, 8)


# Gabungkan jadi satu objek
bpy.ops.object.select_all(action='DESELECT')

for obj in bagian:
    obj.select_set(True)

bpy.context.view_layer.objects.active = bagian[0]
bpy.ops.object.join()

hasil = bpy.context.active_object
hasil.name = NAMA


# Ekspor ke GLB
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "patung" 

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

