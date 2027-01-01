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
# BAGIAN 1: MELUKIS PISAU SERPIH BATU
# ============================================================
GESER, PUTAR = (-0.013, 0.026), 0
# (garis luar, punggungan atas, punggungan bawah, posisi, sudut)
SERPIH = [
    ([(-0.13, -0.36), (0.09, -0.29), (0.19, -0.02), (0.11, 0.22), (-0.02, 0.39),
      (-0.16, 0.12), (-0.19, -0.14)], (0.01, 0.14), (-0.03, -0.20), (-0.38, 0.0), 14),
    ([(-0.12, -0.27), (0.13, -0.23), (0.17, 0.06), (0.03, 0.31), (-0.14, 0.10)],
     (-0.01, 0.10), (0.02, -0.11), (0.07, -0.02), -12),
    ([(-0.09, -0.20), (0.11, -0.15), (0.14, 0.10), (-0.01, 0.23), (-0.14, 0.03)],
     (0.02, 0.08), (0.0, -0.04), (0.46, 0.0), 28),
]


def pindah(titik, pos, sudut):
    c, s = math.cos(math.radians(sudut)), math.sin(math.radians(sudut))
    return [(pos[0] + c * x - s * y, pos[1] + s * x + c * y) for x, y in titik]


def siluet_benda(px, py):
    return np.max([sdf_poli(px, py, pindah(o, pos, a)) for o, _, _, pos, a in SERPIH], axis=0)


def lukis_benda(h, w, hasil, px, py):
    for nomor, (luar, atas, bawah, pos, sudut) in enumerate(SERPIH):
        luar = pindah(luar, pos, sudut)
        atas, bawah = pindah([atas, bawah], pos, sudut)
        sdf = sdf_poli(px, py, luar)
        wx = px + noise(h, w, 22, 50 + nomor) * 0.006
        wy = py + noise(h, w, 22, 60 + nomor) * 0.006

        # Bidang serpihan: segitiga dari punggungan ke tiap sisi
        cat = np.zeros((h, w, 3)) + (112, 88, 68)
        garis = [[atas, bawah]]
        for i, p in enumerate(luar):
            q = luar[(i + 1) % len(luar)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dekat = atas if math.dist(atas, (mx, my)) < math.dist(bawah, (mx, my)) else bawah
            arah = math.atan2(my - pos[1], mx - pos[0])
            terang = math.cos(arah - math.radians(45)) * 38 + (i % 2) * 10 - 5
            bidang = di_dalam(wx, wy, [p, q, dekat])
            # gelombang bekas pukulan pada rijang
            riak = np.sin(np.hypot(wx - mx, wy - my) * 190) * 6
            cat = np.where(bidang[..., None], np.array((112, 88, 68)) + (terang + riak)[..., None], cat)
            garis.append([dekat, p])
        cat += (noise(h, w, 45, 70 + nomor) * 18 + noise(h, w, 8, 71) * 8 + noise(h, w, 2, 72) * 6)[..., None]
        cat = campur(cat, (170, 130, 90), np.clip(noise(h, w, 55, 73 + nomor) - 0.15, 0, 0.5))
        for g in garis:
            cat = campur(cat, (214, 190, 160), np.clip(1 - jarak_ke_garis(wx, wy, g, False) / 0.004, 0, 1) * 0.6)
        # tepi tajam yang tipis dan terang
        cat += (np.clip(1 - sdf / 0.012, 0, 1) * 42)[..., None]

        bayang = sdf_poli(px + 0.016, py + 0.02, luar)
        hasil = campur(hasil, (80, 68, 58), np.clip((bayang + 0.015) / 0.03, 0, 1) * 0.3)
        hasil = tempel(hasil, cat, sdf)
    return hasil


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


def sdf_poli(px, py, titik):
    """Jarak bertanda ke poligon: positif di dalam, negatif di luar."""
    j = jarak_ke_garis(px, py, titik, True)
    return np.where(di_dalam(px, py, titik), j, -j)


def sdf_tabung(px, py, jalur):
    """Bentuk memanjang dari [(x, y, radius), ...].
    Hasil: jarak bertanda, posisi melintang (-1..1), posisi memanjang."""
    sdf = np.full(px.shape, -1e9)
    lintang = np.zeros(px.shape)
    panjang = np.zeros(px.shape)
    awal = 0.0
    for (ax, ay, ar), (bx, by, br) in zip(jalur, jalur[1:]):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / (L * L), 0, 1)
        r = ar + (br - ar) * t
        d = r - np.hypot(px - ax - t * dx, py - ay - t * dy)
        baru = d > sdf
        sisi = (dx * (py - ay) - dy * (px - ax)) / L
        sisi = sisi if dx >= 0 else -sisi
        lintang = np.where(baru, np.clip(sisi / r, -1, 1), lintang)
        panjang = np.where(baru, awal + t * L, panjang)
        sdf = np.maximum(sdf, d)
        awal += L
    return sdf, lintang, panjang


