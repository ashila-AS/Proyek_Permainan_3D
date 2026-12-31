"""
Vas porselen biru-putih (bentuk meiping).
Jalankan di Blender: tab Scripting > Open > Run Script.
Semua motif digambar oleh kode ini, tanpa memuat file gambar.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "vas"
TINGGI = 0.45      # tinggi vas dalam meter
SEGMEN = 96        # kehalusan putaran

# ------------------------------------------------------------------
# 1. Profil vas, diukur dari foto: (y_piksel, radius_piksel)
# ------------------------------------------------------------------
Y_DASAR, Y_ATAS = 692.0, 86.0
R_MAKS = 179.0
PROFIL = [
    (692, 88), (690, 96), (680, 101), (665, 98), (630, 96), (580, 100),
    (530, 109), (480, 122), (440, 133), (400, 148), (350, 166), (320, 172),
    (290, 177), (260, 179), (230, 177), (205, 170), (185, 160), (165, 140),
    (150, 112), (140, 84), (132, 56), (126, 40), (118, 35), (105, 34),
    (99, 36), (96, 43), (89, 44), (86, 41),
]
DALAM = [(86, 33), (92, 29), (118, 27), (140, 34)]   # dinding dalam leher

# ------------------------------------------------------------------
# 2. Kanvas tekstur (koordinat desain mengikuti piksel foto)
# ------------------------------------------------------------------
LEBAR = 2 * math.pi * R_MAKS          # keliling terbesar
TDES = Y_DASAR - Y_ATAS
S = 2                                  # piksel tekstur per satuan desain
W, H = int(round(LEBAR * S)), int(TDES * S)

PUTIH = (222, 227, 228)
TUA = (30, 43, 96)
SEDANG = (55, 77, 138)
MUDA = (118, 138, 178)

rng = np.random.default_rng(7)
kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = PUTIH


def noise(skala):
    kecil = rng.random((H // skala + 2, W // skala + 2)).astype(np.float32)
    y = np.linspace(0, kecil.shape[0] - 1.001, H)
    x = np.linspace(0, kecil.shape[1] - 1.001, W)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = (y - yi)[:, None], (x - xi)[None, :]
    a, b = kecil[yi][:, xi], kecil[yi][:, xi + 1]
    c, d = kecil[yi + 1][:, xi], kecil[yi + 1][:, xi + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


BINTIK = noise(14) * 0.7 + noise(4) * 0.3   # variasi tinta kobalt


def isi(titik, warna):
    """Isi poligon. Otomatis menyambung di jahitan kiri-kanan."""
    p = np.array(titik, np.float32)
    p[:, 0] *= S
    p[:, 1] = (p[:, 1] - Y_ATAS) * S
    x0, x1 = int(p[:, 0].min()) - 1, int(p[:, 0].max()) + 2
    y0 = max(int(p[:, 1].min()) - 1, 0)
    y1 = min(int(p[:, 1].max()) + 2, H)
    if x1 <= x0 or y1 <= y0:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    dalam = np.zeros(gx.shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
        if ay == by:
            continue
        potong = (ay > gy) != (by > gy)
        dalam ^= potong & (gx < (bx - ax) * (gy - ay) / (by - ay) + ax)
    iy, ix = np.nonzero(dalam)
    iy, ix = iy + y0, (ix + x0) % W
    w = np.array(warna, np.float32)
    if warna != PUTIH:
        kanvas[iy, ix] = w + (BINTIK[iy, ix, None] - 0.5) * 40
    else:
        kanvas[iy, ix] = w


def elips(cx, cy, rx, ry, warna, putar=0.0):
    t = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    c, s = math.cos(putar), math.sin(putar)
    x, y = rx * np.cos(t), ry * np.sin(t)
    isi(np.c_[cx + x * c - y * s, cy + x * s + y * c], warna)


def garis(titik, tebal, warna=TUA, ujung=None):
    """Goresan kuas; tebal bisa mengecil sampai `ujung`."""
    p = np.array(titik, float)
    n = len(p) - 1
    ujung = tebal if ujung is None else ujung
    for i in range(n):
        a, b = p[i], p[i + 1]
        d = b - a
        pj = math.hypot(*d)
        if pj < 1e-6:
            continue
        t = (tebal + (ujung - tebal) * i / n) / 2
        nx, ny = -d[1] / pj * t, d[0] / pj * t
        isi([a + (nx, ny), b + (nx, ny), b - (nx, ny), a - (nx, ny)], warna)
        elips(b[0], b[1], t, t, warna)


def bezier(p0, p1, p2, p3, n=26):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(lambda q: np.array(q, float), (p0, p1, p2, p3))
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


def spiral(cx, cy, r, awal, arah, tebal, warna=TUA, putaran=1.3):
    t = np.linspace(0, 1, 30)
    sudut = awal + arah * t * putaran * 2 * math.pi
    jari = r * (1 - 0.75 * t)
    garis(np.c_[cx + jari * np.cos(sudut), cy + jari * np.sin(sudut)],
          tebal, warna, tebal * 0.5)


def arah_titik(x, y, sudut, jarak, samping=0.0):
    c, s = math.cos(sudut), math.sin(sudut)
    return (x + c * jarak - s * samping, y + s * jarak + c * samping)


def daun(x, y, derajat, panjang, lebar):
    """Daun runcing bergerigi dengan tulang daun putih."""
    a = math.radians(derajat)
    kiri, kanan = [], []
    for i, t in enumerate(np.linspace(0, 1, 17)):
        w = lebar / 2 * math.sin(math.pi * t ** 0.75) * (1.0 if i % 3 else 0.68)
        kiri.append(arah_titik(x, y, a, panjang * t, w))
        kanan.append(arah_titik(x, y, a, panjang * t, -w))
    isi(kiri + kanan[::-1], TUA)
    garis([arah_titik(x, y, a, panjang * t, math.sin(t * 3) * lebar * 0.06)
           for t in np.linspace(0.08, 0.8, 8)], 1.6, MUDA, 0.6)


def kelopak(x, y, derajat, panjang, lebar, warna=TUA):
    """Kelopak berbentuk tetes: tepi biru, garis putih, isi biru."""
    a = math.radians(derajat)

    def bentuk(sk, geser):
        atas, bawah = [], []
        for t in np.linspace(0, 1, 16):
            w = lebar / 2 * sk * math.sin(math.pi * t ** 0.9) ** 0.7 * (0.45 + 0.75 * t)
            d = geser + panjang * sk * t
            atas.append(arah_titik(x, y, a, d, w))
            bawah.append(arah_titik(x, y, a, d, -w))
        return atas + bawah[::-1]

    isi(bentuk(1.0, 0), TUA)
    isi(bentuk(0.82, panjang * 0.09), PUTIH)
    isi(bentuk(0.66, panjang * 0.22), warna)


def bunga_bulat(cx, cy, r):
    """Bunga roset (kanan pada foto)."""
    for jumlah, jarak, besar, geser in ((10, 0.74, 0.27, 0), (8, 0.43, 0.21, 22)):
        for i in range(jumlah):
            a = math.radians(i * 360 / jumlah + geser)
            px, py = cx + r * jarak * math.cos(a), cy + r * jarak * math.sin(a)
            for k, w in ((1.0, TUA), (0.8, PUTIH), (0.64, SEDANG)):
                elips(px, py, r * besar * k, r * besar * k, w)
            elips(cx + r * (jarak - 0.07) * math.cos(a),
                  cy + r * (jarak - 0.07) * math.sin(a), r * 0.09, r * 0.09, TUA)
    for k, w in ((0.27, TUA), (0.22, PUTIH), (0.17, SEDANG)):
        elips(cx, cy, r * k, r * k, w)
    for i in (-1, 0, 1):
        garis([(cx - r * 0.12, cy + i * r * 0.08), (cx + r * 0.12, cy + i * r * 0.08)], 1.5, MUDA)
        garis([(cx + i * r * 0.08, cy - r * 0.12), (cx + i * r * 0.08, cy + r * 0.12)], 1.5, MUDA)


def bunga_peony(cx, cy, r):
    """Bunga besar berlapis (kiri pada foto)."""
    for d in (-175, -140, -108, -74, -40, -5):
        kelopak(cx, cy + r * 0.05, d, r, r * 0.52, SEDANG)
    for d in (15, 48, 82, 118, 152, 180):
        kelopak(cx, cy + r * 0.1, d, r * 0.92, r * 0.34)
    for d in (-140, -90, -40):
        kelopak(cx, cy + r * 0.2, d, r * 0.66, r * 0.42)
    elips(cx, cy + r * 0.2, r * 0.3, r * 0.34, TUA)
    elips(cx, cy + r * 0.2, r * 0.23, r * 0.27, PUTIH)
    for i in range(-2, 3):
        for j in range(-2, 3):
            if i * i + j * j <= 5:
                elips(cx + i * r * 0.08, cy + r * 0.2 + j * r * 0.09, r * 0.026, r * 0.026, TUA)


def kuncup(x, y, r):
    for d in (-135, -45, -90):
        kelopak(x, y + r * 0.6, d, r * 1.5, r * 0.95, SEDANG)
    for d in (-170, -10, 40, 140):
        daun(x, y + r * 0.55, d, r * 1.35, r * 0.55)


def teratai(cx, cy, r):
    """Bunga teratai di bahu vas."""
    for d in (-180, -148, -116, -64, -32, 0, 28, 152, -90):
        kelopak(cx, cy + r * 0.15, d, r, r * 0.46, SEDANG)
    for d in (-130, -90, -50):
        kelopak(cx, cy + r * 0.3, d, r * 0.72, r * 0.36)
    elips(cx, cy + r * 0.32, r * 0.36, r * 0.22, TUA)
    for i in (-2, -1, 0, 1, 2):
        elips(cx + i * r * 0.12, cy + r * 0.3, r * 0.035, r * 0.08, MUDA)


def pita(y, tebal, warna=SEDANG):
    isi([(0, y), (LEBAR, y), (LEBAR, y + tebal), (0, y + tebal)], warna)


def sulur(y, tinggi, jumlah):
    """Pita ombak bergulung (tipis, di atas dan bawah)."""
    p = LEBAR / jumlah
    for i in range(jumlah):
        x = i * p
        garis(bezier((x, y), (x + p * .3, y - tinggi), (x + p * .7, y + tinggi), (x + p, y)), 2.2, SEDANG)
        spiral(x + p * .25, y + tinggi * .12, tinggi * .42, -1.6, 1, 1.8, SEDANG, 1.0)
        spiral(x + p * .75, y - tinggi * .12, tinggi * .42, 1.6, 1, 1.8, SEDANG, 1.0)


# ------------------------------------------------------------------
# 3. Menggambar motif. X tengah = sisi depan vas
# ------------------------------------------------------------------
TENGAH = LEBAR / 2
P2 = LEBAR / 2          # motif diulang 2x keliling

# Garis pembatas
for y, t in ((142, 2), (146, 1.2), (160, 1.2), (236, 1.2), (241, 3),
             (466, 3), (471, 1.2), (489, 1.5), (493, 3), (668, 2), (680, 1.5)):
    pita(y, t)
sulur(153, 7, 30)
sulur(480, 9, 26)

# Bahu: teratai dan sulur
for k in range(2):
    o = TENGAH + k * P2
    batang = []
    for x0, naik in ((-P2 / 2, 1), (0, -1)):
        batang.extend(bezier((o + x0, 198), (o + x0 + P2 * .17, 198 - 40 * naik),
                             (o + x0 + P2 * .33, 198 + 40 * naik), (o + x0 + P2 / 2, 198)))
    garis(batang, 3)
    for dx in (-262, -215, -88, -52, -10, 30, 68, 190, 230):
        y = 198 + 19 * math.sin(2 * math.pi * dx / P2)
        sisi = 1 if int(dx) % 4 < 2 else -1
        daun(o + dx, y, -40 if sisi < 0 else 45, 30, 13)
        spiral(o + dx + 12, y - 15 * sisi, 9, 0, sisi, 2.4)
    teratai(o - 142, 196, 38)
    teratai(o + 132, 198, 36)

# Badan: bunga, batang, daun
for k in range(2):
    o = TENGAH + k * P2

    def t(x, y):
        return (o + x, y)

    utama = [
        (t(-281, 330), t(-240, 250), t(-190, 260), t(-130, 290)),
        (t(-130, 290), t(-40, 270), t(-20, 340), t(-5, 390)),
        (t(-5, 390), t(10, 440), t(70, 460), t(130, 430)),
        (t(130, 430), t(200, 410), t(170, 300), t(281, 330)),
        (t(-5, 390), t(-60, 420), t(-80, 450), t(-140, 440)),
        (t(-10, 355), t(10, 320), t(0, 300), t(5, 285)),
        (t(5, 385), t(40, 340), t(20, 300), t(60, 280)),
    ]
    for seg in utama:
        garis(bezier(*seg), 5, TUA, 3)

    for x, y, d, p, l in (
        (-30, 300, 185, 62, 40), (-10, 300, -55, 50, 30), (40, 292, -15, 66, 40),
        (75, 285, 25, 52, 32), (-55, 275, -165, 48, 28), (-20, 385, 150, 60, 36),
        (0, 392, 100, 66, 40), (-5, 400, 55, 48, 28), (25, 445, -20, 55, 30),
        (-75, 440, 160, 58, 30), (-60, 430, 40, 40, 22), (90, 445, 20, 60, 32),
        (-210, 270, -20, 55, 30), (-200, 265, 160, 50, 28), (150, 280, -30, 55, 32),
        (185, 300, 60, 45, 28), (215, 385, 70, 60, 34), (240, 320, -10, 55, 30),
        (-260, 400, 110, 60, 34), (-245, 360, 40, 45, 26), (-200, 440, 15, 60, 30),
        (185, 430, 130, 45, 24),
    ):
        daun(o + x, y, d, p, l)

    for x, y, r, a, m in ((-55, 345, 15, 0, 1), (35, 360, 13, 2, -1), (55, 420, 14, 3, 1),
                          (-95, 285, 11, 1, -1), (265, 420, 18, 4, 1), (-240, 300, 14, 2, 1)):
        spiral(o + x, y, r, a, m, 3)

    bunga_peony(o - 143, 372, 70)
    bunga_bulat(o + 108, 358, 64)
    kuncup(o + 6, 272, 19)
    kuncup(o + 262, 385, 18)

# Panel bawah (8 panel mengelilingi vas)
LP = LEBAR / 8
for i in range(8):
    c = TENGAH + i * LP
    h = LP / 2 - 6
    for dalam, tebal, warna in ((0, 6, TUA), (9, 2, SEDANG)):
        a = h - dalam
        atas = 500 + dalam
        garis([(c - a, 668), (c - a, atas + 16)], tebal, warna)
        garis(bezier((c - a, atas + 16), (c - a, atas - 4), (c - a * .3, atas + 8), (c, atas)), tebal, warna)
        garis(bezier((c, atas), (c + a * .3, atas + 8), (c + a, atas - 4), (c + a, atas + 16)), tebal, warna)
        garis([(c + a, atas + 16), (c + a, 668)], tebal, warna)
    # hiasan gantung: simpul atas lalu pasangan ikal yang makin mengecil
    for dx, dy, r in ((-9, 527, 9), (9, 527, 9), (0, 520, 8)):
        elips(c + dx, dy, r, r * .8, TUA)
    garis([(c, 530), (c, 635)], 4, TUA, 2)
    for y, r in ((549, 14), (579, 13), (607, 10.5)):
        spiral(c - r, y, r, 0, -1, 5)
        spiral(c + r, y, r, math.pi, 1, 5)
    isi([(c - 8, 624), (c, 628), (c + 8, 624), (c, 652)], TUA)

kanvas += (noise(3) - 0.5)[..., None] * 7
kanvas = np.clip(kanvas, 0, 255) / 255.0


# ------------------------------------------------------------------
# 4. Membuat model di Blender
# ------------------------------------------------------------------
def material(nama, warna=None, gambar=None, kasar=0.18):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = kasar
    if gambar:
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = gambar
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        lin = [(c / 255) ** 2.2 for c in warna]
        bsdf.inputs["Base Color"].default_value = (*lin, 1)
    return m


def buat_vas():
    # kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
    for lama in list(bpy.context.scene.objects):
        if lama.type == 'MESH':
            bpy.data.objects.remove(lama, do_unlink=True)

    img = bpy.data.images.new(NAMA_FILE + "_tekstur", W, H, alpha=True)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = kanvas[::-1]          # Blender mulai dari baris bawah
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mats = [material("Glasir_Motif", gambar=img),
            material("Glasir_Putih", PUTIH),
            material("Tanah_Liat", (190, 172, 145), kasar=0.8)]

    skala = TINGGI / TDES
    profil = PROFIL + DALAM
    verts, faces, uvs, idx = [], [], [], []
    for y, r in profil:
        for i in range(SEGMEN):
            th = -math.pi + 2 * math.pi * i / SEGMEN
            verts.append((r * skala * math.sin(th), -r * skala * math.cos(th),
                          (Y_DASAR - y) * skala))
    for j in range(len(profil) - 1):
        for i in range(SEGMEN):
            n = (i + 1) % SEGMEN
            faces.append((j * SEGMEN + i, j * SEGMEN + n,
                          (j + 1) * SEGMEN + n, (j + 1) * SEGMEN + i))
            v0 = (Y_DASAR - profil[j][0]) / TDES
            v1 = (Y_DASAR - profil[j + 1][0]) / TDES
            u0, u1 = i / SEGMEN, (i + 1) / SEGMEN
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            idx.append(0 if j < len(PROFIL) - 1 else 1)

    # alas bawah (tanah liat) dan dasar bagian dalam
    akhir = (len(profil) - 1) * SEGMEN
    faces.append(tuple(range(SEGMEN))[::-1])
    faces.append(tuple(range(akhir, akhir + SEGMEN)))
    uvs += [[(0, 0)] * SEGMEN, [(0, 0)] * SEGMEN]
    idx += [2, 1]

    mesh = bpy.data.meshes.new(NAMA_FILE)
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    lapisan = mesh.uv_layers.new(name="UVMap")
    for poli, uv, mi in zip(mesh.polygons, uvs, idx):
        poli.material_index = mi
        poli.use_smooth = len(poli.vertices) == 4
        for loop, koordinat in zip(poli.loop_indices, uv):
            lapisan.data[loop].uv = koordinat
    mesh.update()

    obj = bpy.data.objects.new(NAMA_FILE, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


buat_vas()

# ------------------------------------------------------------------
# 5. Ekspor GLB
# ------------------------------------------------------------------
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
