"""
Lukisan 3D "Kapak Genggam" untuk aset museum.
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
# BAGIAN 1: MELUKIS KAPAK GENGGAM
# ============================================================
# Garis luar kapak: ujung atas runcing, bagian bawah lebar dan membulat
GARIS_LUAR = [
    (101, 8), (112, 11), (124, 22), (137, 36), (150, 52), (163, 73),
    (174, 95), (183, 122), (190, 152), (193, 185), (192, 215), (187, 245),
    (178, 272), (165, 293), (147, 307), (122, 314), (95, 316), (70, 312),
    (48, 302), (33, 285), (23, 262), (18, 232), (17, 200), (21, 170),
    (28, 140), (35, 112), (45, 85), (57, 60), (70, 40), (85, 20),
]

# Bidang pecahan batu: (x, y, warna RGB, miring_x, miring_y)
PECAHAN = [
    (100, 28, (158, 136, 116), -0.3, 0.5), (118, 40, (176, 150, 124), 0.5, 0.3),
    (82, 55, (140, 120, 102), -0.6, 0.2), (105, 68, (168, 142, 118), 0.1, 0.4),
    (142, 70, (172, 140, 112), 0.7, 0.2), (60, 85, (132, 112, 96), -0.7, 0.1),
    (92, 100, (156, 130, 106), -0.2, -0.3), (128, 100, (184, 156, 128), 0.3, 0.4),
    (165, 110, (156, 122, 98), 0.8, 0.0), (44, 130, (128, 108, 92), -0.8, 0.0),
    (75, 138, (164, 140, 116), -0.4, 0.3), (110, 140, (150, 122, 98), 0.2, -0.4),
    (148, 142, (180, 146, 116), 0.4, 0.3), (178, 155, (142, 112, 90), 0.8, -0.1),
    (38, 180, (134, 114, 96), -0.8, -0.1), (70, 185, (150, 128, 106), -0.2, -0.2),
    (100, 175, (178, 152, 126), 0.1, 0.5), (132, 185, (160, 128, 102), -0.3, -0.3),
    (166, 195, (170, 134, 106), 0.6, 0.1), (45, 230, (130, 108, 90), -0.7, -0.3),
    (85, 222, (168, 144, 120), -0.1, 0.3), (118, 218, (146, 118, 96), 0.3, -0.5),
    (150, 232, (176, 144, 114), 0.4, 0.2), (180, 232, (136, 106, 86), 0.8, -0.3),
    (62, 265, (142, 118, 98), -0.5, -0.5), (100, 258, (158, 134, 112), 0.0, -0.2),
    (135, 268, (150, 122, 98), 0.3, -0.5), (165, 272, (132, 104, 84), 0.6, -0.5),
    (55, 295, (118, 100, 84), -0.4, -0.7), (95, 296, (138, 116, 96), -0.1, -0.7),
    (132, 300, (126, 104, 86), 0.2, -0.8),
]

# Retakan / guratan pada permukaan batu
RETAKAN = [
    [(104, 22), (99, 45), (106, 70), (96, 98)],
    [(150, 80), (135, 112), (140, 135), (126, 160)],
    [(48, 120), (68, 150), (64, 172), (80, 200)],
    [(186, 175), (160, 188), (148, 215)],
    [(30, 225), (58, 240), (72, 262)],
    [(95, 190), (116, 205), (112, 232), (128, 252)],
    [(75, 285), (105, 272), (140, 285)],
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


def jarak_ke_garis(px, py, titik, tertutup):
    """Jarak tiap piksel ke polyline / poligon."""
    jarak = np.full(px.shape, 1e9)
    n = len(titik)
    for i in range(n if tertutup else n - 1):
        ax, ay = titik[i]
        bx, by = titik[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        jarak = np.minimum(jarak, np.hypot(px - ax - t * dx, py - ay - t * dy))
    return jarak


def di_dalam(px, py, titik):
    hasil = np.zeros(px.shape, dtype=bool)
    n = len(titik)
    for i in range(n):
        ax, ay = titik[i]
        bx, by = titik[(i + 1) % n]
        if ay == by:
            continue
        potong = ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay) + ax)
        hasil ^= potong
    return hasil


def campur(dasar, warna, alpha):
    return dasar + (np.array(warna) - dasar) * alpha[..., None]


def lukis(w, h):
    """Menghasilkan array (h, w, 3) berisi lukisan, baris 0 = atas."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)

    # Posisi kapak di kanvas (koordinat gambar acuan 207 x 322)
    s = h * 0.86 / 308.0
    px = (xx - w / 2) / s + 105
    py = (yy - h / 2) / s + 162

    # Domain warp supaya tepi dan garis tidak terlalu lurus
    wx = px + noise(h, w, 45, 1) * 3.0 + noise(h, w, 14, 2) * 0.9
    wy = py + noise(h, w, 45, 3) * 3.0 + noise(h, w, 14, 4) * 0.9
    ex = px + noise(h, w, 24, 5) * 2.2 + noise(h, w, 8, 6) * 0.9
    ey = py + noise(h, w, 24, 7) * 2.2 + noise(h, w, 8, 8) * 0.9

    # ---------- Latar abu-abu muda ----------
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (233, 231, 228)
    latar -= (pudar * 34)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]

    # Bayangan lembut di belakang kapak
    bayang = jarak_ke_garis(px - 8, py - 9, GARIS_LUAR, True)
    bayang = np.where(di_dalam(px - 8, py - 9, GARIS_LUAR), -bayang, bayang)
    latar = campur(latar, (120, 112, 104), np.clip((14 - bayang) / 24, 0, 1) * 0.45)

    # ---------- Bidang pecahan batu ----------
    d1 = np.full((h, w), 1e9)
    d2 = np.full((h, w), 1e9)
    idx = np.zeros((h, w), dtype=int)
    for i, (sx, sy, _, _, _) in enumerate(PECAHAN):
        d = np.hypot(wx - sx, (wy - sy) * 0.85)
        lebih_dekat = d < d1
        d2 = np.where(lebih_dekat, d1, np.minimum(d2, d))
        idx = np.where(lebih_dekat, i, idx)
        d1 = np.minimum(d1, d)

    data = np.array([(p[0], p[1], *p[2], p[3], p[4]) for p in PECAHAN], dtype=float)
    f = data[idx]
    batu = f[..., 2:5].copy()

    # Cahaya dari kanan atas: tiap bidang punya gradasi sendiri
    terang = f[..., 5] * 16 + f[..., 6] * 18
    terang += ((wx - f[..., 0]) * f[..., 5] - (wy - f[..., 1]) * f[..., 6]) * 1.25
    batu += terang[..., None]

    # Punggungan antar pecahan: satu sisi terang, sisi lain gelap
    tepi = np.clip(1 - (d2 - d1) / 4.0, 0, 1)
    arah = noise(h, w, 38, 11)
    batu += (tepi * np.clip(arah * 2.5, -1, 1) * 44)[..., None]

    # ---------- Bercak warna dan tekstur ----------
    batu = campur(batu, (160, 98, 68), np.clip(noise(h, w, 75, 12) * 1.0, 0, 0.30))
    batu = campur(batu, (142, 138, 130), np.clip(noise(h, w, 60, 13) * 1.0, 0, 0.32))
    batu = campur(batu, (206, 188, 164), np.clip(noise(h, w, 28, 14) - 0.25, 0, 0.6))
    butiran = noise(h, w, 11, 15) * 12 + noise(h, w, 5, 16) * 8 + noise(h, w, 2, 17) * 7
    batu += butiran[..., None]

    # Serpihan kecil timbul (relief dari noise, disinari dari kanan atas)
    relief = noise(h, w, 30, 20) + noise(h, w, 13, 21) * 0.5
    lereng_y, lereng_x = np.gradient(relief)
    batu += (np.clip((lereng_x - lereng_y) * 420, -28, 28))[..., None]
    bintik = np.clip((noise(h, w, 7, 18) - 0.55) * 3, 0, 1)
    batu = campur(batu, (82, 66, 54), bintik * 0.40)

    # Retakan: garis gelap dengan pantulan tipis di sebelahnya
    for garis in RETAKAN:
        gelap = np.clip(1.0 - jarak_ke_garis(px + (wx - px) * 0.4, py + (wy - py) * 0.4, garis, False), 0, 1)
        kilap = np.clip(1.0 - jarak_ke_garis(px - 1.3, py + 0.9, garis, False), 0, 1)
        batu = campur(batu, (212, 190, 164), kilap * 0.30)
        batu = campur(batu, (78, 60, 48), gelap * 0.50)

    # ---------- Volume keseluruhan ----------
    jarak = jarak_ke_garis(ex, ey, GARIS_LUAR, True)
    dalam = di_dalam(ex, ey, GARIS_LUAR)
    pinggir = np.clip(1 - jarak / 30, 0, 1) ** 1.6
    sisi = np.clip(0.55 - (px - 105) / 190 + (py - 162) / 420, 0.15, 1)
    batu *= (1 - pinggir * sisi * 0.55)[..., None]
    sorot = np.exp(-(((px - 125) / 55) ** 2 + ((py - 115) / 90) ** 2))
    batu += (sorot * 20)[..., None]

    # ---------- Gabungkan batu dengan latar (tepi halus) ----------
    signed = np.where(dalam, jarak, -jarak)
    alpha = np.clip(signed * s * 0.7 + 0.5, 0, 1)
    hasil = latar * (1 - alpha[..., None]) + np.clip(batu, 0, 255) * alpha[..., None]

    # Serat kanvas supaya terasa seperti lukisan
    serat = np.sin(xx * 2.1) * np.sin(yy * 2.1) * 2.5 + noise(h, w, 2, 19) * 2.0
    hasil += serat[..., None]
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
img = bpy.data.images.new("Lukisan_KapakGenggam", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_KapakGenggam",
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
# Ekspor ke GLB
# ============================================================
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "kapak_genggam"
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
