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

# KENDI: badan hijau segi enam, leher dan cerat kuningan
NAMA = "kendi_bulan_sabit"

hijau = bahan("glasir_hijau", (0.012, 0.085, 0.042, 1), 0.1, 0.2)
hijau_muda = bahan("hijau_relief", (0.045, 0.19, 0.095, 1), 0.1, 0.3)
kuningan = bahan("kuningan", (0.40, 0.24, 0.06, 1), 0.85, 0.35)
tanah = bahan("tanah_liat", (0.28, 0.15, 0.07, 1), 0.0, 0.9)
hitam = bahan("lubang", (0.004, 0.003, 0.002, 1), 0.0, 1.0)

putar([(0, 0), (0.118, 0), (0.124, 0.018), (0, 0.018)], tanah, 6)
putar([(0, 0.018), (0.124, 0.018), (0.152, 0.175), (0.142, 0.215), (0.100, 0.235), (0, 0.235)], hijau, 6)

# Relief bunga di enam sisi
for n in range(6):
    s = math.radians(30 + 60 * n)

    def titik(u, z):
        r = (0.124 + (z - 0.018) * 0.178) * math.cos(math.radians(30)) + 0.002
        return (r * math.cos(s) - u * math.sin(s),
                r * math.sin(s) + u * math.cos(s),
                z)

    bingkai = [(-0.045, 0.045), (0.045, 0.045), (0.052, 0.150), (0.030, 0.175),
               (-0.030, 0.175), (-0.052, 0.150), (-0.045, 0.045)]
    garis([titik(u, z) for u, z in bingkai], 0.0035, hijau_muda)
    garis([titik(u, z) for u, z in ((0, 0.055), (-0.008, 0.085), (0.004, 0.118))], 0.0035, hijau_muda)

    for k in range(6):
        a = math.radians(60 * k)
        bola((0.005, 0.010, 0.010),
             titik(0.015 * math.cos(a), 0.130 + 0.015 * math.sin(a)),
             hijau_muda, (0, 0, s), 1)

    for u, z in ((-0.022, 0.078), (0.018, 0.092)):
        bola((0.005, 0.017, 0.008), titik(u, z), hijau_muda, (0, 0, s), 1)

# Penutup bahu, leher, dan corong kuningan
putar([(0, 0.228), (0.128, 0.228), (0.132, 0.245), (0.100, 0.275), (0.060, 0.290),
       (0.052, 0.305), (0.040, 0.310), (0.038, 0.400), (0.048, 0.408),
       (0.098, 0.420), (0.103, 0.434), (0.075, 0.460), (0.032, 0.470),
       (0.032, 0.480), (0, 0.480)], kuningan)

putar([(0, 0.4805), (0.018, 0.4805), (0, 0.4815)], hitam)

for r, z in ((0.130, 0.245), (0.103, 0.272), (0.042, 0.315), (0.042, 0.395), (0.101, 0.433), (0.078, 0.459)):
    garis([(r * math.cos(2 * math.pi * i / 40), r * math.sin(2 * math.pi * i / 40), z) for i in range(41)], 0.0035, kuningan)

# Cerat
batang((-0.115, 0, 0.175), (-0.175, 0, 0.215), 0.038, 0.030, kuningan, 20)
batang((-0.170, 0, 0.212), (-0.187, 0, 0.223), 0.055, 0.055, kuningan, 24)
batang((-0.187, 0, 0.223), (-0.212, 0, 0.240), 0.036, 0.018, kuningan, 20)
batang((-0.212, 0, 0.240), (-0.250, 0, 0.265), 0.015, 0.010, kuningan, 16)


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
nama = "kendi_bulan_sabit" 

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