def tempel(dasar, warna, sdf):
    """Menimpa lapisan cat baru di atas lukisan (tepi halus)."""
    alpha = np.clip(sdf * PPU + 0.5, 0, 1)[..., None]
    return dasar * (1 - alpha) + np.clip(warna, 0, 255) * alpha


def cat_tabung(sdf, lintang, warna):
    """Warna dasar dengan kesan bulat, cahaya dari atas."""
    terang = 0.62 + 0.55 * np.sqrt(np.clip(1 - (lintang - 0.3) ** 2 * 0.75, 0, 1))
    cat = np.array(warna, dtype=float) * terang[..., None]
    return cat * (1 - np.clip(1 - sdf / 0.012, 0, 1) * 0.3)[..., None]


def cat_kayu(h, w, sdf, lintang, panjang):
    cat = cat_tabung(sdf, lintang, (138, 92, 55))
    goyang = noise(h, w, 60, 31) * 2.5 + noise(h, w, 18, 32) * 0.8
    serat = np.sin(lintang * 17 + panjang * 4 + goyang)
    cat += (serat * 14 + np.clip(serat - 0.7, 0, 1) * -60)[..., None]
    cat += (noise(h, w, 4, 33) * 9)[..., None]
    return cat


def tali(h, w, hasil, px, py, jalur):
    """Satu untai tali: bayangan tipis, lalu pilinan."""
    bayang = sdf_tabung(px + 0.008, py + 0.012, jalur)[0]
    hasil = campur(hasil, (70, 50, 35), np.clip(bayang * PPU / 6 + 0.6, 0, 1) * 0.35)
    sdf, lin, pjg = sdf_tabung(px, py, jalur)
    cat = cat_tabung(sdf, lin, (184, 146, 92))
    pilin = np.sin(pjg * 260 + lin * 2.5)
    cat += (pilin * 20 + noise(h, w, 3, 41) * 12)[..., None]
    return tempel(hasil, cat, sdf)


def lukis(w, h):
    """Menghasilkan array (h, w, 3) berisi lukisan, baris 0 = atas."""
    global PPU
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    PPU = w / 1.81                      # piksel per satuan gambar
    sx = (xx - w / 2) / PPU - GESER[0]
    sy = (h / 2 - yy) / PPU - GESER[1]
    c, s = math.cos(math.radians(PUTAR)), math.sin(math.radians(PUTAR))
    px, py = c * sx + s * sy, -s * sx + c * sy
    # Tepi sedikit bergelombang supaya terasa digambar tangan
    px = px + noise(h, w, 30, 1) * 0.004 + noise(h, w, 9, 2) * 0.0015
    py = py + noise(h, w, 30, 3) * 0.004 + noise(h, w, 9, 4) * 0.0015

    # ---------- Latar abu-abu muda ----------
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    latar = np.zeros((h, w, 3)) + (233, 231, 228)
    latar -= (pudar * 34)[..., None]
    latar += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]

    # Bayangan lembut di belakang benda (jatuh ke kiri bawah)
    bx, by = px + 0.028, py + 0.035
    siluet = siluet_benda(bx, by)
    latar = campur(latar, (120, 112, 104), np.clip((siluet + 0.045) / 0.08, 0, 1) * 0.45)

    hasil = lukis_benda(h, w, latar, px, py)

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
img = bpy.data.images.new("Lukisan_PisauSerpih", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_PisauSerpih",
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
