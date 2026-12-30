"""
Papan informasi 3D "Kapak Genggam" untuk aset museum.
Panel tipis miring di atas satu tiang beton tebal.
Jalankan di Blender: tab Scripting > Run Script.
PERHATIAN: semua objek di scene akan dihapus, jadi pakai file Blender baru.

Untuk papan lain, cukup ganti bagian ISI PAPAN INFORMASI.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

# ============================================================
# ISI PAPAN INFORMASI (ganti bagian ini saja untuk papan lain)
# ============================================================
NAMA_FILE = "papan_info_mata_tombak_bergerigi"
JUDUL = "MATA TOMBAK BERGERIGI"
ZAMAN = "PRASEJARAH · TRADISI ALAT TULANG"
KOLOM_KIRI = [
    ("Deskripsi",
     "Mata tombak bergerigi dari tulang merupakan artefak prasejarah "
     "berbentuk memanjang dengan tepi bergerigi. Bentuknya mencerminkan "
     "keterampilan manusia mengolah bahan organik menjadi perkakas."),
    ("Bahan", "Tulang hewan."),
]
KOLOM_KANAN = [
    ("Fungsi",
     "Termasuk perkakas prasejarah yang berkaitan dengan aktivitas berburu "
     "dan pemanfaatan sumber daya alam."),
    ("Nilai Sejarah",
     "Menunjukkan pemanfaatan tulang hewan sebagai bahan perkakas selain "
     "batu, serta kemampuan adaptasi dan perkembangan teknologi manusia "
     "prasejarah."),
]
KOLEKSI = "Jenis Artefak: Alat tulang prasejarah"
INVENTARIS = "Sumber Referensi: Dokumentasi arkeologi alat tulang"


# ============================================================
# UKURAN (meter)
# ============================================================
PANEL_L = 0.96        # lebar panel
PANEL_T = 0.66        # tinggi panel (searah kemiringan)
PANEL_TEBAL = 0.028   # tebal panel
MIRING = 40           # kemiringan panel dari lantai (derajat)
TINGGI_PANEL = 1.08   # tinggi titik tengah panel dari lantai
TIANG_L = 0.34        # lebar tiang
TIANG_D = 0.22        # tebal tiang
ALAS_L = 0.62         # lebar alas
ALAS_D = 0.46         # kedalaman alas
ALAS_T = 0.07         # tebal alas


# ============================================================
# BERSIHKAN SCENE
# ============================================================
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.images,
                 bpy.data.curves):
    for data in list(kumpulan):
        if data.users == 0:
            kumpulan.remove(data)


# ============================================================
# TEKSTUR BETON (digambar oleh kode)
# ============================================================
def noise(n, skala, seed):
    """Value noise halus, hasil -1..1. skala = ukuran bintik (piksel)."""
    acak = np.random.default_rng(seed)
    g = int(n / skala) + 3
    grid = acak.random((g, g)) * 2 - 1
    p = np.arange(n) / skala
    p0 = p.astype(int)
    t = p - p0
    t = t * t * (3 - 2 * t)
    a = grid[np.ix_(p0, p0)]
    b = grid[np.ix_(p0, p0 + 1)]
    c = grid[np.ix_(p0 + 1, p0)]
    d = grid[np.ix_(p0 + 1, p0 + 1)]
    return ((a * (1 - t) + b * t) * (1 - t[:, None])
            + (c * (1 - t) + d * t) * t[:, None])


def gambar_beton(n=1024):
    warna = np.zeros((n, n, 3)) + (166, 167, 168)
    warna += (noise(n, 190, 1) * 13 + noise(n, 55, 2) * 9
              + noise(n, 9, 3) * 6 + noise(n, 2, 4) * 7)[..., None]
    pori = np.clip((noise(n, 5, 5) - 0.55) * 4, 0, 1)
    warna -= (pori * 45)[..., None]
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(warna, 0, 255) / 255.0
    img = bpy.data.images.new("Tekstur_Beton", n, n, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    return img


# ============================================================
# MATERIAL DAN OBJEK
# ============================================================
def buat_material(nama, warna, kasar=0.5, logam=0.0, gambar=None):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Metallic"].default_value = logam
    if gambar:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = gambar
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mat.node_tree.nodes.active = tex
    mat.diffuse_color = warna
    return mat


def pasang(nama, mesh, mat):
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def buat_balok(nama, lebar, dalam, bawah, atas, mat, sudut=0.008):
    """Balok bersudut tumpul. bawah dan atas berupa fungsi tinggi terhadap y."""
    verts = []
    for tinggi in (bawah, atas):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            py = y * dalam / 2
            verts.append((x * lebar / 2, py, tinggi(py)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    bm = bmesh.new()
    titik = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([titik[i] for i in f])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=sudut, segments=3,
                    profile=0.5, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # UV kotak supaya tekstur beton tidak melar
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        sumbu = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != sumbu]
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = (co[a] + 0.5, co[b])
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    return pasang(nama, mesh, mat)


mat_beton = buat_material("M_Beton", (0.38, 0.39, 0.39, 1), 0.85,
                          gambar=gambar_beton())
mat_rangka = buat_material("M_Rangka", (0.42, 0.43, 0.45, 1), 0.35, 0.8)
mat_muka = buat_material("M_Muka", (0.80, 0.78, 0.72, 1), 0.7)
mat_tinta = buat_material("M_Tinta", (0.012, 0.010, 0.008, 1), 0.8)
mat_aksen = buat_material("M_Aksen", (0.16, 0.055, 0.018, 1), 0.7)


# ============================================================
# ALAS DAN TIANG BETON
# ============================================================
sudut_miring = math.radians(MIRING)


def bawah_panel(y):
    """Tinggi permukaan bawah panel pada posisi y."""
    return (TINGGI_PANEL + y * math.tan(sudut_miring)
            - PANEL_TEBAL / 2 / math.cos(sudut_miring))


buat_balok("Alas_Beton", ALAS_L, ALAS_D, lambda y: 0.0, lambda y: ALAS_T,
           mat_beton, 0.012)
buat_balok("Tiang_Beton", TIANG_L, TIANG_D, lambda y: ALAS_T - 0.005,
           lambda y: bawah_panel(y) + 0.008, mat_beton, 0.010)


# ============================================================
# PANEL MIRING
# ============================================================
# Semua isi panel dibuat datar dulu, lalu dimiringkan bersama-sama
MIRINGKAN = (Matrix.Translation((0, 0, TINGGI_PANEL))
             @ Matrix.Rotation(sudut_miring, 4, 'X'))


def lembar(nama, lebar, tinggi, z0, z1, mat, cx=0.0, cy=0.0, sudut=0.003):
    obj = buat_balok(nama, lebar, tinggi, lambda y: z0, lambda y: z1, mat, sudut)
    obj.data.transform(Matrix.Translation((cx, cy, 0)))
    obj.data.transform(MIRINGKAN)
    return obj


muka_z = PANEL_TEBAL / 2 + 0.004
lembar("Panel_Rangka", PANEL_L, PANEL_T,
       -PANEL_TEBAL / 2, PANEL_TEBAL / 2, mat_rangka, sudut=0.006)
lembar("Panel_Muka", PANEL_L - 0.04, PANEL_T - 0.04,
       PANEL_TEBAL / 2 - 0.002, muka_z, mat_muka, sudut=0.001)


# ============================================================
# TULISAN
# ============================================================
def buat_teks(isi, ukuran, lebar, tebal=0.0):
    """Membuat mesh tulisan datar, pojok kiri atas berada di (0, 0)."""
    kurva = bpy.data.curves.new("Teks", 'FONT')
    kurva.body = isi
    kurva.size = ukuran
    kurva.space_line = 1.1
    kurva.resolution_u = 6
    kurva.text_boxes[0].width = lebar
    sementara = bpy.data.objects.new("Teks", kurva)
    bpy.context.collection.objects.link(sementara)
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(sementara.evaluated_get(deps))
    bpy.data.objects.remove(sementara)
    bpy.data.curves.remove(kurva)
    # Huruf tebal: salinan tulisan digeser sedikit, lalu digabung
    if tebal:
        bm = bmesh.new()
        for i, geser in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
            salinan = mesh.copy()
            salinan.transform(Matrix.Translation(
                (geser * ukuran * tebal, 0, i * 0.00003)))
            bm.from_mesh(salinan)
            bpy.data.meshes.remove(salinan)
        bm.to_mesh(mesh)
        bm.free()
    atas = max(v.co.y for v in mesh.vertices)
    mesh.transform(Matrix.Translation((0, -atas, 0)))
    return mesh


def tulis(nama, isi, ukuran, x, y, lebar, mat, tebal=0.0):
    """Menulis di panel. Mengembalikan posisi bawah tulisan."""
    mesh = buat_teks(isi, ukuran, lebar, tebal)
    bawah = y + min(v.co.y for v in mesh.vertices)
    mesh.transform(Matrix.Translation((x, y, muka_z + 0.0008)))
    mesh.transform(MIRINGKAN)
    pasang(nama, mesh, mat)
    return bawah


tepi = PANEL_L / 2 - 0.065
atas = PANEL_T / 2 - 0.058
lebar_penuh = 2 * tepi
lebar_kolom = (lebar_penuh - 0.05) / 2

y = tulis("Judul", JUDUL, 0.064, -tepi, atas, lebar_penuh, mat_tinta, 0.022)
y = tulis("Zaman", ZAMAN, 0.027, -tepi, y - 0.022, lebar_penuh, mat_aksen, 0.012)
garis_y = y - 0.026
lembar("Garis_Atas", lebar_penuh, 0.004, muka_z - 0.001, muka_z + 0.001,
       mat_aksen, cy=garis_y, sudut=0.0005)

for nomor, (x, bagian) in enumerate(((-tepi, KOLOM_KIRI),
                                     (tepi - lebar_kolom, KOLOM_KANAN))):
    y = garis_y - 0.03
    for i, (judul, isi) in enumerate(bagian):
        y = tulis(f"Sub_{nomor}_{i}", judul, 0.028, x, y, lebar_kolom,
                  mat_aksen, 0.022)
        y = tulis(f"Isi_{nomor}_{i}", isi, 0.0235, x, y - 0.014, lebar_kolom,
                  mat_tinta, 0.006)
        y -= 0.032

bawah = -PANEL_T / 2 + 0.105
lembar("Garis_Bawah", lebar_penuh, 0.002, muka_z - 0.001, muka_z + 0.001,
       mat_aksen, cy=bawah, sudut=0.0003)
y = tulis("Koleksi", KOLEKSI, 0.02, -tepi, bawah - 0.016, lebar_penuh, mat_tinta)
tulis("Inventaris", INVENTARIS, 0.02, -tepi, y - 0.008, lebar_penuh, mat_tinta)


# ============================================================
# Tampilkan warna di viewport (tanpa ganti mode manual)
# ============================================================
if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'


# ============================================================
# Ekspor ke GLB
# ============================================================
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, NAMA_FILE + ".glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai:", os.path.join(folder_glb, NAMA_FILE + ".glb"))
