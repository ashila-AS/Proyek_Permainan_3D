"""
Lukisan 3D "Mata Tombak Perunggu" untuk aset museum.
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
# BAGIAN 1: MELUKIS MATA TOMBAK PERUNGGU
# ============================================================
# Koordinat mengikuti kanvas acuan 800 x 800 (ujung runcing di atas)
# Garis luar: ujung, sisi kanan, kait kanan, tabung, kait kiri, sisi kiri
GARIS_LUAR = [
    (401, 101), (413, 117), (429, 146), (442, 180), (450, 218), (457, 260),
    (463, 302), (470, 345), (477, 390), (483, 423), (491, 440), (478, 446),
    (466, 456), (459, 469), (460, 482), (469, 492), (483, 498), (497, 503),
    (498, 513), (479, 516), (459, 524), (443, 537), (434, 553), (434, 575),
    (437, 586), (432, 591), (432, 691), (423, 696), (400, 698), (376, 696),
    (368, 691), (368, 591), (363, 586), (366, 575), (366, 553), (357, 537),
    (341, 524), (322, 516), (303, 513), (304, 503), (318, 498), (332, 492),
    (341, 482), (342, 469), (335, 456), (322, 446), (309, 440), (316, 420),
    (323, 385), (329, 345), (335, 302), (342, 260), (350, 220), (359, 180),
    (372, 146), (389, 117),
]

# Garis bevel: batas antara bidang bilah dan mata tajamnya
BEVEL = [
    [(401, 116), (424, 165), (437, 225), (447, 300), (459, 390), (470, 436),
     (453, 455), (445, 475), (450, 495), (470, 507)],
    [(401, 116), (376, 165), (363, 225), (353, 300), (341, 390), (330, 436),
     (347, 455), (355, 475), (350, 495), (331, 507)],
    [(470, 507), (438, 521), (421, 541), (414, 560)],
    [(331, 507), (362, 521), (379, 541), (386, 560)],
]

# Takik kecil di tepi bilah
TAKIK = [
    [(474, 342), (466, 346), (463, 353), (468, 358), (475, 356)],
    [(326, 342), (334, 346), (337, 353), (332, 358), (325, 356)],
]

# Tulang tengah: (posisi y, setengah lebar)
TULANG = [
    (104, 0.5), (200, 4), (350, 7), (450, 9), (525, 11),
    (550, 17), (570, 30), (586, 35),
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


def jarak_ke_jalur(px, py, titik):
    """Jarak tiap piksel ke garis terbuka (tidak menutup)."""
    jarak = np.full(px.shape, 1e9)
    for a, b in zip(titik, titik[1:]):
        jarak = np.minimum(jarak, jarak_ke_garis(px, py, [a, b]))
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
    s = h * 0.90 / 597.0
    px = (xx - w / 2) / s + 400
    py = (yy - h / 2) / s + 400

    ex = px + noise(h, w, 12, 5) * 0.7 + noise(h, w, 5, 6) * 0.4
    ey = py + noise(h, w, 12, 7) * 0.7 + noise(h, w, 5, 8) * 0.4

    # Latar putih gading
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (240, 237, 231)
    latar -= (pudar * 30)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]
    bayang = jarak_ke_garis(px - 8, py - 10, GARIS_LUAR)
    bayang = np.where(di_dalam(px - 8, py - 10, GARIS_LUAR), -bayang, bayang)
    latar = campur(latar, (125, 112, 100), np.clip((18 - bayang) / 32, 0, 1) * 0.45)

    # Warna dasar perunggu: sisi kiri sedikit lebih terang dari sisi kanan
    sisi = np.clip((px - 400) / 3 + 0.5, 0, 1)
    logam = np.zeros((h, w, 3)) + (94, 82, 61)
    logam = campur(logam, (78, 68, 51), sisi)

    # Pantulan cahaya lebar pada bidang bilah
    kilau = np.exp(-((px - 365) / 26.0) ** 2) * 0.35 + np.exp(-((px - 438) / 18.0) ** 2) * 0.18
    logam = campur(logam, (134, 119, 88), kilau)

    # Bercak patina: cokelat tua, zaitun, dan kehijauan
    logam = campur(logam, (60, 48, 36), np.clip(noise(h, w, 75, 12) * 1.2, 0, 0.40))
    logam = campur(logam, (112, 102, 68), np.clip(noise(h, w, 45, 13) * 1.1, 0, 0.35))
    logam = campur(logam, (86, 100, 76), np.clip(noise(h, w, 30, 14) - 0.35, 0, 0.45))

    # Mata tajam: jalur di luar garis bevel dibuat lebih terang
    jarak = jarak_ke_garis(ex, ey, GARIS_LUAR)
    dalam = di_dalam(ex, ey, GARIS_LUAR)
    tajam = np.clip((11 - jarak) / 3, 0, 1) * (py < 525)
    logam = campur(logam, (128, 113, 82), tajam * 0.45)

    # Garis bevel: alur gelap dengan pantulan terang di sebelahnya
    for garis in BEVEL:
        d = jarak_ke_jalur(px - 2.0, py, garis)
        logam = campur(logam, (46, 38, 28), np.clip(2.0 - d, 0, 1) * 0.55)
        d = jarak_ke_jalur(px, py, garis)
        logam = campur(logam, (174, 156, 112), np.clip(1.7 - d, 0, 1) * 0.75)

    # Takik kecil
    for garis in TAKIK:
        d = jarak_ke_jalur(px, py - 2.0, garis)
        logam = campur(logam, (178, 160, 118), np.clip(2.0 - d, 0, 1) * 0.7)
        d = jarak_ke_jalur(px, py, garis)
        logam = campur(logam, (38, 30, 22), np.clip(2.4 - d, 0, 1) * 0.85)

    # Tulang tengah yang menonjol, melebar ke arah pangkal
    lebar_tulang = np.interp(py, [t[0] for t in TULANG], [t[1] for t in TULANG])
    u = (px - 400) / lebar_tulang
    area = np.clip((1 - np.abs(u)) * lebar_tulang * s + 0.5, 0, 1) * ((py > 104) & (py < 586))
    warna_tulang = np.stack([
        np.interp(u, [-1, -0.35, 0.0, 0.3, 1], [c[k] for c in
                  ((112, 98, 72), (146, 130, 95), (172, 155, 113), (84, 72, 53), (56, 47, 35))])
        for k in range(3)], axis=-1)
    warna_tulang += (noise(h, w, 25, 15) * 9)[..., None]
    logam = logam * (1 - area[..., None]) + warna_tulang * area[..., None]
    bayang_tulang = np.clip(1 - np.abs(px - 400 - lebar_tulang - 3) / 4, 0, 1)
    logam = campur(logam, (40, 33, 24), bayang_tulang * ((py > 150) & (py < 580)) * 0.45)

    # Tabung pangkal: berbentuk silinder
    t = np.clip((px - 400) / 32, -1, 1)
    silinder = np.stack([
        np.interp(t, [-1, -0.65, -0.3, 0.15, 0.6, 1], [c[k] for c in
                  ((58, 49, 36), (112, 99, 73), (132, 117, 86), (92, 81, 60),
                   (66, 57, 42), (44, 37, 28))])
        for k in range(3)], axis=-1)
    silinder += (noise(h, w, 40, 23) * 10)[..., None]
    tabung = np.clip(py - 586, 0, 1)
    logam = logam * (1 - tabung[..., None]) + silinder * tabung[..., None]

    # Gelang sambungan antara bilah dan tabung
    for y_garis, warna, tebal, kuat in ((579, (168, 150, 108), 2.5, 0.8),
                                        (589, (36, 29, 21), 3.5, 0.85),
                                        (594, (156, 139, 100), 2.0, 0.55),
                                        (690, (166, 148, 106), 3.0, 0.65)):
        lengkung = y_garis + 3 * (1 - t * t)
        garis = np.clip(tebal - np.abs(py - lengkung), 0, 1) * (np.abs(px - 400) < 38)
        logam = campur(logam, warna, garis * kuat)

    # Tekstur kasar logam tua
    relief = noise(h, w, 16, 20) * 0.6 + noise(h, w, 7, 21) * 0.4 + noise(h, w, 3, 22) * 0.2
    gy, gx = np.gradient(relief)
    logam *= (1 + np.clip((gx - gy) * 0.8, -0.14, 0.16))[..., None]
    logam += (noise(h, w, 3, 16) * 9)[..., None]
    bintik = np.clip((noise(h, w, 4, 18) - 0.5) * 3, 0, 1)
    logam = campur(logam, (174, 156, 112), bintik * 0.28)
    lubang = np.clip((noise(h, w, 5, 24) - 0.55) * 3, 0, 1)
    logam = campur(logam, (38, 30, 22), lubang * 0.4)

    # Tepi luar aus keemasan, tidak rata
    aus = np.clip(3.6 - jarak, 0, 1) * np.clip(0.7 + noise(h, w, 22, 25) * 0.6, 0, 1)
    logam = campur(logam, (184, 165, 118), aus * 0.85)

    alpha = np.clip(np.where(dalam, jarak, -jarak) * s * 0.7 + 0.5, 0, 1)[..., None]
    hasil = latar * (1 - alpha) + np.clip(logam, 0, 255) * alpha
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
img = bpy.data.images.new("Lukisan_MataTombakPerunggu", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_MataTombakPerunggu",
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
nama = "mata_tombak_perunggu"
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
