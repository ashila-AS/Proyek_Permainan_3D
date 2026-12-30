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

# CETAKAN KOIN: dua lempeng batu kapur bercetakan koin
NAMA = "cetakan_koin"

batu = bahan("batu_kapur", (0.48, 0.44, 0.34, 1), 0.0, 0.95)
cekung = bahan("cekungan", (0.14, 0.12, 0.08, 1), 0.0, 0.9)
timbul = bahan("ukiran_batu", (0.60, 0.56, 0.43, 1), 0.0, 0.9)
alas = bahan("alas_kain", (0.025, 0.012, 0.05, 1), 0.0, 0.9)

# Alas display
balok((0.46, 0.34, 0.03), (0, 0, 0.015), alas, tumpul=0.01)

# Penyangga miring supaya ukiran terlihat dari depan
MIRING = math.radians(55)


def di_lempeng(cx, u, v, t):
    return (cx + u,
            v * math.cos(MIRING) - t * math.sin(MIRING),
            0.135 + v * math.sin(MIRING) + t * math.cos(MIRING))


for nomor, cx in enumerate((-0.108, 0.108)):
    balok((0.19, 0.24, 0.040), di_lempeng(cx, 0, 0, 0), batu, (MIRING, 0, 0), 0.012)
    balok((0.12, 0.08, 0.10), (cx, 0.060, 0.070), alas)

    # Cekungan koin
    bola((0.070, 0.070, 0.004), di_lempeng(cx, 0, 0.010, 0.020), cekung, (MIRING, 0, 0), 4)

    for r in (0.070, 0.052):
        garis([di_lempeng(cx, r * math.cos(2 * math.pi * i / 36), 0.010 + r * math.sin(2 * math.pi * i / 36), 0.024)
               for i in range(37)], 0.004, timbul)

    # Lubang segi enam
    garis([di_lempeng(cx, 0.022 * math.cos(math.pi * i / 3), 0.010 + 0.022 * math.sin(math.pi * i / 3), 0.025)
           for i in range(7)], 0.0045, timbul)

    if nomor == 0:
        # Motif lekuk
        for k in range(6):
            a = math.pi * k / 3 + math.pi / 6
            titik = []
            for i in range(9):
                r = 0.028 + 0.020 * i / 8
                s = a + 0.22 * math.sin(i / 8 * 2 * math.pi)
                titik.append(di_lempeng(cx, r * math.cos(s), 0.010 + r * math.sin(s), 0.025))
            garis(titik, 0.0035, timbul)
    else:
        # Motif titik
        for k in range(14):
            a = 2 * math.pi * k / 14
            bola((0.005, 0.005, 0.004), di_lempeng(cx, 0.040 * math.cos(a), 0.010 + 0.040 * math.sin(a), 0.025),
                 timbul, detail=1)

    # Saluran tuang logam
    garis([di_lempeng(cx, 0, 0.082, 0.022), di_lempeng(cx, 0, 0.116, 0.022)], 0.007, cekung)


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
nama = "cetakan_koin" 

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

