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

# KOTAK SIRIH: tabung kayu berukir dan kotak bertingkat
NAMA = "kotak_sirih"

kayu = bahan("kayu", (0.15, 0.045, 0.015, 1), 0.0, 0.55)
kayu_gelap = bahan("kayu_gelap", (0.065, 0.018, 0.008, 1), 0.0, 0.5)
ukiran = bahan("ukiran", (0.50, 0.32, 0.14, 1), 0.0, 0.7)

XT = -0.065


def geser(obj, x):
    for v in obj.data.vertices:
        v.co.x += x


# Tabung
geser(putar([(0, 0), (0.054, 0), (0.054, 0.020), (0.047, 0.030), (0.063, 0.080),
             (0.058, 0.170), (0.040, 0.270), (0.032, 0.315), (0, 0.315)], kayu), XT)
geser(putar([(0, 0.315), (0.024, 0.315), (0.032, 0.365), (0, 0.365)], kayu_gelap), XT)


def radius_di(z):
    data = ((0.030, 0.047), (0.080, 0.063), (0.170, 0.058), (0.270, 0.040), (0.315, 0.032))
    for (z1, r1), (z2, r2) in zip(data, data[1:]):
        if z1 <= z <= z2:
            return r1 + (r2 - r1) * (z - z1) / (z2 - z1)
    return 0.047


def lingkar(z, mat, tebal=0.0025):
    r = radius_di(z) + 0.001
    garis([(XT + r * math.cos(2 * math.pi * i / 32), r * math.sin(2 * math.pi * i / 32), z) for i in range(33)], tebal, mat)


for z in (0.045, 0.060, 0.235, 0.265):
    lingkar(z, ukiran)

# Ukiran zigzag di tabung
for z_dasar in (0.063, 0.238):
    titik = []
    for i in range(33):
        a = 2 * math.pi * i / 32
        z = z_dasar + (i % 2) * 0.020
        r = radius_di(z) + 0.001
        titik.append((XT + r * math.cos(a), r * math.sin(a), z))
    garis(titik, 0.0022, ukiran)

for n in range(8):
    a = 2 * math.pi * n / 8
    titik = []
    for i in range(13):
        t = i / 12
        z = 0.095 + 0.125 * t
        s = a + 0.22 * math.sin(t * 3 * math.pi)
        r = radius_di(z) + 0.001
        titik.append((XT + r * math.cos(s), r * math.sin(s), z))
    garis(titik, 0.0025, ukiran)

# Kepala ukiran dan monyet di atas tutup
bola((0.030, 0.030, 0.036), (XT, 0, 0.385), kayu_gelap, detail=3)
batang((XT + 0.020, 0, 0.385), (XT + 0.042, 0, 0.375), 0.009, 0.005, kayu_gelap, 8)
bola((0.027, 0.030, 0.042), (XT - 0.008, 0, 0.452), kayu_gelap, detail=3)
bola((0.023, 0.023, 0.023), (XT + 0.012, 0, 0.505), kayu_gelap, detail=3)
bola((0.016, 0.014, 0.012), (XT + 0.032, 0, 0.498), kayu_gelap)

for s in (1, -1):
    batang((XT - 0.005, s * 0.026, 0.470), (XT + 0.030, s * 0.022, 0.435), 0.009, 0.007, kayu_gelap, 8)
    batang((XT - 0.010, s * 0.022, 0.425), (XT + 0.025, s * 0.022, 0.435), 0.013, 0.008, kayu_gelap, 8)
    batang((XT + 0.025, s * 0.022, 0.435), (XT + 0.022, s * 0.018, 0.405), 0.008, 0.007, kayu_gelap, 8)

# Kotak bertingkat
balok((0.110, 0.100, 0.022), (0.065, 0, 0.011), kayu_gelap)
balok((0.096, 0.088, 0.092), (0.065, 0, 0.069), kayu)
balok((0.096, 0.088, 0.088), (0.065, 0, 0.162), kayu)
balok((0.108, 0.098, 0.018), (0.065, 0, 0.216), kayu_gelap)

# Penghubung
balok((0.050, 0.040, 0.050), (0.000, 0, 0.040), kayu)

# Ukiran sulur di depan dan belakang kotak
for y in (-0.045, 0.045):
    for z in (0.069, 0.162):
        for s in (1, -1):
            lekuk = ((0.008, -0.034), (0.028, -0.022), (0.012, -0.008), (0.022, 0.004),
                     (0.034, 0.016), (0.020, 0.032), (0.008, 0.020), (0.018, 0.014))
            garis([(0.065 + s * u, y, z + w) for u, w in lekuk], 0.0026, ukiran)
        garis([(0.065, y, z - 0.035), (0.065, y, z + 0.035)], 0.0026, ukiran)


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
nama = "kotak_sirih" 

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

