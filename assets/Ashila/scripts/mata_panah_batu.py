"""
Lukisan 3D "Mata Panah Batu" untuk aset museum.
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
# BAGIAN 1: MELUKIS MATA PANAH BATU
# ============================================================
# Koordinat mengikuti kanvas acuan 612 x 380 (ujung runcing di kiri)
# Garis luar mata panah: tepi atas, pangkal dengan dua takik, lalu tepi bawah
GARIS_LUAR = [
    (37, 193), (52, 173), (80, 156), (110, 146), (150, 132), (190, 121), (240, 110),
    (290, 102), (340, 95), (390, 88), (440, 79), (478, 73), (505, 77), (509, 90),
    (505, 112), (506, 130), (517, 134), (524, 117), (534, 107), (548, 116), (562, 138),
    (570, 168), (572, 205), (571, 240), (564, 268), (550, 287), (537, 283), (532, 266),
    (523, 261), (518, 268), (521, 288), (522, 308), (513, 315), (480, 311), (440, 304),
    (390, 302), (340, 299), (290, 293), (240, 284), (190, 271), (150, 260), (105, 243),
    (80, 232), (55, 214),
]

# Warna batu berubah dari ujung ke pangkal: (posisi x, warna RGB)
GRADASI = [
    (37, (158, 76, 50)), (75, (186, 128, 90)), (140, (160, 134, 116)), (215, (140, 126, 116)),
    (290, (165, 140, 128)), (340, (172, 134, 118)), (420, (164, 128, 108)),
    (500, (158, 108, 84)), (575, (170, 118, 94)),
]

# Guratan punggungan di permukaan
RETAKAN = [
    [(60, 186), (110, 190), (160, 178), (205, 196)],
    [(205, 122), (232, 160), (262, 196), (285, 240), (275, 280)],
    [(232, 178), (275, 215), (300, 210)],
    [(300, 200), (350, 196), (395, 208), (440, 190), (505, 200)],
    [(395, 244), (420, 236), (445, 252), (452, 296)],
    [(478, 90), (470, 140), (492, 170), (540, 180)],
    [(330, 298), (345, 262), (370, 245)],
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
    s = w * 0.88 / 535.0
    px = (xx - w / 2) / s + 305
    py = (yy - h / 2) / s + 194

    wx = px + noise(h, w, 30, 1) * 4 + noise(h, w, 10, 2) * 2
    wy = py + noise(h, w, 30, 3) * 4 + noise(h, w, 10, 4) * 2
    ex = px + noise(h, w, 18, 5) * 1.8 + noise(h, w, 8, 6) * 1.2
    ey = py + noise(h, w, 18, 7) * 1.8 + noise(h, w, 8, 8) * 1.2

    # Latar putih gading
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (240, 237, 231)
    latar -= (pudar * 30)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]
    bayang = jarak_ke_garis(px - 7, py - 11, GARIS_LUAR)
    bayang = np.where(di_dalam(px - 7, py - 11, GARIS_LUAR), -bayang, bayang)
    latar = campur(latar, (125, 112, 100), np.clip((18 - bayang) / 32, 0, 1) * 0.45)

    # Warna dasar: gradasi mendatar dari ujung ke pangkal
    posisi = wx + noise(h, w, 80, 11) * 30
    batu = np.stack([np.interp(posisi, [g[0] for g in GRADASI], [g[1][k] for g in GRADASI])
                     for k in range(3)], axis=-1)

    # Bercak abu-abu kebiruan, merah muda, dan krem
    batu = campur(batu, (128, 124, 122), np.clip(noise(h, w, 75, 12) * 1.2, 0, 0.35))
    batu = campur(batu, (182, 122, 108), np.clip(noise(h, w, 55, 13) * 1.1, 0, 0.28))
    batu = campur(batu, (212, 190, 168), np.clip(noise(h, w, 30, 14) - 0.3, 0, 0.6))

    # Bekas serpihan: cekungan lonjong berjajar dari tepi ke tengah
    acak = np.random.default_rng(30)
    serpihan = []
    for i in range(len(GARIS_LUAR)):
        ax, ay = GARIS_LUAR[i]
        bx, by = GARIS_LUAR[(i + 1) % len(GARIS_LUAR)]
        for t in np.arange(0, 1, 22 / max(math.hypot(bx - ax, by - ay), 22)):
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            tarik = acak.uniform(0.15, 0.35)
            serpihan.append((x + (305 - x) * tarik * 0.2, y + (194 - y) * tarik,
                             acak.uniform(13, 24), acak.uniform(17, 34)))
    serpihan += [(acak.uniform(90, 500), acak.uniform(140, 250),
                  acak.uniform(18, 36), acak.uniform(13, 26)) for _ in range(26)]
    for cx, cy, rx, ry in serpihan:
        u, v = (wx - cx) / rx, (wy - cy) / ry
        r = np.hypot(u, v)
        isi = np.clip((1 - r) * 3, 0, 1)
        batu += (isi * np.clip(v - u * 0.6, -1, 1) * 34)[..., None]
        bibir = np.clip(1 - np.abs(r - 1) * 10, 0, 1) * np.clip(v + u * 0.3, 0, 1)
        batu = campur(batu, (228, 208, 190), bibir * 0.6)

    # Guratan: garis gelap dengan pantulan terang di bawahnya
    for garis in RETAKAN:
        for geser, warna, kuat in ((2.0, (226, 206, 188), 0.3), (0.0, (90, 66, 54), 0.32)):
            d = np.full(wx.shape, 1e9)
            for (ax, ay), (bx, by) in zip(garis, garis[1:]):
                d = np.minimum(d, jarak_ke_garis(wx, wy - geser, [(ax, ay), (bx, by)]))
            batu = campur(batu, warna, np.clip(1.6 - d, 0, 1) * kuat)

    # Tekstur halus batu
    relief = noise(h, w, 28, 20) + noise(h, w, 12, 21) * 0.45 + noise(h, w, 5, 22) * 0.18
    gy, gx = np.gradient(relief)
    batu *= (1 + np.clip((gx - gy) * 1.0, -0.14, 0.16))[..., None]
    batu += (noise(h, w, 3, 16) * 7)[..., None]
    bintik = np.clip((noise(h, w, 4, 18) - 0.55) * 3, 0, 1)
    batu = campur(batu, (96, 74, 62), bintik * 0.35)

    # Volume: tepi bawah lebih gelap, tepi atas sedikit terang
    jarak = jarak_ke_garis(ex, ey, GARIS_LUAR)
    dalam = di_dalam(ex, ey, GARIS_LUAR)
    pinggir = np.clip(1 - jarak / 26, 0, 1) ** 1.5
    batu *= (1 - pinggir * np.clip((py - 185) / 110, -0.25, 1) * 0.42)[..., None]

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
img = bpy.data.images.new("Lukisan_MataPanahBatu", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_MataPanahBatu",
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
nama = "mata_panah_batu"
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
