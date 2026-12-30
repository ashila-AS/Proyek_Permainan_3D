"""
Lukisan 3D "Kapak Perimbas" untuk aset museum.
Lukisannya 2D dan digambar seluruhnya oleh kode (tidak memuat foto apa pun).
Bingkainya model 3D. Jalankan di Blender: tab Scripting > Run Script.
PERHATIAN: semua objek di scene akan dihapus, jadi pakai file Blender baru.
"""
import math
import os

import bmesh
import bpy
import numpy as np

# ============================================================
# UKURAN (meter)
# ============================================================
LEBAR = 1.60          # lebar luar bingkai
TINGGI = 1.25         # tinggi luar bingkai
TEBAL_BINGKAI = 0.20  # lebar bidang bingkai
RES_X = 1280          # resolusi lebar lukisan


# ============================================================
# BERSIHKAN SCENE
# ============================================================
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for data in list(kumpulan):
        if data.users == 0:
            kumpulan.remove(data)


# ============================================================
# BAGIAN 1: MELUKIS KAPAK PERIMBAS
# ============================================================
# Koordinat mengikuti kanvas acuan 516 x 1084
# Garis luar kapak perimbas: memanjang, bersudut, puncaknya miring datar
GARIS_LUAR = [
    (72, 215), (112, 190), (170, 170), (232, 148), (268, 128), (308, 122), (338, 142),
    (368, 168), (382, 214), (398, 262), (392, 290), (408, 330), (418, 382), (436, 425),
    (440, 470), (462, 518), (470, 560), (492, 592), (478, 640), (464, 700), (452, 748),
    (438, 800), (430, 858), (408, 890), (378, 925), (352, 965), (300, 978), (268, 990),
    (222, 966), (180, 945), (132, 925), (108, 905), (90, 858), (70, 830), (56, 775),
    (30, 710), (12, 655), (22, 600), (20, 560), (34, 505), (30, 470), (40, 420),
    (38, 372), (52, 325), (46, 262),
]

# Bidang pecahan batu: (titik sudut, warna RGB). Yang belakangan menimpa yang awal
BIDANG = [
    # puncak datar (paling terang)
    ([(68, 218), (170, 168), (268, 126), (338, 140), (300, 205), (195, 232), (130, 270), (82, 272)], (103, 82, 66)),
    # sisi kiri atas
    ([(46, 255), (82, 272), (105, 335), (112, 420), (140, 485), (90, 495), (30, 480), (38, 370)], (58, 43, 33)),
    # bidang tengah besar
    ([(130, 270), (195, 232), (300, 208), (318, 330), (335, 440), (385, 545), (410, 620),
      (350, 700), (240, 760), (180, 750), (100, 640), (140, 485), (112, 420), (105, 335)], (73, 55, 42)),
    # tepi kanan atas (kena cahaya)
    ([(300, 205), (338, 140), (370, 170), (398, 265), (410, 335), (440, 430), (380, 400),
      (330, 380), (312, 300)], (112, 92, 75)),
    # kanan tengah
    ([(318, 330), (380, 400), (440, 430), (462, 520), (495, 592), (410, 620), (385, 545), (335, 440)], (96, 76, 61)),
    # kiri tengah
    ([(30, 480), (90, 495), (140, 485), (100, 640), (20, 650), (22, 560)], (68, 50, 38)),
    # ceruk gelap di kiri
    ([(32, 478), (92, 492), (140, 465), (135, 495), (88, 512), (36, 500)], (33, 24, 18)),
    # kanan bawah
    ([(410, 620), (495, 592), (465, 700), (432, 860), (355, 965), (310, 900), (350, 700)], (61, 45, 34)),
    # bawah tengah
    ([(180, 750), (240, 760), (350, 700), (310, 900), (268, 992), (240, 860)], (70, 52, 40)),
    # bawah kiri
    ([(20, 648), (100, 640), (180, 750), (240, 860), (268, 992), (108, 908), (55, 775)], (49, 35, 26)),
    # serpihan kecil bagian bawah
    ([(188, 758), (232, 762), (282, 815), (290, 852), (250, 842), (212, 800)], (92, 72, 57)),
]

# Cekungan bekas pangkasan: (x, y, radius_x, radius_y)
PANGKASAN = [
    (352, 232, 30, 24), (372, 292, 28, 30), (388, 352, 34, 24), (368, 432, 42, 34),
    (420, 485, 34, 30), (440, 560, 36, 26), (335, 270, 22, 30), (420, 700, 30, 48),
    (385, 810, 34, 44), (332, 910, 30, 38), (60, 690, 34, 28), (92, 780, 26, 40),
    (150, 870, 38, 28), (262, 912, 28, 40), (62, 320, 20, 40), (170, 215, 36, 14),
]


