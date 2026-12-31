"""
Topeng Panji Kelono.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Wajah dilukis oleh kode; mata, gigi, kumis, rambut, dan mahkota dibuat timbul.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "topeng_panji_kelono"
TINGGI = 0.35          # meter

# Semua ukuran memakai piksel foto: x ke kanan, y ke bawah, d maju ke penonton
CX, Y_BAWAH, Y_ATAS = 375.0, 472.0, 40.0
SK = TINGGI / (Y_BAWAH - Y_ATAS)
U0, U1, V0, V1 = 195.0, 555.0, 30.0, 480.0     # area tekstur
S = 3

# setengah lebar topeng pada tiap ketinggian
LY = [40, 46, 58, 70, 90, 110, 140, 170, 260, 330, 370, 400, 430, 450, 462, 468, 472]
LW = [8, 66, 110, 128, 147, 158, 166, 170, 170, 160, 148, 135, 108, 85, 62, 45, 12]


def kedalaman(x, y):
    w = np.interp(y, LY, LW)
    t = np.clip((x - CX) / w, -1, 1)
    v = (y - 250) / 240
    d = 125 * np.clip(1 - t * t, 0, 1) ** .5 * np.clip(1 - .55 * v * v, .2, 1)

    def benjol(cx, cy, rx, ry, h):
        return h * np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))

    for sisi in (-1, 1):
        d = d + benjol(CX + sisi * 72, 213, 52, 17, 14)     # alis
        d = d - benjol(CX + sisi * 76, 250, 34, 24, 10)     # rongga mata
        d = d + benjol(CX + sisi * 90, 305, 38, 30, 12)     # pipi
        d = d + benjol(CX + sisi * 28, 290, 17, 13, 17)     # cuping hidung
    k = np.clip((y - 215) / 75, 0, 1)                       # batang hidung
    d = d + np.where((y > 205) & (y < 305),
                     55 * k * np.exp(-((x - CX) / (13 + 16 * k)) ** 2)
                     * np.clip((305 - y) / 15, 0, 1), 0)
    d = d + benjol(CX, 370, 80, 42, 16)                     # mulut maju
    return d


# ------------------------------------------------------------------
# Lukisan wajah
# ------------------------------------------------------------------
W, H = int((U1 - U0) * S), int((V1 - V0) * S)
rng = np.random.default_rng(5)
px_x = U0 + (np.arange(W) + .5) / S
px_y = V0 + (np.arange(H) + .5) / S
GX, GY = np.meshgrid(px_x, px_y)
kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = (176, 44, 20)


def isi(titik, warna):
    p = (np.array(titik, float) - (U0, V0)) * S
    x0, x1 = max(int(p[:, 0].min()), 0), min(int(p[:, 0].max()) + 2, W)
    y0, y1 = max(int(p[:, 1].min()), 0), min(int(p[:, 1].max()) + 2, H)
    if x1 <= x0 or y1 <= y0:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
    dalam = np.zeros(gx.shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
        if ay != by:
            dalam ^= ((ay > gy) != (by > gy)) & (gx < (bx - ax) * (gy - ay) / (by - ay) + ax)
    kanvas[y0:y1, x0:x1][dalam] = warna


def halus(titik, n=10):
    """Kurva mulus (Catmull-Rom) melewati semua titik."""
    p = np.array(titik, float)
    p = np.r_[p[:1], p, p[-1:]]
    hasil = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            hasil.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                               + (3 * b - a - 3 * c + d) * t ** 3))
    hasil.append(p[-2])
    return np.array(hasil)


def garis(titik, tebal, warna=(25, 8, 6)):
    p = halus(titik)
    for i, (a, b) in enumerate(zip(p[:-1], p[1:])):
        v = b - a
        pj = math.hypot(*v)
        if pj < 1e-6:
            continue
        t = tebal / 2 * (.35 + .65 * math.sin(math.pi * (i + .5) / len(p)))
        n = np.array((-v[1], v[0])) / pj * t
        e = v / pj * .8
        isi([a - e + n, b + e + n, b + e - n, a - e - n], warna)


def cermin(titik):
    return [(2 * CX - x, y) for x, y in titik]


def elips(x, y, rx, ry, warna):
    t = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    isi(np.c_[x + rx * np.cos(t), y + ry * np.sin(t)], warna)


# kilau dan bayangan pada cat
for cx, cy, r, k in ((300, 300, 50, 30), (450, 300, 50, 30), (375, 260, 18, 45),
                     (375, 190, 80, 22)):
    kanvas += (k * np.exp(-((GX - cx) ** 2 + (GY - cy) ** 2) / r ** 2))[..., None] * (1, .5, .25)

# rambut dan jenggot (latar gelap)
atas = [(190, 25), (560, 25), (560, 345), (522, 335), (516, 260), (500, 205), (462, 172),
        (420, 160), (375, 172), (330, 160), (288, 172), (250, 205), (234, 260),
        (228, 335), (190, 345)]
isi(atas, (30, 17, 12))
isi([(190, 330), (232, 345), (262, 405), (300, 425), (375, 432), (450, 425), (488, 405),
     (518, 345), (560, 330), (560, 485), (190, 485)], (34, 22, 18))

# mahkota
mahkota = [(222, 135), (232, 92), (262, 66), (375, 56), (488, 66), (518, 92), (530, 135),
           (470, 125), (375, 120), (280, 125)]
isi(mahkota, (128, 86, 30))
for y0, warna in ((66, (205, 190, 160)), (73, (160, 36, 24)), (115, (205, 190, 160)),
                  (121, (160, 36, 24))):
    garis([(228, y0 + 24), (280, y0 + 3), (375, y0 - 3), (470, y0 + 3), (522, y0 + 24)], 8, warna)
for x in np.arange(252, 500, 40):
    isi([(x, 92), (x + 20, 76), (x + 40, 92), (x + 20, 108)], (150, 108, 42))
    garis([(x, 92), (x + 20, 76), (x + 40, 92), (x + 20, 108), (x, 92)], 3, (60, 36, 14))
for _ in range(900):
    x, y = rng.uniform(232, 518), rng.uniform(72, 115)
    elips(x, y, 1.6, 1.6, (196, 156, 72) if rng.random() < .6 else (74, 46, 18))

# alis, kerutan dahi, garis mata (kiri lalu dicerminkan)
for f in (lambda p: p, cermin):
    garis(f([(366, 228), (345, 198), (305, 188), (268, 205), (250, 240)]), 11)
    garis(f([(368, 214), (350, 190), (312, 176), (275, 186), (252, 212)]), 6)
    garis(f([(370, 198), (355, 180), (325, 170), (296, 172)]), 3.5)
    garis(f([(357, 238), (335, 212), (300, 206), (272, 222), (260, 250)]), 4)
    elips(*f([(292, 249)])[0], 31, 28, (20, 8, 6))
    garis(f([(258, 250), (275, 278), (310, 281), (335, 265)]), 3.5)
    garis(f([(345, 262), (335, 290), (320, 308), (300, 312)]), 3)
    garis(f([(350, 296), (322, 330), (290, 348), (262, 382)]), 4)
    garis(f([(262, 392), (292, 418), (335, 420)]), 3.5)
# tato kecil di pipi
for f in (lambda p: p, cermin):
    garis(f([(262, 288), (270, 300), (262, 308)]), 2.5)
    garis(f([(256, 298), (280, 294)]), 2)
    garis(f([(278, 282), (284, 289)]), 2.5)
# hidung: batang terang dan sisi gelap agar menonjol
isi(halus([(366, 222), (384, 222), (394, 262), (408, 290), (375, 300), (342, 290),
           (356, 262), (366, 222)]), (214, 76, 30))
for f in (lambda p: p, cermin):
    elips(*f([(346, 290)])[0], 15, 12, (206, 66, 26))
garis([(375, 232), (374, 260), (375, 282)], 7, (238, 118, 58))
# garis hidung
for f in (lambda p: p, cermin):
    garis(f([(364, 225), (355, 265), (335, 285), (342, 303), (362, 298)]), 3.5)
    elips(*f([(355, 298)])[0], 8, 4, (40, 8, 5))

# mulut
bibir = halus([(286, 376), (312, 352), (345, 340), (375, 345), (405, 340), (440, 352),
               (466, 376), (435, 398), (375, 408), (316, 398), (286, 376)])
isi(bibir, (184, 30, 22))
isi(halus([(296, 374), (330, 362), (375, 360), (420, 362), (455, 374), (425, 388),
           (375, 392), (325, 388), (296, 374)]), (38, 8, 6))
garis(bibir, 3)

# kumis (dasar)
for f in (lambda p: p, cermin):
    isi(halus(f([(375, 308), (335, 305), (290, 316), (255, 345), (245, 378), (272, 368),
                 (300, 348), (338, 336), (375, 338)])), (20, 11, 8))
kanvas += (rng.random((H, W))[..., None] - .5) * 12
kanvas = np.clip(kanvas, 0, 255) / 255.0

# ------------------------------------------------------------------
# Geometri
# ------------------------------------------------------------------
MAT = {"wajah": None, "hitam": (22, 14, 11), "rambut": (48, 32, 24), "putih": (226, 214, 184),
       "merah": (178, 26, 20), "emas": (158, 112, 40), "kayu": (58, 30, 18)}
NAMA_MAT = list(MAT)
verts, faces, uvs, idx = [], [], [], []


def muka(f, mat, uv=None):
    faces.append(tuple(f))
    idx.append(NAMA_MAT.index(mat))
    uvs.append(uv or [(0, 0)] * len(f))


def dunia(x, y, d):
    return ((x - CX) * SK, -d * SK, (Y_BAWAH - y) * SK)


def cangkang(NY=130, NX=110):
    """Permukaan depan dan belakang topeng, disatukan di tepi."""
    ys = 256 - 216 * np.cos(np.linspace(0, math.pi, NY))
    nomor, uv = {}, {}
    for lapis in (0, 1):
        for j, y in enumerate(ys):
            w = np.interp(y, LY, LW)
            for i in range(NX + 1):
                t = -math.cos(math.pi * i / NX)
                x = CX + t * w
                tepi = i in (0, NX) or j in (0, NY - 1)
                if lapis == 1 and tepi:
                    nomor[1, j, i] = nomor[0, j, i]
                    continue
                d = float(kedalaman(x, y))
                if lapis == 1:
                    d = max(d - 16, 0)
                nomor[lapis, j, i] = len(verts)
                uv[len(verts)] = ((x - U0) / (U1 - U0), 1 - (y - V0) / (V1 - V0))
                verts.append(dunia(x, y, d))
    for lapis in (0, 1):
        for j in range(NY - 1):
            for i in range(NX):
                f = [nomor[lapis, j, i], nomor[lapis, j + 1, i],
                     nomor[lapis, j + 1, i + 1], nomor[lapis, j, i + 1]]
                if lapis:
                    f = f[::-1]
                muka(f, "wajah" if lapis == 0 else "kayu", [uv.get(v, (0, 0)) for v in f])


def tabung(titik, angkat, tebal, mat, ujung=.25, n=6, M=7):
    """Pipa timbul yang mengikuti permukaan wajah. titik = [(x, y), ...]."""
    p = halus(titik, n)
    lift = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(np.atleast_1d(angkat))),
                     np.atleast_1d(angkat))
    q = np.array([dunia(x, y, float(kedalaman(x, y)) + h) for (x, y), h in zip(p, lift)])
    awal = len(verts)
    for i in range(len(q)):
        arah = q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]
        arah /= np.linalg.norm(arah) + 1e-9
        a = np.cross(arah, (0, 1, 0))
        a /= np.linalg.norm(a) + 1e-9
        b = np.cross(arah, a)
        t = i / (len(q) - 1)
        r = tebal * SK * (1 - (1 - ujung) * abs(2 * t - 1) ** 2)
        for j in range(M):
            s = 2 * math.pi * j / M
            verts.append(tuple(q[i] + (a * math.cos(s) + b * math.sin(s)) * r))
    for i in range(len(q) - 1):
        for j in range(M):
            a0, a1 = awal + i * M, awal + (i + 1) * M
            muka((a0 + j, a0 + (j + 1) % M, a1 + (j + 1) % M, a1 + j), mat)
    muka([awal + j for j in range(M)][::-1], mat)
    muka([awal + (len(q) - 1) * M + j for j in range(M)], mat)


def bulat(x, y, d, rx, ry, rd, mat, N=28, M=14):
    awal = len(verts)
    for k in range(M + 1):
        f = -math.pi / 2 + math.pi * k / M
        for i in range(N):
            a = 2 * math.pi * i / N
            verts.append(dunia(x + rx * math.cos(f) * math.cos(a),
                               y - ry * math.sin(f),
                               d + rd * math.cos(f) * math.sin(a)))
    for k in range(M):
        for i in range(N):
            a, b = awal + k * N, awal + (k + 1) * N
            muka((a + i, b + i, b + (i + 1) % N, a + (i + 1) % N), mat)


def ikal(x, y, r, arah, tebal, mat, angkat):
    t = np.linspace(0, 1, 9)
    a = arah * t * 2 * math.pi * 1.25 + rng.uniform(0, 6.28)
    k = r * (1 - .7 * t)
    tabung(np.c_[x + k * np.cos(a), y + k * np.sin(a)], (angkat, angkat + 6), tebal, mat,
           .45, n=3, M=6)


def rakit():
    cangkang()

    # mata melotot
    for sisi in (-1, 1):
        x, y = CX + sisi * 79, 249
        d = float(kedalaman(x, y))
        bulat(x, y, d, 25, 23, 17, "putih")
        bulat(x - sisi * 2, y, d + 15, 14, 14, 5, "merah")
        bulat(x - sisi * 2, y, d + 20, 5.5, 5.5, 3, "hitam")
        bulat(x - sisi * 2 - 4, y - 4, d + 23, 2, 2, 1.5, "putih")
        lingkar = [(x + 27 * math.cos(a), y + 25 * math.sin(a))
                   for a in np.linspace(0, 2 * math.pi, 14)]
        tabung(lingkar, 5, 3.5, "hitam", 1)

    # gigi atas
    for x, lebar in ((310, 8), (327, 10), (355, 15), (385, 15), (413, 10), (431, 8)):
        y = 374 + ((x - CX) / 75) ** 2 * -3
        bulat(x, y, float(kedalaman(x, y)) + 1, lebar * .95, 10, 7, "putih", 16, 8)

    # bibir timbul
    tabung([(292, 373), (318, 355), (347, 347), (375, 354), (403, 347), (432, 355), (458, 373)],
           (3, 8, 8, 8, 3), 6.5, "merah")
    tabung([(296, 379), (325, 394), (375, 401), (425, 394), (454, 379)], (3, 7, 3), 7, "merah")

    # kumis: helai demi helai
    for sisi in (-1, 1):
        for i in range(46):
            j = rng.uniform(-1, 1)
            akar = (CX + sisi * rng.uniform(0, 48), 314 + j * 9 + rng.uniform(0, 8))
            tengah = (CX + sisi * rng.uniform(65, 100), 326 + j * 14)
            akhir = (CX + sisi * rng.uniform(102, 134), 355 + j * 18 + rng.uniform(0, 14))
            tabung([akar, tengah, akhir], (9, 14, 4), rng.uniform(2.2, 3.6),
                   "hitam" if i % 4 else "rambut", .1, n=5, M=5)

    # alis timbul
    for sisi in (-1, 1):
        tabung([(CX + sisi * a, b) for a, b in
                ((9, 228), (30, 198), (70, 188), (107, 205), (125, 238))], 2, 4.5, "hitam")

    # rambut ikal di dahi dan sisi
    for x, y in zip(np.linspace(242, 508, 13), (188, 170, 156, 146, 143, 146, 154,
                                                146, 143, 146, 156, 170, 188)):
        ikal(x, y, 16, 1 if x < CX else -1, 5, "rambut", 4)
    for x in np.linspace(262, 488, 9):
        ikal(x, 140 - 8 * (1 - ((x - CX) / 130) ** 2), 14, 1 if x < CX else -1, 4.5, "hitam", 3)
    for sisi in (-1, 1):
        for y in np.arange(185, 340, 22):
            w = np.interp(y, LY, LW)
            ikal(CX + sisi * (w - 22), y, 14, sisi, 4.5, "rambut", 4)

    # jenggot ikal
    for x, y in ((228, 352), (240, 378), (256, 402), (278, 422), (303, 436), (330, 444),
                 (358, 448), (392, 448), (420, 444), (447, 436), (472, 422), (494, 402),
                 (510, 378), (522, 352), (318, 456), (350, 460), (400, 460), (432, 456)):
        ikal(x, y, 13, 1 if x < CX else -1, 4, "rambut" if y % 4 else "hitam", 3)
    for i in range(24):
        x = rng.uniform(345, 405)
        tabung([(x, 410), ((x - CX) * 1.3 + CX, 432), ((x - CX) * 1.6 + CX, 455)],
               (3, 8, 3), 2.5, "hitam", .1, n=4, M=5)

    # mahkota: bingkai emas, ukiran, dan manik
    for y0, t in ((59, 6), (84, 3), (130, 7)):
        tabung([(226, y0 + 22), (280, y0 + 3), (375, y0 - 3), (470, y0 + 3), (524, y0 + 22)],
               6, t, "emas", 1, n=10)
    for x in np.arange(258, 500, 26):
        y = 97 + ((x - CX) / 130) ** 2 * 12
        ikal(x, y, 9, 1 if x < CX else -1, 2.8, "emas", 2)
        bulat(x + 13, y + 10, float(kedalaman(x + 13, y + 10)) + 4, 4, 4, 4, "emas", 10, 6)


def buat_model():
    # kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
    for lama in list(bpy.context.scene.objects):
        if lama.type == 'MESH':
            bpy.data.objects.remove(lama, do_unlink=True)

    img = bpy.data.images.new(NAMA_FILE + "_tekstur", W, H, alpha=True)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = kanvas[::-1]
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    rakit()
    mesh = bpy.data.meshes.new(NAMA_FILE)
    mesh.from_pydata(verts, [], faces)
    for nama, warna in MAT.items():
        m = bpy.data.materials.new(nama)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.3
        if warna is None:
            tex = m.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = img
            m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in warna], 1)
        mesh.materials.append(m)
    lapisan = mesh.uv_layers.new(name="UVMap")
    for poli, uv, mi in zip(mesh.polygons, uvs, idx):
        poli.material_index = mi
        poli.use_smooth = True
        for loop, koordinat in zip(poli.loop_indices, uv):
            lapisan.data[loop].uv = koordinat
    mesh.update()
    obj = bpy.data.objects.new(NAMA_FILE, mesh)
    bpy.context.collection.objects.link(obj)


buat_model()

# ------------------------------------------------------------------
# Ekspor GLB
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
