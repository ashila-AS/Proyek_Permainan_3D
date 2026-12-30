"""
Topeng berwajah putih dengan mahkota warna-warni.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Wajah dilukis oleh kode; hidung, bibir, rambut, dan ukiran mahkota dibuat timbul.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "topeng"
TINGGI = 0.35          # meter

# Ukuran memakai piksel foto (diperbesar 4x): x ke kanan, y ke bawah, d maju
CX, Y_BAWAH, Y_ATAS = 460.0, 1220.0, 35.0
FC = 455.0
SK = TINGGI / (Y_BAWAH - Y_ATAS)
U0, U1, V0, V1 = 80.0, 850.0, 25.0, 1230.0
S = 1.6

LY = [35, 60, 100, 150, 200, 260, 350, 450, 500, 600, 700, 800, 870, 950, 1050, 1130, 1180, 1210, 1220]
LW = [30, 100, 220, 292, 328, 352, 372, 374, 368, 355, 350, 340, 315, 275, 215, 150, 90, 40, 12]


def kedalaman(x, y):
    w = np.interp(y, LY, LW)
    t = np.clip((x - CX) / w, -1, 1)
    v = (y - 600) / 640
    d = 250 * np.clip(1 - t * t, 0, 1) ** .5 * np.clip(1 - .55 * v * v, .2, 1)

    def benjol(cx, cy, rx, ry, h):
        return h * np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))

    for sisi in (-1, 1):
        d = d + benjol(FC + sisi * 180, 500, 110, 36, 26)    # alis
        d = d - benjol(FC + sisi * 188, 600, 90, 45, 22)     # rongga mata
        d = d + benjol(FC + sisi * 180, 740, 90, 80, 22)     # pipi
        d = d + benjol(FC + sisi * 75, 780, 40, 30, 36)      # cuping hidung
    k = np.clip((y - 540) / 240, 0, 1)                       # batang hidung mancung
    d = d + np.where((y > 520) & (y < 835),
                     120 * k * np.exp(-((x - FC) / (30 + 35 * k)) ** 2)
                     * np.clip((835 - y) / 40, 0, 1), 0)
    d = d + benjol(FC, 975, 170, 75, 34)                     # mulut
    return d


def mata(sisi):
    """Lubang mata setengah bulan."""
    return [(FC + sisi * a, b) for a, b in
            ((252, 624), (228, 588), (192, 573), (155, 586), (128, 622), (190, 616))]


LUBANG = [mata(-1), mata(1)]


def di_dalam(x, y, poligon):
    hasil = False
    for (ax, ay), (bx, by) in zip(poligon, poligon[1:] + poligon[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hasil = not hasil
    return hasil


W, H = int((U1 - U0) * S), int((V1 - V0) * S)
rng = np.random.default_rng(4)
kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = (228, 227, 222)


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


HITAM = (24, 18, 18)
MERAH, EMAS, BIRU = (208, 24, 48), (208, 168, 66), (38, 132, 184)
MUDA, HIJAU, PINK = (150, 208, 224), (58, 140, 66), (200, 44, 104)
KUNING = (232, 206, 40)


def c(titik):
    return [(2 * FC - x, y) for x, y in titik]


def lonjong(cx, cy, rx, ry):
    return [(cx + rx * math.cos(a), cy + ry * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]


# rambut hitam di dahi dan sisi wajah
isi([(100, 300), (150, 280), (280, 245), (460, 235), (640, 250), (780, 300), (835, 380),
     (850, 700), (780, 870), (770, 640), (760, 520), (790, 440), (700, 385), (560, 355),
     (460, 345), (360, 355), (240, 385), (140, 440), (158, 520), (148, 700), (162, 860),
     (115, 700), (95, 450)], HITAM)
# mahkota
isi([(95, 420), (100, 260), (170, 140), (290, 80), (420, 62), (465, 35), (510, 62),
     (650, 90), (760, 160), (840, 270), (845, 420), (800, 440), (760, 360), (640, 300),
     (460, 280), (290, 295), (180, 345), (140, 440)], PINK)
for x in np.arange(120, 830, 36):
    garis([(x, 250 - 150 * (1 - ((x - 465) / 390) ** 2)), (x + 8, 320)], 7, (130, 20, 70))
isi(halus([(165, 330), (190, 210), (300, 130), (465, 105), (630, 135), (740, 215),
           (790, 335), (640, 270), (465, 248), (300, 265), (165, 330)]), BIRU)
for _ in range(260):
    x, y = rng.uniform(175, 775), rng.uniform(130, 300)
    if y > 110 + 190 * ((x - 465) / 330) ** 2:
        isi(lonjong(x, y, rng.uniform(5, 13), rng.uniform(5, 11)),
            (KUNING, HIJAU, KUNING, MERAH, MUDA)[int(rng.integers(5))])
for f in (lambda p: p, lambda p: [(930 - x, y) for x, y in p]):
    garis(f([(195, 285), (260, 225), (330, 190), (385, 205), (370, 245), (340, 228)]), 17, MUDA)
    garis(f([(230, 300), (300, 250), (380, 250), (410, 205), (380, 160), (330, 160)]), 13, BIRU)
    garis(f([(230, 300), (300, 250), (380, 250), (410, 205), (380, 160), (330, 160)]), 5, (228, 236, 236))
    isi(lonjong(*f([(290, 270)])[0], 36, 20), MERAH)
    isi(halus(f([(105, 330), (150, 270), (190, 330), (165, 410), (120, 430), (105, 330)])), EMAS)
    isi(halus(f([(112, 420), (150, 400), (150, 520), (125, 600), (108, 500), (112, 420)])), MERAH)
    garis(f([(130, 410), (118, 500), (128, 590)]), 14, BIRU)
# pita biru dahi
for tebal, warna, geser in ((36, BIRU, 0), (8, MUDA, -12), (7, EMAS, 16)):
    garis([(x, y + geser) for x, y in
           ((135, 372), (220, 312), (330, 272), (465, 260), (600, 275), (720, 318), (805, 385))],
          tebal, warna)
# hiasan tengah
isi([(405, 190), (420, 120), (465, 105), (512, 122), (525, 190)], EMAS)
isi(halus([(432, 100), (440, 50), (465, 35), (492, 52), (500, 100), (466, 90), (432, 100)]), HIJAU)
isi(lonjong(466, 68, 20, 18), KUNING)
for rx, ry, warna in ((76, 72, MERAH), (58, 54, PINK), (40, 40, EMAS)):
    isi(lonjong(462, 245, rx, ry), warna)
isi([(388, 288), (535, 288), (525, 355), (462, 372), (400, 355)], EMAS)
isi([(408, 292), (515, 292), (462, 342)], MERAH)

# tepi wajah, alis, mata
for f in (lambda p: p, c):
    garis(f([(145, 500), (215, 468), (285, 458), (350, 482), (408, 528)]), 17, HITAM)
    garis(f([(170, 515), (260, 484), (330, 492), (398, 532)]), 6, HITAM)
    garis(f([(150, 590), (200, 555), (260, 532), (320, 560), (385, 632)]), 8, HITAM)
    garis(f([(148, 585), (195, 625), (285, 630), (378, 636)]), 12, HITAM)
    garis(f([(195, 612), (225, 575), (265, 566), (305, 582), (330, 618)]), 8, HITAM)
    garis(f([(165, 615), (250, 655), (340, 648)]), 4, HITAM)
    # kumis lukis berkelok
    garis(f([(228, 905), (232, 868), (258, 860), (290, 882), (320, 872), (348, 888),
             (385, 872), (414, 858)]), 13, HITAM)
    garis(f([(228, 900), (245, 960), (285, 1020), (330, 1095), (362, 1160)]), 6, HITAM)
    garis(f([(218, 880), (222, 940), (255, 995)]), 4, HITAM)
    # garis hidung
    garis(f([(335, 722), (350, 750), (348, 800)]), 6, HITAM)
# bawah hidung dan lubang hidung
isi([(300, 802), (452, 790), (600, 808), (530, 838), (452, 850), (360, 832)], (188, 150, 134))

# bibir dan gigi emas
bibir = halus([(272, 942), (330, 925), (400, 932), (452, 944), (505, 930), (575, 938),
               (628, 946), (578, 1000), (520, 1028), (445, 1034), (370, 1022), (315, 992),
               (272, 942)])
isi(bibir, MERAH)
garis(bibir, 7, HITAM)
isi(halus([(305, 952), (380, 965), (455, 970), (540, 960), (600, 950), (545, 990),
           (455, 1000), (370, 990), (305, 952)]), (70, 14, 18))
# janggut lukis
for i in range(15):
    x = 385 + i * 9.5
    garis([(x, 1045 + rng.uniform(-5, 8)), (x + 22 + (455 - x) * .2, 1095),
           (445 + (x - 445) * .25 + rng.uniform(-5, 14), 1185 - abs(x - 450) * .8)], 6, HITAM)
garis([(462, 1160), (485, 1135), (515, 1137)], 9, HITAM)
kanvas += (rng.random((H, W))[..., None] - .5) * 8
kanvas = np.clip(kanvas, 0, 255) / 255.0

# ------------------------------------------------------------------
# Geometri
# ------------------------------------------------------------------
MAT = {"wajah": None, "hitam": HITAM, "putih": (228, 227, 222), "merah": MERAH,
       "emas": EMAS, "kayu": (150, 108, 70), "biru": BIRU, "muda": MUDA,
       "hijau": HIJAU, "pink": PINK, "kuning": KUNING}
NAMA_MAT = list(MAT)
verts, faces, uvs, idx = [], [], [], []


def muka(f, mat, uv=None):
    faces.append(tuple(f))
    idx.append(NAMA_MAT.index(mat))
    uvs.append(uv or [(0, 0)] * len(f))


def dunia(x, y, d):
    return ((x - CX) * SK, -d * SK, (Y_BAWAH - y) * SK)


def cangkang(NY=190, NX=170):
    """Permukaan depan dan belakang topeng, disatukan di tepi."""
    ys = 650 - 570 * np.cos(np.linspace(0, math.pi, NY))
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
                tx = sum(verts[v][0] for v in f) / 4 / SK + CX
                ty = Y_BAWAH - sum(verts[v][2] for v in f) / 4 / SK
                if any(di_dalam(tx, ty, lb) for lb in LUBANG):
                    continue
                muka(f, "wajah" if lapis == 0 else "kayu", [uv.get(v, (0, 0)) for v in f])


def pipa(q, tebal, mat, ujung=.25, M=7, runcing=False):
    """Pipa mengikuti titik 3D (x, y, d). runcing: mengecil ke ujung akhir."""
    q = np.array([dunia(*p) for p in q])
    awal = len(verts)
    for i in range(len(q)):
        arah = q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]
        arah /= np.linalg.norm(arah) + 1e-9
        a = np.cross(arah, (0, 1, 0))
        a /= np.linalg.norm(a) + 1e-9
        b = np.cross(arah, a)
        t = i / (len(q) - 1)
        k = 1 - (1 - ujung) * (t if runcing else abs(2 * t - 1) ** 2)
        for j in range(M):
            s = 2 * math.pi * j / M
            verts.append(tuple(q[i] + (a * math.cos(s) + b * math.sin(s)) * tebal * SK * k))
    for i in range(len(q) - 1):
        for j in range(M):
            a0, a1 = awal + i * M, awal + (i + 1) * M
            muka((a0 + j, a0 + (j + 1) % M, a1 + (j + 1) % M, a1 + j), mat)
    muka([awal + j for j in range(M)][::-1], mat)
    muka([awal + (len(q) - 1) * M + j for j in range(M)], mat)


def tabung(titik, angkat, tebal, mat, ujung=.25, n=6, M=7, runcing=False):
    """Pipa yang menempel di permukaan wajah."""
    p = halus(titik, n)
    angkat = np.atleast_1d(angkat)
    lift = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(angkat)), angkat)
    pipa([(x, y, float(kedalaman(x, y)) + h) for (x, y), h in zip(p, lift)],
         tebal, mat, ujung, M, runcing)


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


def rakit():
    cangkang()

    # tepi lubang mata
    for sisi in (-1, 1):
        a = mata(sisi)
        tabung(a + a[:1], 2, 6, "hitam", 1)
        # lapisan gelap di balik lubang, seperti pada foto
        x = FC + sisi * 190
        bulat(x, 600, float(kedalaman(x, 600)) - 40, 75, 45, 6, "hitam")

    # bibir dan gigi timbul
    tabung([(278, 942), (335, 930), (400, 938), (452, 950), (505, 937), (570, 942), (622, 947)],
           (4, 16, 16, 12, 16, 16, 4), 14, "merah")
    tabung([(285, 955), (340, 1000), (400, 1018), (460, 1022), (525, 1014), (585, 988), (618, 952)],
           (4, 14, 18, 4), 16, "merah")
    for x in range(345, 575, 38):
        y = 974 - ((x - 455) / 130) ** 2 * 14
        bulat(x, y, float(kedalaman(x, y)) + 6, 19, 13, 10, "emas", 14, 8)

    # permata dahi
    bulat(455, 510, float(kedalaman(455, 510)) + 3, 26, 46, 16, "emas", 4, 6)

    # ikal rambut di dahi
    for x, y in ((180, 400), (228, 375), (280, 355), (335, 342), (380, 338),
                 (545, 338), (592, 345), (645, 357), (698, 376), (745, 405)):
        sisi = 1 if x < FC else -1
        bulat(x, y, float(kedalaman(x, y)), 34, 30, 16, "hitam", 18, 10)
        for k in (-10, 0, 10):
            tabung([(x - 26, y + k + 8), (x, y + k - 14), (x + 26, y + k + 4 * sisi)],
                   (16, 20, 16), 3, "hitam", .2, n=4, M=5)

    # pinggiran mahkota
    for geser, tebal, warna in ((0, 15, "biru"), (-20, 6, "muda"), (22, 6, "emas")):
        tabung([(x, y + geser) for x, y in
                ((135, 372), (220, 312), (330, 272), (465, 260), (600, 275), (720, 318), (805, 385))],
               12, tebal, warna, 1, n=10)
    # sulur ukiran di kiri dan kanan
    for f in (lambda p: p, lambda p: [(930 - x, y) for x, y in p]):
        tabung(f([(195, 285), (260, 225), (330, 190), (385, 205), (370, 245), (340, 228)]),
               (10, 18), 9, "muda", .35)
        tabung(f([(230, 300), (300, 250), (380, 250), (410, 205), (380, 160), (330, 160)]),
               12, 8, "biru", .35)
        tabung(f([(175, 260), (210, 195), (265, 160), (295, 180), (270, 200)]), 12, 8, "hijau", .3)
        tabung(f([(150, 215), (230, 130), (330, 88), (430, 72)]), 10, 11, "pink", .6)
        for x, y, warna in ((290, 270, "merah"), (215, 245, "kuning"), (335, 150, "kuning"),
                            (255, 210, "emas")):
            x = f([(x, y)])[0][0]
            bulat(x, y, float(kedalaman(x, y)) + 8, 22, 17, 12, warna, 14, 8)
        tabung(f([(120, 300), (150, 290), (168, 340), (145, 400)]), 14, 13, "emas", .3)

    # hiasan tengah bertingkat
    for r, warna, h in ((72, "merah", 14), (48, "pink", 22), (36, "emas", 30)):
        lengkung = [(462 - r * math.cos(a), 252 - r * math.sin(a))
                    for a in np.linspace(0, math.pi, 9)]
        tabung(lengkung, h, 11, warna, .7)
    bulat(462, 240, float(kedalaman(462, 240)) + 22, 34, 24, 18, "emas")
    bulat(466, 150, float(kedalaman(466, 150)) + 8, 42, 50, 22, "emas")
    tabung([(466, 130), (466, 80), (465, 38)], (14, 20, 18), 26, "emas", .1)
    for x, y in ((440, 85), (492, 85), (452, 58), (480, 58)):
        bulat(x, y, float(kedalaman(x, y)) + 20, 14, 18, 10, "hijau", 12, 8)
    tabung([(400, 300), (462, 358), (525, 300)], 16, 11, "emas", .6)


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