def noise(h, w, skala, seed):
    """Value noise halus, hasil -1..1. skala = ukuran bintik (piksel)."""
    acak = np.random.default_rng(seed)
    gh, gw = int(h / skala) + 3, int(w / skala) + 3
    grid = acak.random((gh, gw)) * 2 - 1
    y = np.arange(h) / skala
    x = np.arange(w) / skala
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = y - y0, x - x0
    ty = (ty * ty * (3 - 2 * ty))[:, None]
    tx = (tx * tx * (3 - 2 * tx))[None, :]
    a = grid[np.ix_(y0, x0)]
    b = grid[np.ix_(y0, x0 + 1)]
    c = grid[np.ix_(y0 + 1, x0)]
    d = grid[np.ix_(y0 + 1, x0 + 1)]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def jarak_ke_garis(px, py, titik):
    """Jarak tiap piksel ke tepi poligon."""
    jarak = np.full(px.shape, 1e9)
    for i in range(len(titik)):
        ax, ay = titik[i]
        bx, by = titik[(i + 1) % len(titik)]
        dx, dy = bx - ax, by - ay
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        jarak = np.minimum(jarak, np.hypot(px - ax - t * dx, py - ay - t * dy))
    return jarak


def di_dalam(px, py, titik):
    hasil = np.zeros(px.shape, dtype=bool)
    for i in range(len(titik)):
        ax, ay = titik[i]
        bx, by = titik[(i + 1) % len(titik)]
        if ay == by:
            continue
        hasil ^= ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay) + ax)
    return hasil


def campur(dasar, warna, alpha):
    return dasar + (np.array(warna) - dasar) * alpha[..., None]


