"""
Topeng Sidakarya dengan tiang dan alas kayu.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Wajah dilukis oleh kode; taring, gigi, rambut, hiasan, dan alas dibuat 3D.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "topeng_sidakarya"
TINGGI = 0.5           # tinggi total termasuk alas (meter)

# Ukuran memakai piksel foto: x ke kanan, y ke bawah, d maju ke penonton
CX, Y_BAWAH, Y_ATAS = 955.0, 1855.0, 80.0
SK = TINGGI / (Y_BAWAH - Y_ATAS)
U0, U1, V0, V1 = 490.0, 1420.0, 70.0, 1230.0
S = 1.6

LY = [80, 90, 120, 160, 220, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1160, 1200, 1220]
LW = [10, 95, 190, 270, 335, 380, 402, 425, 438, 440, 432, 410, 365, 285, 210, 130, 20]


def cermin(titik):
    """Cerminkan titik terhadap garis tengah topeng."""
    return [(2 * CX - x, y) for x, y in titik]


def kiri(pasangan):
    """(jarak dari tengah, y) -> titik di sisi kiri."""
    return [(CX - a, y) for a, y in pasangan]


def penuh(pasangan):
    """Bentuk tertutup simetris dari separuh garis tepi (atas-tengah ke bawah-tengah)."""
    separuh = kiri(pasangan)
    return separuh + cermin(separuh[1:-1])[::-1]


def kedalaman(x, y):
    w = np.interp(y, LY, LW)
    t = np.clip((x - CX) / w, -1, 1)
    v = (y - 620) / 640
    d = 270 * np.clip(1 - t * t, 0, 1) ** .5 * np.clip(1 - .55 * v * v, .2, 1)

    def benjol(cx, cy, rx, ry, h):
        return h * np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))

    for sisi in (-1, 1):
        d = d + benjol(CX + sisi * 200, 385, 130, 45, 30)    # alis
        d = d - benjol(CX + sisi * 205, 480, 100, 45, 20)    # rongga mata
        d = d + benjol(CX + sisi * 220, 615, 110, 80, 34)    # pipi
        d = d + benjol(CX + sisi * 75, 605, 45, 36, 36)      # cuping hidung
    d = d + benjol(CX, 580, 55, 90, 75)                      # hidung
    d = d + benjol(CX, 850, 230, 150, 40)                    # mulut maju
    return d


# lubang tembus: mata, hidung, mulut
MATA = kiri([(315, 505), (255, 455), (175, 448), (105, 495), (180, 478), (250, 482)])
HIDUNG = [(CX - 68 + 32 * math.cos(a), 622 + 24 * math.sin(a))
          for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
MULUT = penuh([(0, 835), (100, 830), (190, 805), (150, 868), (80, 898), (0, 905)])
LUBANG = [MATA, cermin(MATA), HIDUNG, cermin(HIDUNG), MULUT]

def di_dalam(x, y, poligon):
    hasil = False
    for (ax, ay), (bx, by) in zip(poligon, poligon[1:] + poligon[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hasil = not hasil
    return hasil


# ------------------------------------------------------------------
# Lukisan wajah
# ------------------------------------------------------------------
W, H = int((U1 - U0) * S), int((V1 - V0) * S)
rng = np.random.default_rng(9)
kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = (232, 228, 217)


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


def elips(x, y, rx, ry, warna):
    t = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    isi(np.c_[x + rx * np.cos(t), y + ry * np.sin(t)], warna)


HITAM, ABU = (25, 18, 16), (105, 100, 96)
MERAH, EMAS = (196, 34, 34), (214, 156, 52)


HITAM, ABU = (25, 18, 16), (105, 100, 96)
MERAH, EMAS = (196, 34, 34), (214, 156, 52)


def dua(titik):
    return (titik, cermin(titik))


# kerutan dahi
for a, y in ((270, 130), (330, 180), (370, 232)):
    pts = kiri([(a, y + 55), (a * .6, y), (a * .3, y + 18), (0, y)])
    for p in dua(pts):
        garis(p, 9, ABU)

for p in ([(30, 455), (55, 420), (40, 365)], [(62, 470), (90, 440), (75, 395)]):
    for q in dua(kiri(p)):
        garis(q, 9, ABU)

# alis (dasar)
for q in dua(kiri([(70, 385), (130, 300), (240, 275), (340, 330), (385, 450),
                   (320, 385), (230, 355), (140, 375), (70, 385)])):
    isi(halus(q), (30, 20, 16))

# mata
for q in dua(MATA + MATA[:1]):
    isi(halus(q), MERAH)
for pts, tebal, warna in (
        ([(335, 500), (260, 432), (170, 425), (85, 500)], 11, HITAM),
        ([(340, 525), (250, 505), (170, 500), (95, 515)], 8, ABU),
        # garis pipi
        ([(360, 530), (270, 540), (170, 560), (125, 620), (150, 690)], 9, ABU),
        # garis rahang
        ([(350, 640), (375, 760), (330, 880), (285, 925)], 22, HITAM),
        ([(330, 690), (345, 800), (305, 880)], 9, ABU),
        ([(260, 960), (200, 1050), (110, 1085)], 9, ABU)):
    for q in dua(kiri(pts)):
        garis(q, tebal, warna)

# bibir
luar = halus(penuh([(0, 735), (130, 730), (285, 722), (265, 850), (180, 960), (0, 1005)])
             + [(CX, 735)])
isi(luar, MERAH)
garis(luar, 11, HITAM)
dalam = halus(penuh([(0, 772), (130, 775), (232, 772), (210, 862), (130, 938), (0, 962)])
              + [(CX, 772)])
isi(dalam, (232, 176, 170))
garis(dalam, 8, HITAM)
isi(halus(MULUT + MULUT[:1]), (80, 20, 16))

# rongga hidung
for q in dua(HIDUNG):
    garis(q + q[:1], 14, HITAM)

# dasar kumis
for q in dua(kiri([(0, 672), (90, 650), (220, 690), (330, 770), (390, 850), (270, 790),
                   (150, 730), (0, 710), (0, 672)])):
    isi(halus(q), (32, 20, 16))

kanvas += (rng.random((H, W))[..., None] - .5) * 7
kanvas = np.clip(kanvas, 0, 255) / 255.0

# ------------------------------------------------------------------
# Geometri
# ------------------------------------------------------------------
MAT = {"wajah": None, "hitam": (24, 16, 14), "rambut": (46, 30, 24), "putih": (232, 226, 210),
       "merah": (196, 34, 34), "emas": (214, 156, 52), "kayu": (112, 34, 28),
       "biru": (20, 60, 150), "alas": (34, 20, 18)}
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


def balok(x0, x1, y0, y1, d0, d1):
    awal = len(verts)
    for y in (y1, y0):
        for x, d in ((x0, d1), (x1, d1), (x1, d0), (x0, d0)):
            verts.append(dunia(x, y, d))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        muka([awal + i for i in f], "alas")


def helai(jumlah, akar, tengah, ujung, sebar, angkat, tebal=4.5):
    """Berkas rambut di sisi kiri, tiap helai langsung dicerminkan ke kanan."""
    for i in range(jumlah):
        t = rng.random()
        titik = []
        for jalur, s in zip((akar, tengah, ujung), sebar):
            p = halus(kiri(jalur), 8)
            x, y = p[int(t * (len(p) - 1))]
            x, y = x + rng.uniform(-s, s), y + rng.uniform(-s, s)
            w = np.interp(y, LY, LW) - 8      # tetap di dalam tepi topeng
            titik.append((float(np.clip(x, CX - w, CX + w)), y))
        besar = rng.uniform(.6, 1.3) * tebal
        warna = "hitam" if i % 5 else "rambut"
        for q in (titik, cermin(titik)):
            tabung(q, angkat, besar, warna, .08, n=4, M=4)


def rakit():
    cangkang()

    # tepi lubang mata dan hidung
    for lubang in LUBANG[:4]:
        tabung(lubang + lubang[:1], 2, 7, "merah", 1)
    tabung(MULUT + MULUT[:1], 2, 8, "merah", 1)

    # bibir timbul
    for q in dua(kiri([(0, 752), (130, 752), (255, 745)])):
        tabung(q, (10, 22, 14), 19, "merah")
    for q in dua(kiri([(250, 760), (235, 855), (155, 950), (0, 985)])):
        tabung(q, (10, 22, 22), 22, "merah", .6)

    # gigi atas, taring, dan gigi bawah
    for a, y, rx, ry in ((32, 805, 30, 36), (95, 802, 30, 35), (155, 795, 27, 32),
                         (28, 925, 25, 27), (80, 915, 25, 26), (128, 895, 23, 24)):
        for x in (CX - a, CX + a):
            bulat(x, y, float(kedalaman(x, y)) + 10, rx, ry, 20, "putih", 20, 10)
    for q in dua(kiri([(198, 770), (208, 815), (200, 860)])):
        tabung(q, (28, 36, 34), 22, "putih", .08, 8, 12, True)

    # alis lebat
    helai(220, [(75, 385), (150, 325), (260, 310), (350, 380)],
          [(95, 350), (190, 295), (300, 305), (375, 420)],
          [(130, 310), (250, 275), (350, 340), (395, 470)],
          (12, 14, 18), (12, 32, 14))

    # kumis
    helai(300, [(5, 690), (90, 680), (200, 710), (290, 760)],
          [(70, 665), (180, 690), (290, 750), (355, 840)],
          [(120, 660), (260, 730), (370, 830), (400, 940)],
          (10, 18, 28), (38, 55, 24))

    # hiasan emas di sisi topeng
    for q in dua(kiri([(390, 470), (412, 580), (385, 720)])):
        tabung(q, (8, 14, 8), 24, "emas", .5)

    # mahkota emas di dahi dengan batu biru
    mahkota = penuh([(0, 270), (45, 278), (100, 305), (105, 345), (70, 390), (45, 440),
                     (0, 465)])
    mahkota += mahkota[:1]
    for skala, tebal in ((1, 12), (.68, 8), (.36, 14)):
        tabung([(CX + (x - CX) * skala, 355 + (y - 355) * skala) for x, y in mahkota],
               34, tebal, "emas", 1)
    bulat(CX, 355, float(kedalaman(CX, 355)) + 22, 72, 72, 22, "emas")
    for x, y in mahkota[:-1]:
        bulat(x, y, float(kedalaman(x, y)) + 34, 13, 13, 12, "emas", 10, 6)
    bulat(CX, 355, float(kedalaman(CX, 355)) + 48, 22, 24, 16, "biru")

    # tiang dan alas dua tingkat
    pipa([(CX, y, 60) for y in np.linspace(1620, 800, 12)], 17, "hitam", 1, 16)
    balok(CX - 372, CX + 372, 1610, 1768, -90, 210)
    balok(CX - 440, CX + 440, 1768, 1855, -130, 250)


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
        poli.use_smooth = NAMA_MAT[mi] != "alas"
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
