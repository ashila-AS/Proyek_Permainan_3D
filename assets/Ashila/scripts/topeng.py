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

# TOPENG: muka merah, mata melotot, mahkota, kumis
NAMA = "topeng"

merah = bahan("merah", (0.42, 0.025, 0.008, 1), 0.0, 0.35)
hitam = bahan("hitam", (0.008, 0.006, 0.005, 1), 0.0, 0.6)
putih = bahan("putih_gading", (0.75, 0.68, 0.50, 1), 0.0, 0.4)
emas = bahan("emas", (0.45, 0.26, 0.05, 1), 0.7, 0.4)


# Posisi y pada permukaan depan wajah
def depan(x, z, lebih=0.0):
    isi = 1 - (x / 0.14) ** 2 - ((z - 0.27) / 0.18) ** 2
    return -0.075 * math.sqrt(max(isi, 0.02)) - lebih


def di_wajah(x, z, lebih=0.003):
    return (x, depan(x, z, lebih), z)


bola((0.14, 0.075, 0.18), (0, 0, 0.27), merah, detail=4)

for s in (1, -1):
    # Mata: putih, iris merah, pupil hitam
    x = s * 0.052
    y = depan(x, 0.30)
    bola((0.032, 0.014, 0.029), (x, y, 0.30), putih, detail=3)
    bola((0.016, 0.006, 0.016), (x, y - 0.013, 0.30), merah)
    bola((0.007, 0.004, 0.007), (x, y - 0.018, 0.30), hitam)
    garis(
        [(x + 0.035 * math.cos(i / 16 * 2 * math.pi),
          y - 0.008,
          0.30 + 0.032 * math.sin(i / 16 * 2 * math.pi)) for i in range(17)],
        0.004,
        hitam
    )

    # Alis
    garis(
        [di_wajah(s * a, b, 0.006) for a, b in
         ((0.012, 0.330), (0.040, 0.348), (0.075, 0.346), (0.102, 0.322))],
        0.007,
        hitam
    )

    # Kumis
    kumis = ((0.005, 0.232), (0.040, 0.236), (0.072, 0.222), (0.098, 0.232))
    garis([di_wajah(s * a, b, 0.014) for a, b in kumis], 0.013, hitam)

# Hidung
batang((0, -0.068, 0.315), (0, -0.108, 0.258), 0.012, 0.022, merah, 8)
for s in (1, -1):
    bola((0.018, 0.016, 0.015), (s * 0.018, -0.088, 0.257), merah)

# Bibir
for z, lengkung in ((0.214, -0.008), (0.162, -0.018)):
    garis(
        [di_wajah(x / 100, z + lengkung * (1 - (x / 6) ** 2), 0.008)
         for x in range(-6, 7)],
        0.008,
        merah
    )

# Gigi
for i in range(-3, 4):
    x = i * 0.0145
    balok((0.012, 0.012, 0.020), (x, depan(x, 0.188, 0.001), 0.188), putih)

# Rambut ikal di atas dan janggut di bawah
for i in range(13):
    a = math.radians(20 + i * 140 / 12)
    bola((0.022, 0.028, 0.022),
         di_wajah(0.118 * math.cos(a), 0.27 + 0.130 * math.sin(a), 0.002),
         hitam, detail=1)

for i in range(11):
    a = math.radians(215 + i * 11)
    bola((0.020, 0.024, 0.020),
         di_wajah(0.108 * math.cos(a), 0.27 + 0.148 * math.sin(a), 0.002),
         hitam, detail=1)

# Mahkota
for z, tebal in ((0.404, 0.011), (0.430, 0.017), (0.456, 0.009)):
    rx = 0.125 - (z - 0.40) * 0.6
    garis(
        [(rx * math.cos(2 * math.pi * i / 32),
          0.066 * math.sin(2 * math.pi * i / 32),
          z) for i in range(33)],
        tebal,
        emas
    )

bola((0.10, 0.052, 0.040), (0, 0, 0.440), hitam, detail=3)

for x in (-0.066, -0.033, 0, 0.033, 0.066):
    bola((0.008, 0.008, 0.011), (x, -0.075 + x * x * 3, 0.431), merah, detail=1)

# Penyangga
putar([(0, 0), (0.08, 0), (0.08, 0.018), (0.02, 0.03), (0.012, 0.11), (0, 0.11)], hitam)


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
nama = "topeng"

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
