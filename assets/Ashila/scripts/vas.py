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

# VAS: kendi porselen putih biru
NAMA = "vas"

putih = bahan("porselen", (0.75, 0.76, 0.72, 1), 0.0, 0.2)
biru = bahan("biru_kobalt", (0.015, 0.04, 0.22, 1), 0.0, 0.25)

badan = [
    (0.000, 0.000), (0.085, 0.000), (0.090, 0.025), (0.125, 0.055),
    (0.148, 0.100), (0.150, 0.140), (0.135, 0.190), (0.095, 0.232),
    (0.050, 0.250), (0.040, 0.270), (0.040, 0.375), (0.050, 0.392),
    (0.078, 0.405), (0.074, 0.418), (0.035, 0.445), (0.028, 0.450),
    (0.028, 0.475), (0.016, 0.475), (0.016, 0.440), (0.000, 0.440)
]
putar(badan, putih)


def radius_di(z):
    for (r1, z1), (r2, z2) in zip(badan[1:], badan[2:]):
        if z1 <= z <= z2 and z2 > z1:
            return r1 + (r2 - r1) * (z - z1) / (z2 - z1)
    return 0.04


def di_badan(sudut, z, lebih=0.002):
    r = radius_di(z) + lebih
    return (r * math.cos(sudut), r * math.sin(sudut), z)


# Garis melingkar
for z in (0.035, 0.228, 0.248, 0.275, 0.372, 0.404):
    garis(
        [di_badan(2 * math.pi * i / 48, z) for i in range(49)],
        0.0028,
        biru
    )

# Garis pembatas panel dan bunga
tinggi_garis = [0.035 + i * 0.0137 for i in range(15)]

for n in range(6):
    batas = 2 * math.pi * n / 6
    garis(
        [di_badan(batas, z) for z in tinggi_garis],
        0.0025,
        biru
    )

    tengah = batas + math.pi / 6
    z_bunga = 0.130

    # Kelopak bunga
    for k in range(6):
        a = 2 * math.pi * k / 6
        z = z_bunga + 0.022 * math.sin(a)
        s = tengah + 0.022 * math.cos(a) / radius_di(z)
        bola((0.006, 0.012, 0.012), di_badan(s, z, -0.001), biru, (0, 0, s), 1)

    # Sulur atas dan bawah
    for arah in (1, -1):
        for samping in (1, -1):
            sulur = []
            for i in range(9):
                t = i / 8
                z = z_bunga + arah * (0.03 + 0.045 * t)
                geser = samping * 0.032 * math.sin(t * math.pi * 0.85)
                sulur.append(di_badan(tengah + geser / radius_di(z), z))
            garis(sulur, 0.0038, biru)

# Cerat samping
batang((-0.11, 0, 0.19), (-0.170, 0, 0.245), 0.030, 0.042, putih, 16)
bola((0.045, 0.045, 0.045), (-0.172, 0, 0.247), putih, detail=3)
batang((-0.175, 0, 0.260), (-0.195, 0, 0.318), 0.028, 0.012, putih, 16)
bola((0.018, 0.006, 0.014), (-0.172, -0.044, 0.247), biru)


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
nama = "vas"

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