def lukis(w, h):
    """Menghasilkan array (h, w, 3) berisi lukisan, baris 0 = atas."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    s = h * 0.86 / 868.0
    px = (xx - w / 2) / s + 252
    py = (yy - h / 2) / s + 556

    # Distorsi supaya tepi dan sisi bidang bergerigi seperti batu
    wx = px + noise(h, w, 30, 1) * 7 + noise(h, w, 10, 2) * 3
    wy = py + noise(h, w, 30, 3) * 7 + noise(h, w, 10, 4) * 3
    ex = px + noise(h, w, 22, 5) * 4 + noise(h, w, 8, 6) * 2.5
    ey = py + noise(h, w, 22, 7) * 4 + noise(h, w, 8, 8) * 2.5

    # Latar krem terang (kontras dengan batu yang gelap)
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (232, 228, 220)
    latar -= (pudar * 36)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]
    bayang = jarak_ke_garis(px - 18, py - 20, GARIS_LUAR)
    bayang = np.where(di_dalam(px - 18, py - 20, GARIS_LUAR), -bayang, bayang)
    latar = campur(latar, (112, 102, 92), np.clip((35 - bayang) / 60, 0, 1) * 0.45)

    # Warna dasar lalu bidang-bidang pecahan
    batu = np.zeros((h, w, 3)) + (64, 48, 37)
    for titik, warna in BIDANG:
        dalam = di_dalam(wx, wy, titik)
        tengah_x, tengah_y = np.mean(titik, axis=0)
        gradasi = np.clip(((wx - tengah_x) - (wy - tengah_y)) * 0.07, -12, 14)
        batu[dalam] = np.array(warna) + gradasi[dalam][:, None]

    # Punggungan antar bidang: sisi atas terang, sisi bawah gelap
    for titik, _ in BIDANG:
        terang = np.clip(1 - jarak_ke_garis(wx, wy, titik) / 4, 0, 1)
        gelap = np.clip(1 - jarak_ke_garis(wx - 3, wy - 4, titik) / 6, 0, 1)
        batu = campur(batu, (24, 17, 12), gelap * 0.40)
        kuat = np.clip(noise(h, w, 60, 11) + 0.6, 0, 1)
        batu = campur(batu, (148, 126, 106), terang * kuat * 0.45)

    # Bekas pangkasan (cekungan): atas teduh, bawah memantulkan cahaya
    for cx, cy, rx, ry in PANGKASAN:
        u, v = (wx - cx) / rx, (wy - cy) / ry
        r = np.hypot(u, v)
        isi = np.clip((1 - r) * 4, 0, 1)
        batu += (isi * np.clip(v - u * 0.5, -1, 1) * 38)[..., None]
        bibir = np.clip(1 - np.abs(r - 1) * 9, 0, 1) * np.clip(v, 0, 1)
        batu = campur(batu, (140, 118, 98), bibir * 0.45)

    # Tekstur kasar: relief disinari dari kanan atas, lalu butiran
    relief = noise(h, w, 24, 20) + noise(h, w, 11, 21) * 0.5 + noise(h, w, 5, 22) * 0.22
    gy, gx = np.gradient(relief)
    batu *= (1 + np.clip((gx - gy) * 1.7, -0.22, 0.25))[..., None]
    batu += (noise(h, w, 40, 15) * 6 + noise(h, w, 3, 16) * 7)[..., None]
    bintik = np.clip((noise(h, w, 4, 18) - 0.55) * 3, 0, 1)
    batu = campur(batu, (150, 130, 110), bintik * 0.40)

    # Volume: tepi kiri dan bawah lebih gelap
    jarak = jarak_ke_garis(ex, ey, GARIS_LUAR)
    dalam = di_dalam(ex, ey, GARIS_LUAR)
    pinggir = np.clip(1 - jarak / 60, 0, 1) ** 1.5
    sisi = np.clip(0.55 - (px - 252) / 480 + (py - 556) / 1100, 0.1, 1)
    batu *= (1 - pinggir * sisi * 0.5)[..., None]

    alpha = np.clip(np.where(dalam, jarak, -jarak) * s * 0.7 + 0.5, 0, 1)[..., None]
    hasil = latar * (1 - alpha) + np.clip(batu, 0, 255) * alpha
    hasil += (np.sin(xx * 2.1) * np.sin(yy * 2.1) * 2.5 + noise(h, w, 2, 19) * 2)[..., None]
    return np.clip(hasil, 0, 255) / 255.0


# ============================================================
# BAGIAN 2: MATERIAL DAN OBJEK
# ============================================================
def buat_material(nama, warna=(1, 1, 1, 1), kasar=0.5, gambar=None):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = kasar
    if gambar:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = gambar
        tex.extension = 'EXTEND'
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mat.node_tree.nodes.active = tex
    mat.diffuse_color = warna
    return mat


def buat_objek(nama, verts, faces, mat):
    mesh = bpy.data.meshes.new(nama)
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------- Kanvas lukisan (bidang datar, menghadap depan / -Y) ----------
kanvas_l = LEBAR - 2 * TEBAL_BINGKAI + 0.03
kanvas_t = TINGGI - 2 * TEBAL_BINGKAI + 0.03
res_y = int(round(RES_X * kanvas_t / kanvas_l))

piksel = lukis(RES_X, res_y)
rgba = np.ones((res_y, RES_X, 4), dtype=np.float32)
rgba[..., :3] = piksel[::-1]  # Blender menyimpan baris dari bawah
img = bpy.data.images.new("Lukisan_KapakPerimbas", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_KapakPerimbas",
    [(-x, -0.022, -z), (x, -0.022, -z), (x, -0.022, z), (-x, -0.022, z)],
    [(0, 1, 2, 3)],
    mat_lukisan,
)
uv = kanvas.data.uv_layers.new(name="UVMap")
for loop in kanvas.data.loops:
    v = kanvas.data.vertices[loop.vertex_index].co
    uv.data[loop.index].uv = ((v.x + x) / kanvas_l, (v.z + z) / kanvas_t)

# ---------- Papan belakang ----------
mat_papan = buat_material("M_Papan", (0.35, 0.33, 0.30, 1), 0.9)
verts = [(i * x, j, k * z) for i in (-1, 1) for j in (-0.018, 0.0) for k in (-1, 1)]
faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
buat_objek("Papan_Belakang", verts, faces, mat_papan)

# ---------- Bingkai putih berprofil ----------
# (jarak dari tepi luar, tinggi menonjol ke depan)
PROFIL = [
    (0.000, 0.000), (0.000, 0.048),
    # lengkung besar bagian luar
    (0.008, 0.066), (0.022, 0.082), (0.042, 0.093), (0.064, 0.096),
    (0.086, 0.090), (0.102, 0.078), (0.112, 0.064),
    # alur, lalu tonjolan tengah
    (0.116, 0.052), (0.124, 0.052), (0.130, 0.068), (0.140, 0.074),
    (0.150, 0.068), (0.156, 0.056),
    # bidang dalam dan bibir kecil di dekat kanvas
    (0.176, 0.050), (0.180, 0.058), (0.188, 0.060), (0.194, 0.052),
    (TEBAL_BINGKAI, 0.042), (TEBAL_BINGKAI, 0.000),
]
verts, faces = [], []
for d, t in PROFIL:
    bx, bz = LEBAR / 2 - d, TINGGI / 2 - d
    verts += [(-bx, -t, -bz), (bx, -t, -bz), (bx, -t, bz), (-bx, -t, bz)]
n = len(PROFIL)
for i in range(n):
    a, b = i * 4, ((i + 1) % n) * 4
    for k in range(4):
        faces.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))

mat_bingkai = buat_material("M_Bingkai", (0.80, 0.80, 0.79, 1), 0.4)
bingkai = buat_objek("Bingkai", verts, faces, mat_bingkai)

# Lengkungan halus, tetapi sudut sambungan tetap tegas
bm = bmesh.new()
bm.from_mesh(bingkai.data)
for face in bm.faces:
    face.smooth = True
for edge in bm.edges:
    edge.smooth = edge.calc_face_angle(0) < math.radians(40)
bm.to_mesh(bingkai.data)
bm.free()


# ============================================================
# Tampilkan warna lukisan di viewport (tanpa ganti mode manual)
# ============================================================
if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'


# ============================================================
# Ekspor ke GLB
# ============================================================
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "kapak_perimbas"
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
