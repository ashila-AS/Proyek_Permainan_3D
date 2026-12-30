"""
Lukisan 3D "Mata Tombak Bergerigi dari Tulang" untuk aset museum.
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
# BAGIAN 1: MELUKIS MATA TOMBAK BERGERIGI DARI TULANG
# ============================================================
# Koordinat mengikuti kanvas acuan 800 x 800 (ujung runcing di atas)
# Setengah lebar batang utama: (posisi y, setengah lebar)
BATANG = [
    (50, 1), (110, 17), (180, 29), (300, 34), (450, 35), (560, 33),
    (610, 27), (640, 36), (665, 25), (730, 20), (752, 11),
]
# Posisi y awal setiap gerigi (kiri dan kanan dibuat berselang-seling)
GERIGI_KANAN = [150, 265, 380, 495]
GERIGI_KIRI = [208, 323, 438]


def lebar_batang(y):
    return float(np.interp(y, [b[0] for b in BATANG], [b[1] for b in BATANG]))


def buat_sisi(arah, gerigi):
    """Titik tepi satu sisi, dari atas ke bawah. arah: 1 kanan, -1 kiri."""
    blok = [(y, [(setengah, y)]) for y, setengah in BATANG
            if not any(a - 4 <= y <= a + 108 for a in gerigi)]
    for y in gerigi:
        blok.append((y, titik_gerigi(y)))
    hasil = []
    for _, isi in sorted(blok):
        hasil += [(400 + arah * x, y) for x, y in isi]
    return hasil


def titik_gerigi(y):
    return [
        (lebar_batang(y), y),
        (lebar_batang(y + 50) + 23, y + 56),
        (lebar_batang(y + 100) + 40, y + 108),
        (lebar_batang(y + 84) + 17, y + 88),
        (lebar_batang(y + 80) - 4, y + 78),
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
    s = h * 0.90 / 702.0
    px = (xx - w / 2) / s + 400
    py = (yy - h / 2) / s + 401

    ex = px + noise(h, w, 12, 5) * 1.0 + noise(h, w, 5, 6) * 0.7
    ey = py + noise(h, w, 12, 7) * 1.0 + noise(h, w, 5, 8) * 0.7
    garis = buat_sisi(1, GERIGI_KANAN) + buat_sisi(-1, GERIGI_KIRI)[::-1]

    # Latar putih gading
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (240, 237, 231)
    latar -= (pudar * 30)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]
    bayang = jarak_ke_garis(px - 8, py - 10, garis)
    bayang = np.where(di_dalam(px - 8, py - 10, garis), -bayang, bayang)
    latar = campur(latar, (125, 112, 100), np.clip((18 - bayang) / 32, 0, 1) * 0.45)

    # Warna dasar tulang: gradasi dari ujung ke pangkal
    tulang = np.stack([np.interp(py, [50, 140, 450, 620, 752],
                                 [c[k] for c in ((176, 128, 80), (222, 196, 150),
                                  (228, 204, 160), (196, 150, 98), (152, 104, 66))])
                       for k in range(3)], axis=-1)

    # Volume batang: sisi kiri terang, sisi kanan lebih gelap
    lebar = np.interp(py, [b[0] for b in BATANG], [b[1] for b in BATANG])
    u = np.clip((px - 400) / np.maximum(lebar, 1), -1.3, 1.3)
    cahaya = np.interp(u, [-1.3, -1, -0.4, 0, 0.5, 1, 1.3],
                       [0.95, 0.84, 1.10, 1.02, 0.84, 0.68, 0.80])
    tulang *= cahaya[..., None]

    # Serat memanjang, bercak umur, dan pori
    serat = noise(h, w // 6 + 2, 9, 11)
    serat = np.array([np.interp(np.arange(w) / 6, np.arange(serat.shape[1]), b) for b in serat])
    tulang += (serat * 13)[..., None]
    tulang = campur(tulang, (140, 90, 50), np.clip(noise(h, w, 55, 12) - 0.05, 0, 0.5))
    tulang = campur(tulang, (244, 228, 196), np.clip(noise(h, w, 25, 13) - 0.25, 0, 0.5))
    pori = np.clip((noise(h, w, 3, 18) - 0.5) * 3, 0, 1)
    tulang = campur(tulang, (112, 72, 44), pori * 0.4)

    # Punggungan tengah dan retakan halus
    ada = (py > 75) & (py < 590)
    tulang = campur(tulang, (250, 236, 204), np.clip(1 - np.abs(ex - 397) / 3.5, 0, 1) * ada * 0.6)
    tulang = campur(tulang, (130, 92, 58), np.clip(1 - np.abs(ex - 402) / 3, 0, 1) * ada * 0.55)
    for jalur in ([(386, 250), (392, 290), (387, 330), (391, 356)],
                  [(418, 470), (411, 505), (415, 540)],
                  [(400, 672), (394, 705), (398, 740)]):
        d = np.full(ex.shape, 1e9)
        for a, b in zip(jalur, jalur[1:]):
            d = np.minimum(d, jarak_ke_garis(ex, ey, [a, b]))
        tulang = campur(tulang, (104, 68, 42), np.clip(1.6 - d, 0, 1) * 0.6)

    # Alur ikatan di pangkal
    for y_alur in (662, 678, 694, 710):
        lengkung = y_alur + 6 * (1 - np.clip((ex - 400) / 26, -1, 1) ** 2)
        tulang = campur(tulang, (86, 52, 30), np.clip(3.2 - np.abs(ey - lengkung), 0, 1) * 0.8)
        tulang = campur(tulang, (240, 216, 176), np.clip(2.2 - np.abs(ey - lengkung - 4.5), 0, 1) * 0.6)

    # Tekstur permukaan
    relief = noise(h, w, 10, 20) * 0.6 + noise(h, w, 4, 21) * 0.4
    gy, gx = np.gradient(relief)
    tulang *= (1 + np.clip((gx - gy) * 0.5, -0.12, 0.14))[..., None]
    tulang += (noise(h, w, 2.5, 16) * 7)[..., None]

    jarak = jarak_ke_garis(ex, ey, garis)
    dalam = di_dalam(ex, ey, garis)
    tulang = campur(tulang, (112, 70, 40), np.clip(1 - jarak / 5, 0, 1) * 0.45)

    alpha = np.clip(np.where(dalam, jarak, -jarak) * s * 0.9 + 0.5, 0, 1)[..., None]
    hasil = latar * (1 - alpha) + np.clip(tulang, 0, 255) * alpha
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
img = bpy.data.images.new("Lukisan_MataTombakBergerigi", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_MataTombakBergerigi",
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
nama = "mata_tombak_bergerigi"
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
