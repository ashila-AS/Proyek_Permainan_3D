"""
Artefak: fragmen rahang Stegodon (tulang rahang dengan satu geraham).
Bentuk dan warna seluruhnya dibuat oleh kode (tidak memuat foto apa pun).
Jalankan di Blender: tab Scripting > Run Script.
PERHATIAN: semua objek di scene akan dihapus, jadi pakai file Blender baru.
"""
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

# ============================================================
# DETAIL (naikkan angkanya kalau game terasa berat)
# ============================================================
VOXEL_TULANG = 0.011
VOXEL_GIGI = 0.008


# ============================================================
# BERSIHKAN SCENE
# ============================================================
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for kumpulan in (bpy.data.meshes, bpy.data.materials):
    for data in list(kumpulan):
        if data.users == 0:
            kumpulan.remove(data)


# Koordinat mengikuti gambar acuan: px ke kanan, py ke bawah
def dunia(px, py, y=0.0):
    return ((px - 300) / 480, y, (545 - py) / 480)


# ============================================================
# BENTUK DASAR
# ============================================================
def tambah_prisma(bm, titik, lapisan):
    """titik = garis luar (px, py). lapisan = daftar (kedalaman y, skala)."""
    cx = sum(p[0] for p in titik) / len(titik)
    cy = sum(p[1] for p in titik) / len(titik)
    cincin = []
    for y, skala in lapisan:
        cincin.append([bm.verts.new(dunia(cx + (px - cx) * skala,
                                          cy + (py - cy) * skala, y))
                       for px, py in titik])
    n = len(titik)
    for a, b in zip(cincin, cincin[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(cincin[0])))
    bm.faces.new(cincin[-1])


def tambah_bola(bm, px, py, y, radius):
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius / 480,
                               matrix=Matrix.Translation(dunia(px, py, y)))


