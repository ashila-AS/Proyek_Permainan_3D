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

# CELENGAN: babi gerabah dengan tambalan dan retakan
NAMA = "celengan_majapahit"

terakota = bahan("terakota", (0.40, 0.15, 0.055, 1), 0.0, 0.85)
terang = bahan("terakota_muda", (0.55, 0.27, 0.11, 1), 0.0, 0.85)
tambal = bahan("tambalan", (0.30, 0.34, 0.24, 1), 0.0, 0.9)
gelap = bahan("retakan", (0.035, 0.015, 0.008, 1), 0.0, 1.0)

pusat = Vector((0.04, 0, 0.19))
ukuran = Vector((0.17, 0.13, 0.135))

bola(ukuran, pusat, terakota, detail=4)


def di_badan(a, b, lebih=0.001):
    a = math.radians(a)
    b = math.radians(b)
    return (pusat.x + (ukuran.x + lebih) * math.cos(b) * math.cos(a),
            pusat.y + (ukuran.y + lebih) * math.cos(b) * math.sin(a),
            pusat.z + (ukuran.z + lebih) * math.sin(b))


# Tambalan
for a, b, besar in ((-105, 45, 0.045), (-65, 15, 0.038), (90, 40, 0.045)):
    bola((besar, besar, besar * 0.25), di_badan(a, b, -0.007), tambal,
         (math.radians(90 - b), 0, math.radians(a + 90)), 1)

# Retakan
for jalur in (
    ((-125, 30), (-108, 20), (-100, 28), (-82, 12), (-68, 30), (-50, 22)),
    ((-108, 20), (-102, -5), (-112, -30)),
    ((-82, 12), (-78, -12), (-60, -25), (-40, -20)),
    ((-68, 30), (-75, 55), (-60, 75)),
):
    titik = []
    for (a1, b1), (a2, b2) in zip(jalur, jalur[1:]):
        for i in range(5):
            titik.append(di_badan(a1 + (a2 - a1) * i / 5, b1 + (b2 - b1) * i / 5))
    garis(titik, 0.0022, gelap)

# Kepala dan moncong
bola((0.090, 0.092, 0.085), (-0.115, 0, 0.185), terang, detail=4)
batang((-0.175, 0, 0.165), (-0.232, 0, 0.140), 0.048, 0.035, terang, 20)
batang((-0.228, 0, 0.142), (-0.244, 0, 0.135), 0.045, 0.045, terang, 20)

for s in (1, -1):
    # Lubang hidung, mata, telinga, pipi
    bola((0.004, 0.009, 0.009), (-0.245, s * 0.015, 0.135), gelap)
    bola((0.012, 0.012, 0.010), (-0.180, s * 0.064, 0.212), gelap)
    batang((-0.110, s * 0.065, 0.240), (-0.100, s * 0.095, 0.285), 0.032, 0.006, terakota, 8)
    bola((0.050, 0.030, 0.048), (-0.115, s * 0.065, 0.160), terang, detail=3)

    for i in range(2):
        r = 0.028 - i * 0.012
        garis(
            [(-0.115 + r * math.cos(k / 14 * 5.2), s * (0.095 + i * 0.001), 0.160 + r * math.sin(k / 14 * 5.2))
             for k in range(15)],
            0.0025,
            gelap
        )

    # Empat kaki
    for x in (-0.050, 0.130):
        batang((x, s * 0.070, 0.0), (x, s * 0.070, 0.095), 0.024, 0.036, terakota, 12)

# Lubang koin di punggung
balok((0.060, 0.012, 0.008), (0.04, 0, 0.325), gelap)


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
nama = "celengan_majapahit" 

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