def jadikan_objek(nama, bm, voxel, halus):
    """Semua bentuk yang bertumpuk dilebur jadi satu permukaan (voxel remesh)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(nama + "_dasar")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)

    remesh = obj.modifiers.new("Remesh", 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = voxel
    lembut = obj.modifiers.new("Halus", 'SMOOTH')
    lembut.factor = 0.6
    lembut.iterations = halus

    depsgraph = bpy.context.evaluated_depsgraph_get()
    hasil = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
    obj.modifiers.clear()
    obj.data = hasil
    bpy.data.meshes.remove(mesh)
    hasil.name = nama
    return obj


# ---------- Tulang rahang ----------
GARIS_TULANG = [
    (20, 318), (60, 322), (60, 268), (76, 215), (112, 194), (184, 192),
    (202, 252), (262, 284), (332, 316), (400, 328), (448, 302), (498, 266),
    (534, 272), (546, 312), (574, 326), (580, 386), (550, 420), (546, 470),
    (518, 502), (462, 514), (430, 545), (390, 540), (330, 518), (260, 500),
    (188, 478), (120, 436), (62, 388), (26, 352),
]
bm = bmesh.new()
tambah_prisma(bm, GARIS_TULANG,
              [(-0.25, 0.80), (-0.21, 0.94), (-0.13, 1.0),
               (0.13, 1.0), (0.21, 0.94), (0.25, 0.80)])
# Tonjolan besar di badan rahang
for px, py, y, r in [(150, 290, -0.17, 62), (240, 375, -0.19, 75),
                     (360, 415, -0.18, 70), (130, 250, -0.10, 50)]:
    tambah_bola(bm, px, py, y, r)
# Bongkahan sedimen di sisi kanan
acak = np.random.default_rng(7)
for _ in range(55):
    tambah_bola(bm, acak.uniform(465, 555), acak.uniform(320, 470),
                acak.uniform(-0.23, -0.10), acak.uniform(9, 22))
tulang = jadikan_objek("Tulang_Rahang", bm, VOXEL_TULANG, 4)

# ---------- Geraham dengan lempeng-lempeng melintang ----------
# (px tengah, py puncak, lebar, kemiringan bawah)
LEMPENG = [
    (207, 142, 30, -4), (241, 103, 36, 4), (277, 94, 35, 9), (312, 105, 33, 11),
    (346, 113, 33, 12), (381, 122, 35, 13), (416, 132, 32, 15),
    (448, 146, 28, 18), (478, 178, 26, 20),
]
bm = bmesh.new()
# Inti gigi, sedikit lebih ke dalam supaya sela antar lempeng tetap terlihat
tambah_prisma(bm, [(195, 190), (260, 135), (400, 150), (490, 215), (505, 350), (200, 350)],
              [(-0.12, 0.96), (-0.09, 1.0), (0.09, 1.0), (0.12, 0.96)])
for px, puncak, lebar, miring in LEMPENG:
    s = lebar / 2
    bentuk = [
        (px - s, puncak + 24), (px - s * 0.6, puncak + 7), (px, puncak),
        (px + s * 0.6, puncak + 7), (px + s, puncak + 24),
        (px + s + miring * 0.5, (puncak + 345) / 2),
        (px + s + miring, 345), (px - s + miring, 345),
        (px - s + miring * 0.5, (puncak + 345) / 2),
    ]
    tambah_prisma(bm, bentuk,
                  [(-0.175, 0.90), (-0.145, 1.0), (0.145, 1.0), (0.175, 0.90)])
    # Tonjolan puncak (permukaan kunyah)
    for y in (-0.11, 0.0, 0.11):
        tambah_bola(bm, px, puncak + 13, y, lebar * 0.48)
gigi = jadikan_objek("Gigi_Geraham", bm, VOXEL_GIGI, 2)


# ============================================================
# TEKSTUR PERMUKAAN DAN WARNA
# ============================================================
def noise3(p, skala, seed):
    """Value noise halus di ruang 3D, hasil -1..1."""
    q = p / skala
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def nilai(dx, dy, dz):
        h = ((i[:, 0] + dx) * 374761393 + (i[:, 1] + dy) * 668265263
             + (i[:, 2] + dz) * 1440662683 + seed * 1013904223)
        h = ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF
        h = h ^ (h >> 16)
        return (h % 100003) / 50001.0 - 1.0

    fx, fy, fz = f[:, 0], f[:, 1], f[:, 2]
    bawah = ((nilai(0, 0, 0) * (1 - fx) + nilai(1, 0, 0) * fx) * (1 - fy)
             + (nilai(0, 1, 0) * (1 - fx) + nilai(1, 1, 0) * fx) * fy)
    atas = ((nilai(0, 0, 1) * (1 - fx) + nilai(1, 0, 1) * fx) * (1 - fy)
            + (nilai(0, 1, 1) * (1 - fx) + nilai(1, 1, 1) * fx) * fy)
    return bawah * (1 - fz) + atas * fz


def campur(dasar, warna, alpha):
    return dasar + (np.array(warna) - dasar) * alpha[:, None]


def ambil_titik(mesh):
    n = len(mesh.vertices)
    p = np.empty(n * 3, dtype=np.float32)
    nrm = np.empty(n * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", p)
    mesh.vertices.foreach_get("normal", nrm)
    return p.reshape(-1, 3).astype(float), nrm.reshape(-1, 3).astype(float)


def gambar_xz(p):
    """Posisi dunia -> koordinat gambar acuan."""
    return p[:, 0] * 480 + 300, 545 - p[:, 2] * 480


def pasang_warna(obj, p, warna, kasar):
    mesh = obj.data
    mesh.vertices.foreach_set("co", p.astype(np.float32).ravel())

    # Warna vertex disimpan dalam ruang linear
    rgba = np.ones((len(p), 4), dtype=np.float32)
    rgba[:, :3] = (np.clip(warna, 0, 255) / 255.0) ** 2.2
    atribut = mesh.color_attributes.new("Color", 'FLOAT_COLOR', 'POINT')
    atribut.data.foreach_set("color", rgba.ravel())

    mat = bpy.data.materials.new("M_" + obj.name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Roughness"].default_value = kasar
    node = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name = "Color"
    mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.clear()
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()


# ---------- Tulang ----------
p, nrm = ambil_titik(tulang.data)
px, py = gambar_xz(p)

geser = (noise3(p, 0.13, 1) * 0.022 + noise3(p, 0.05, 2) * 0.010
         + noise3(p, 0.022, 3) * 0.004)
# Lubang dan retakan dalam: (px, py, radius x, radius y)
LUBANG = [(142, 432, 34, 9), (112, 408, 9, 20), (522, 392, 16, 14),
          (492, 452, 13, 19), (70, 372, 22, 7), (440, 410, 6, 30)]
gelap_lubang = np.zeros(len(p))
for cx, cy, rx, ry in LUBANG:
    d = np.hypot((px - cx) / rx, (py - cy) / ry)
    gelap_lubang = np.maximum(gelap_lubang, np.clip(1.4 - d, 0, 1))
pori = np.clip((noise3(p, 0.017, 4) - 0.35) * 3, 0, 1)
geser -= gelap_lubang * 0.028 + pori * 0.005

warna = np.zeros((len(p), 3)) + (128, 108, 91)
warna += (noise3(p, 0.10, 5) * 22 + noise3(p, 0.035, 6) * 14)[:, None]
# Area tulang berpori yang lebih terang di kiri tengah
terang = np.clip(1.25 - np.hypot((px - 215) / 165, (py - 345) / 95), 0, 1)
warna = campur(warna, (170, 148, 122), terang * 0.8)
bintik = np.clip((noise3(p, 0.013, 7) - 0.2) * 3, 0, 1)
warna = campur(warna, (212, 194, 166), bintik * terang)
# Bagian bawah dan ujung kiri lebih tua
warna = campur(warna, (82, 66, 56), np.clip((py - 415) / 90, 0, 1) * 0.8)
warna = campur(warna, (96, 82, 72), np.clip((110 - px) / 70, 0, 1) * 0.7)
# Sedimen pasir di sekitar gigi dan sisi kanan
sedimen = np.maximum(np.clip(1.2 - np.hypot((px - 380) / 190, (py - 320) / 42), 0, 1),
                     np.clip((px - 450) / 50, 0, 1))
sedimen *= np.clip(noise3(p, 0.045, 8) * 1.8 + 0.6, 0, 1)
warna = campur(warna, (184, 156, 118), sedimen * 0.85)
warna = campur(warna, (62, 50, 44), np.clip((noise3(p, 0.07, 9) - 0.2) * 2.5, 0, 0.8))
warna = campur(warna, (150, 92, 52), np.clip((noise3(p, 0.03, 10) - 0.4) * 3, 0, 0.7))
warna = campur(warna, (38, 28, 22), np.clip(gelap_lubang * 1.2 + pori * 0.55, 0, 1))
warna += (noise3(p, 0.009, 11) * 18)[:, None]
pasang_warna(tulang, p + nrm * geser[:, None], warna, 0.85)

# ---------- Gigi ----------
p, nrm = ambil_titik(gigi.data)
px, py = gambar_xz(p)

geser = noise3(p, 0.045, 20) * 0.005 + noise3(p, 0.018, 21) * 0.002
# Garis-garis email tegak, paling jelas di bagian kanan
alur = np.sin((px - (py - 100) * 0.07) * 0.75 + noise3(p, 0.05, 22) * 1.5)
kanan = np.clip((px - 405) / 45, 0, 1)
geser += alur * (0.0012 + kanan * 0.003)

warna = np.zeros((len(p), 3)) + (66, 60, 60)
warna += (noise3(p, 0.06, 23) * 20 + noise3(p, 0.02, 24) * 10)[:, None]
warna = campur(warna, (112, 108, 112), np.clip((noise3(p, 0.035, 25) - 0.15) * 2, 0, 0.7))
# Mahkota cokelat kemerahan di bagian atas
mahkota = np.clip((168 - py + noise3(p, 0.07, 26) * 24) / 32, 0, 1)
mahkota *= np.clip((440 - px) / 40, 0, 1)
warna = campur(warna, (94, 46, 36), mahkota)
warna += (alur * (6 + kanan * 22))[:, None]
# Sedimen krem di sela antar lempeng
batas = [(a[0] + b[0]) / 2 for a, b in zip(LEMPENG, LEMPENG[1:])]
geser_px = px - np.clip((py - 110) / 235, 0, 1) * 10
jarak_sela = np.min(np.abs(geser_px[:, None] - np.array(batas)[None, :]), axis=1)
sela = np.clip(1 - jarak_sela / 8, 0, 1) * np.clip((py - 150) / 40, 0, 1)
sela *= np.clip(noise3(p, 0.04, 27) * 2 + 0.55, 0, 1)
warna = campur(warna, (168, 138, 100), sela)
# Gumpalan sedimen yang menempel
for cx, cy, r in [(316, 213, 13), (391, 199, 14), (303, 243, 9), (452, 262, 11)]:
    d = np.hypot(px - cx, py - cy) / r
    nempel = np.clip((1.2 - d) * 2.5, 0, 1)
    warna = campur(warna, (196, 174, 136), nempel)
    geser += nempel * 0.008
# Pangkal gigi tertutup tanah
pangkal = np.clip((py - 265 + noise3(p, 0.05, 28) * 35) / 50, 0, 1)
warna = campur(warna, (158, 130, 98), pangkal * 0.8)
warna += (noise3(p, 0.007, 29) * 10)[:, None]
pasang_warna(gigi, p + nrm * geser[:, None], warna, 0.28)


# ============================================================
# POSISI DAN TAMPILAN
# ============================================================
# Taruh bagian paling bawah tepat di lantai (z = 0)
objek = [tulang, gigi]
paling_bawah = min(v.co.z for o in objek for v in o.data.vertices)
for o in objek:
    for v in o.data.vertices:
        v.co.z -= paling_bawah
    o.data.update()

if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'


# ============================================================
# Ekspor ke GLB
# ============================================================
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "fragmen_stegodon"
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
print("Selesai:", os.path.join(folder_glb, nama + ".glb"))
