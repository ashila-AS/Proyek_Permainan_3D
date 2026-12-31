"""
Vas porselen famille verte dengan dudukan kayu.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Semua lukisan digambar oleh kode, tanpa memuat file gambar.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "vas_porselen"
TINGGI = 0.65          # tinggi total (vas + dudukan) dalam meter
SEGMEN = 120

# ------------------------------------------------------------------
# 1. Profil, diukur dari foto: (y_piksel, radius_piksel)
# ------------------------------------------------------------------
PROFIL = [
    (1595, 214), (1570, 218), (1500, 232), (1400, 258), (1300, 284), (1200, 308),
    (1100, 325), (1000, 338), (900, 344), (800, 343), (720, 336), (670, 322),
    (640, 310), (600, 278), (570, 240), (545, 200), (520, 180), (490, 166),
    (430, 158), (300, 156), (220, 165), (180, 180), (150, 196), (125, 224),
    (112, 228),
]
DALAM = [(106, 214), (120, 200), (170, 160), (260, 138), (330, 135)]
DUDUKAN = [   # dari alas ke atas
    (1800, 262), (1775, 285), (1735, 278), (1700, 255), (1672, 278),
    (1650, 282), (1638, 262), (1622, 258), (1610, 266), (1590, 262),
    (1570, 244), (1570, 214),
]
Y_ALAS, Y_ATAS, Y_BAWAH = 1800.0, 106.0, 1595.0
R_MAKS = 344.0
SKALA = TINGGI / (Y_ALAS - Y_ATAS)
CX = 952.0

_py = np.array([p[0] for p in PROFIL], float)[::-1]
_pr = np.array([p[1] for p in PROFIL], float)[::-1]

# ------------------------------------------------------------------
# 2. Kanvas tekstur
# ------------------------------------------------------------------
LEBAR = 2 * math.pi * R_MAKS
S = 1.2
W, H = int(LEBAR * S), int((Y_BAWAH - Y_ATAS) * S)
TENGAH = LEBAR / 2

PUTIH = (224, 226, 217)
HITAM = (35, 38, 32)
MERAH = (172, 72, 42)
JINGGA = (200, 92, 42)
PEACH = (222, 150, 108)
HIJAU = (46, 98, 70)
HIJAU_MUDA = (116, 170, 128)
ZAITUN = (112, 122, 66)
KUNING = (206, 200, 96)
UNGU = (108, 110, 140)
LILA = (184, 158, 152)
ABU = (112, 104, 92)
BIRU_ABU = (136, 146, 160)
EMAS = (188, 166, 126)

rng = np.random.default_rng(3)
kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = PUTIH
MODE_FOTO = False      # True: titik digambar memakai koordinat foto


def isi(titik, warna):
    p = np.array(titik, float)
    if MODE_FOTO:
        # rapatkan sisi poligon, lalu bungkus ke permukaan vas
        q = np.roll(p, -1, axis=0)
        p = np.concatenate([a + (b - a) * np.linspace(0, 1, 6)[:-1, None]
                            for a, b in zip(p, q)])
        r = np.interp(p[:, 1], _py, _pr)
        p[:, 0] = TENGAH + np.arcsin(np.clip((p[:, 0] - CX) / r, -.98, .98)) * R_MAKS
    p[:, 0] *= S
    p[:, 1] = (p[:, 1] - Y_ATAS) * S
    x0, x1 = int(p[:, 0].min()) - 1, int(p[:, 0].max()) + 2
    y0, y1 = max(int(p[:, 1].min()) - 1, 0), min(int(p[:, 1].max()) + 2, H)
    if x1 <= x0 or y1 <= y0:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
    dalam = np.zeros(gx.shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
        if ay != by:
            dalam ^= ((ay > gy) != (by > gy)) & (gx < (bx - ax) * (gy - ay) / (by - ay) + ax)
    iy, ix = np.nonzero(dalam)
    kanvas[iy + y0, (ix + x0) % W] = warna


def elips(x, y, rx, ry, warna, putar=0.0, n=24):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = math.cos(putar), math.sin(putar)
    a, b = rx * np.cos(t), ry * np.sin(t)
    isi(np.c_[x + a * c - b * s, y + a * s + b * c], warna)


def garis(titik, tebal, warna=HITAM):
    p = np.array(titik, float)
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        pj = math.hypot(*d)
        if pj > 1e-6:
            n = np.array((-d[1], d[0])) / pj * tebal / 2
            isi([a + n, b + n, b - n, a - n], warna)


def daun(x, y, derajat, p, l, warna=HIJAU):
    a = math.radians(derajat)
    c, s = math.cos(a), math.sin(a)
    t = np.linspace(0, 1, 11)
    w = l / 2 * np.sin(math.pi * t ** .8)
    w[1::2] *= .75
    d = p * t
    atas = np.c_[x + c * d - s * w, y + s * d + c * w]
    bawah = np.c_[x + c * d + s * w, y + s * d - c * w]
    isi(np.r_[atas, bawah[::-1]], warna)
    garis([(x, y), (x + c * p * .8, y + s * p * .8)], 1.6, HITAM)


def krisan(x, y, r, warna, pusat=KUNING, n=18):
    """Bunga krisan: berlapis kelopak ramping."""
    for lapis, (rr, m) in enumerate(((1.0, n), (.68, n - 4), (.4, 9))):
        for i in range(m):
            a = 2 * math.pi * (i + lapis * .5) / m
            px, py = x + math.cos(a) * rr * r * .62, y + math.sin(a) * rr * r * .62
            elips(px, py, rr * r * .42, rr * r * .15, HITAM, a, 10)
            elips(px, py, rr * r * .36, rr * r * .10, warna, a, 10)
    elips(x, y, r * .2, r * .2, pusat)


def peony(x, y, r, warna):
    """Bunga rimbun dengan kelopak bergelombang."""
    gelap = tuple(int(c * .66) for c in warna)
    pos = [(math.cos(i * 1.257) * .55, math.sin(i * 1.257) * .5) for i in range(5)]
    pos += [(math.cos(i * 1.57 + .5) * .24, math.sin(i * 1.57 + .5) * .2) for i in range(4)]
    for dx, dy in pos + [(0, 0)]:
        for k, w in ((.47, gelap), (.41, warna)):
            t = np.linspace(0, 2 * math.pi, 36, endpoint=False)
            rr = r * k * (1 + .13 * np.abs(np.sin(t * 3.5)))
            isi(np.c_[x + dx * r + rr * np.cos(t), y + dy * r + rr * np.sin(t) * .85], w)
        for j in (-1, 0, 1):
            garis([(x + dx * r, y + dy * r + r * .12),
                   (x + dx * r + j * r * .2, y + dy * r - r * .18)], 1.4, gelap)


def bintik(x, y, rx, ry, n):
    """Totol gelap halus di sekeliling rumpun."""
    for _ in range(n):
        a, k = rng.random() * 6.283, .75 + rng.random() * .35
        elips(x + math.cos(a) * rx * k, y + math.sin(a) * ry * k, 2.6, 2.6, ABU, n=8)


def pita(y0, y1, warna):
    isi([(0, y0), (LEBAR, y0), (LEBAR, y1), (0, y1)], warna)


def brokat(y0, y1):
    """Latar merah bertabur bunga kecil putih."""
    pita(y0, y1, MERAH)
    for j, y in enumerate(np.arange(y0 + 7, y1 - 4, 15)):
        for i, x in enumerate(np.arange(0, LEBAR, 17)):
            px = x + (j % 2) * 8 + rng.random() * 5
            py = y + rng.random() * 5
            a0 = rng.random() * 6.28
            for k in range(5):
                a = a0 + k * 1.2566
                elips(px + math.cos(a) * 3.6, py + math.sin(a) * 3.6, 2.6, 2.6, PUTIH, n=8)


def hias(x, y, r, jenis):
    """Bunga besar dan daun di atas latar brokat."""
    warna, pusat = [(PEACH, KUNING), (HIJAU, ABU), (ZAITUN, KUNING), (ABU, KUNING)][jenis % 4]
    for d in (10, 170):
        daun(x + (r * .9 if d == 10 else -r * .9), y, d + 15, r * .9, r * .8, HIJAU_MUDA)
    krisan(x, y, r, warna, pusat)


def panel(sudut, setengah, y0, y1, bentuk="kotak"):
    """Jendela putih berbingkai, posisi dalam derajat keliling."""
    c = TENGAH + sudut / 360 * LEBAR
    a = setengah / 360 * LEBAR
    ym, b = (y0 + y1) / 2, (y1 - y0) / 2
    for kecil, warna in ((0, HITAM), (7, PUTIH)):
        aa, bb = a - kecil, b - kecil
        if bentuk == "kotak":
            isi([(c - aa, ym - bb), (c + aa, ym - bb), (c + aa, ym + bb), (c - aa, ym + bb)], warna)
        else:
            t = np.linspace(0, 2 * math.pi, 80, endpoint=False)
            k = 1 + .09 * np.abs(np.sin(t * 3))
            isi(np.c_[c + aa * k * np.cos(t) * .92, ym + bb * k * np.sin(t) * .92], warna)
    return c


def burung(x, y, s, arah=1, punggung=HIJAU):
    """arah=1 kepala di kiri, -1 kepala di kanan."""
    def t(dx, dy):
        return (x + arah * dx * s, y + dy * s)
    isi([t(20, -8), t(95, 18), t(92, 32), t(25, 16)], HIJAU)
    elips(*t(2, 12), 44 * s, 15 * s, KUNING, arah * .12)
    elips(*t(6, -1), 48 * s, 17 * s, punggung, arah * .2)
    elips(*t(-38, -8), 27 * s, 18 * s, HITAM)
    elips(*t(-42, -2), 14 * s, 9 * s, PUTIH)
    elips(*t(-44, -11), 5 * s, 5 * s, PUTIH)
    elips(*t(-44, -11), 3 * s, 3 * s, HITAM)
    isi([t(-60, -12), t(-112, -4), t(-60, -2)], HITAM)
    for k in range(4):
        garis([t(-5 + k * 9, -6 + k), t(35 + k * 12, 8 + k * 2)], 2, HITAM)


# ------------------------------------------------------------------
# 3. Lukisan
# ------------------------------------------------------------------
pita(106, 140, PUTIH)
pita(150, 162, BIRU_ABU)
for x in np.arange(0, LEBAR, 22):
    elips(x, 156, 4, 4, HITAM)

# leher
brokat(162, 540)
for sd in range(0, 360, 45):
    x = TENGAH + sd / 360 * LEBAR
    hias(x, 196, 44, 2 if sd % 90 == 0 else 1)
    hias(x, 514, 46, 3 if sd % 90 == 0 else 0)
for sd in (90, 270):
    for y, j in ((285, 1), (400, 2)):
        hias(TENGAH + sd / 360 * LEBAR, y, 46, j)
for sd in (0, 180):
    panel(sd, 63, 218, 490)

# bahu: kisi hijau dan jendela kecil
pita(540, 668, HIJAU_MUDA)
for x in np.arange(-200, LEBAR, 30):
    garis([(x, 566), (x + 100, 668)], 6, HIJAU)
    garis([(x + 100, 566), (x, 668)], 6, HIJAU)
    garis([(x, 566), (x + 100, 668)], 1.5, PUTIH)
for sd in (0, 90, 180, 270):
    c = TENGAH + sd / 360 * LEBAR
    for k, w in ((1.0, BIRU_ABU), (.86, PUTIH)):
        for dx, dy, rx, ry in ((0, 0, 110, 58), (-92, 8, 52, 34), (92, 8, 52, 34)):
            elips(c + dx * k, 624 + dy, rx * k, ry * k, w, n=40)
    for sisi in (-1, 1):
        x = TENGAH + (sd + sisi * 45) / 360 * LEBAR
        krisan(x, 618, 42, JINGGA, PEACH, 12)
pita(540, 566, KUNING)
pita(567, 570, HITAM)
pita(668, 686, KUNING)
pita(686, 716, HIJAU_MUDA)
for x in np.arange(0, LEBAR, 26):
    for k, w in ((11, HIJAU), (7, HIJAU_MUDA), (4, HIJAU)):
        elips(x, 704, k, k, w)

# badan
brokat(716, 1522)
for sd in range(0, 360, 45):
    x = TENGAH + sd / 360 * LEBAR
    hias(x + 8, 760, 62, 0 if sd % 90 == 0 else 1 + (sd // 90) % 2)
    hias(x, 1490, 58, 0 if sd % 90 == 0 else 1)
for sd in (60, 120, 240, 300):
    x = TENGAH + sd / 360 * LEBAR
    hias(x, 920, 58, 0)
    hias(x, 1100, 62, 1)
    hias(x, 1330, 54, 2)
for sd in (0, 180):
    panel(sd, 45, 800, 1470)
for sd in (90, 270):
    c = TENGAH + sd / 360 * LEBAR
    for k, w in ((8, HITAM), (0, PUTIH)):
        isi([(c, 800 - k), (c + 125 + k, 915), (c, 1030 + k), (c - 125 - k, 915)], w)
    c = panel(sd, 26, 1160, 1420, "lobus")
    for cc, y in ((c, 915), (c, 1290)):
        garis([(cc - 55, y + 55), (cc, y), (cc + 50, y - 40)], 5, ABU)
        for d in range(0, 360, 60):
            daun(cc, y, d, 45, 17)
        krisan(cc + 30, y - 25, 32, JINGGA)

# pita bawah bergaris tegak
pita(1522, 1595, BIRU_ABU)
pita(1522, 1530, HITAM)
for x in np.arange(0, LEBAR, 34):
    isi([(x + 3, 1538), (x + 30, 1538), (x + 28, 1595), (x + 5, 1595)], HIJAU)
    isi([(x + 7, 1542), (x + 26, 1542), (x + 24, 1595), (x + 9, 1595)], PUTIH)
    isi([(x + 13, 1548), (x + 20, 1548), (x + 19, 1595), (x + 14, 1595)], JINGGA)

# lukisan jendela (depan dan diulang di belakang)
MODE_FOTO = True
asal = TENGAH
for belakang in (0, 1):
    TENGAH = asal + belakang * LEBAR / 2

    # --- jendela leher: bambu, burung, bunga ---
    garis([(815, 470), (880, 420), (960, 365), (1010, 340), (1085, 285)], 4, ABU)
    garis([(845, 440), (860, 360), (890, 300)], 3, HITAM)
    for x, y, n in ((845, 315, 16), (895, 305, 14), (915, 335, 8), (1080, 290, 16), (1095, 325, 8)):
        for _ in range(n):
            daun(x + rng.uniform(-22, 22), y + rng.uniform(-30, 25), rng.uniform(55, 130), 30, 8, HITAM)
    bintik(875, 425, 55, 40, 60)
    for _ in range(40):
        daun(rng.uniform(830, 925), rng.uniform(390, 455), rng.uniform(0, 360), 20, 10,
             HITAM if rng.random() < .5 else ZAITUN)
    krisan(843, 385, 20, JINGGA)
    krisan(915, 398, 30, UNGU)
    krisan(940, 445, 30, JINGGA)
    garis([(935, 482), (975, 478), (1003, 455), (995, 425), (970, 410)], 2.5, HITAM)
    garis([(1025, 355), (1048, 418)], 5, HITAM)
    elips(1008, 340, 30, 19, BIRU_ABU, .5)
    elips(988, 347, 26, 12, KUNING, .5)
    elips(1012, 332, 20, 12, MERAH, .5)
    elips(985, 318, 18, 17, HITAM)
    elips(979, 314, 3, 3, PUTIH)
    isi([(970, 318), (953, 329), (973, 327)], HITAM)
    elips(1016, 250, 7, 7, EMAS)

    # --- jendela bahu ---
    garis([(940, 668), (965, 635), (1000, 622), (1045, 630)], 4, HITAM)
    for _ in range(30):
        daun(rng.uniform(950, 1035), rng.uniform(612, 650), rng.uniform(0, 360), 17, 9)
    bintik(960, 660, 28, 12, 25)
    krisan(925, 626, 19, JINGGA)
    krisan(970, 622, 17, PEACH)
    krisan(1045, 628, 18, KUNING, ZAITUN)
    elips(990, 592, 12, 6, JINGGA, .3)

    # --- jendela badan: batu, rumpun bunga, burung ---
    isi([(742, 805), (790, 805), (782, 900), (795, 990), (770, 1060), (742, 1100)], HIJAU_MUDA)
    isi([(770, 808), (800, 808), (790, 940), (762, 990)], HIJAU)
    isi([(800, 808), (826, 812), (814, 940), (795, 950)], HIJAU_MUDA)
    isi([(820, 840), (850, 836), (835, 925), (812, 920)], UNGU)
    for x in (765, 782, 808):
        garis([(x, 810), (x - 12, 940)], 2, HITAM)
    for x, y, rx, ry in ((925, 920, 80, 75), (870, 1000, 80, 60), (840, 1085, 95, 75),
                         (965, 1040, 55, 45), (1085, 1090, 70, 55), (1055, 1140, 50, 35),
                         (975, 1340, 110, 95), (1070, 1335, 65, 80), (915, 1280, 40, 35)):
        bintik(x, y, rx, ry, 110)
    garis([(880, 990), (975, 1020), (1020, 1080), (1045, 1140), (1055, 1200),
           (1062, 1260), (1030, 1310)], 6, ZAITUN)
    for x, y, d in ((845, 890, 200), (990, 950, -15), (975, 935, -55), (820, 955, 170),
                    (940, 1045, 40), (985, 1055, 70), (770, 1060, 150), (775, 1105, 190),
                    (855, 1110, 80), (895, 1100, 30), (1055, 1085, 220), (1095, 1085, -30),
                    (1065, 1120, 110), (950, 1280, 200), (905, 1275, 165), (1000, 1290, -40),
                    (1045, 1300, 45), (940, 1375, 140), (1015, 1320, 10), (860, 1400, 190)):
        daun(x, y, d, 52, 40, (HIJAU, HIJAU_MUDA, ZAITUN)[int(rng.integers(3))])
        daun(x, y, d + 55, 40, 28, HIJAU)
    for x, y in ((775, 1045), (800, 1115), (875, 905), (968, 1045)):
        krisan(x, y, 34, ABU, HITAM)
    peony(935, 915, 68, LILA)
    peony(868, 995, 66, KUNING)
    peony(820, 1066, 48, JINGGA)
    peony(885, 1085, 44, JINGGA)
    krisan(1022, 1018, 28, JINGGA)
    peony(1125, 1075, 42, UNGU)
    peony(1055, 1138, 36, EMAS)
    daun(1145, 1090, -20, 40, 26, JINGGA)
    daun(870, 1140, 50, 38, 30, KUNING)
    peony(920, 1380, 58, PEACH)
    peony(1085, 1335, 54, PEACH)
    peony(978, 1320, 66, UNGU)
    for x, y in ((835, 1405), (868, 1418), (1070, 1400), (1075, 1245), (1095, 1243), (1050, 1255)):
        elips(x, y, 16, 13, HITAM)
        elips(x, y, 13, 10, KUNING)
        daun(x, y + 8, 180, 24, 13)
    for x, y, d in ((935, 1365, 110), (1025, 1330, 40), (1000, 1290, -60)):
        daun(x, y, d, 40, 34, HIJAU_MUDA)
    burung(1030, 1205, 1.0)
    elips(1032, 1182, 20, 9, PEACH)
    elips(1160, 872, 27, 27, ABU)
    elips(1160, 872, 24, 24, EMAS)

TENGAH, MODE_FOTO = asal, False
kanvas += (rng.random((H, W))[..., None] - .5) * 9
kanvas = np.clip(kanvas, 0, 255) / 255.0


# ------------------------------------------------------------------
# 4. Model Blender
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
        bsdf.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in warna], 1)
    return m


verts, faces, uvs, idx, halus = [], [], [], [], []


def muka(f, mat, uv=None, licin=True):
    faces.append(f)
    idx.append(mat)
    uvs.append(uv or [(0, 0)] * len(f))
    halus.append(licin)


def putar(profil, mat_fn, bentuk=None, pakai_uv=False):
    """Putar profil (bawah ke atas). bentuk(j, sudut) mengubah (y, r)."""
    awal = len(verts)
    for j, (y, r) in enumerate(profil):
        for i in range(SEGMEN):
            th = -math.pi + 2 * math.pi * i / SEGMEN
            yy, rr = bentuk(y, r, th) if bentuk else (y, r)
            verts.append((rr * SKALA * math.sin(th), -rr * SKALA * math.cos(th),
                          (Y_ALAS - yy) * SKALA))
    for j in range(len(profil) - 1):
        for i in range(SEGMEN):
            a, b = awal + j * SEGMEN, awal + (j + 1) * SEGMEN
            n = (i + 1) % SEGMEN
            uv = None
            if pakai_uv:
                v0 = (Y_BAWAH - profil[j][0]) / (Y_BAWAH - Y_ATAS)
                v1 = (Y_BAWAH - profil[j + 1][0]) / (Y_BAWAH - Y_ATAS)
                u0, u1 = i / SEGMEN, (i + 1) / SEGMEN
                uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            muka((a + i, a + n, b + n, b + i), mat_fn(j), uv)
    return awal


def ukiran(sudut, y, r, jari, tebal, lilit):
    """Sulur ukiran timbul yang menempel pada dudukan."""
    awal, N, M = len(verts), 36, 8
    c, s = math.cos(sudut), math.sin(sudut)
    for i in range(N):
        t = i / (N - 1)
        a = lilit * t * 2 * math.pi * 1.4
        k = jari * (1 - .7 * t)
        dx, dy = math.cos(a) * k * lilit, math.sin(a) * k
        for j in range(M):
            b = 2 * math.pi * j / M
            h = dx + math.cos(a) * math.cos(b) * tebal * lilit
            v = dy + math.sin(a) * math.cos(b) * tebal
            d = r + math.sin(b) * tebal
            verts.append(((d * s + h * c) * SKALA, (-d * c + h * s) * SKALA,
                          (Y_ALAS - y - v) * SKALA))
    for i in range(N - 1):
        for j in range(M):
            a, b = awal + i * M, awal + (i + 1) * M
            f = (a + j, a + (j + 1) % M, b + (j + 1) % M, b + j)
            muka(f if lilit < 0 else f[::-1], 3)


def bentuk_dudukan(y, r, th):
    kaki = abs(math.cos(th * 3)) ** 6          # 6 kaki
    if y >= 1775:
        return y - (1 - kaki) * 45, r * (.95 + .07 * kaki)
    if y >= 1672:
        return y, r * (.97 + .06 * kaki)
    return y, r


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
    mats = [material("Lukisan", gambar=img), material("Glasir_Putih", PUTIH),
            material("Alas_Keramik", (185, 170, 145), kasar=.8),
            material("Kayu_Rosewood", (68, 34, 24), kasar=.3)]

    n_luar = len(PROFIL) - 1
    awal = putar(PROFIL + DALAM, lambda j: 0 if j < n_luar else 1, pakai_uv=True)
    muka(tuple(range(awal, awal + SEGMEN))[::-1], 2, licin=False)
    akhir = len(verts) - SEGMEN
    muka(tuple(range(akhir, akhir + SEGMEN)), 1, licin=False)

    awal = putar(DUDUKAN, lambda j: 3, bentuk_dudukan)
    muka(tuple(range(awal, awal + SEGMEN))[::-1], 3, licin=False)
    for k in range(6):
        t = k * math.pi / 3
        for sisi in (-1, 1):
            ukiran(t + sisi * .17, 1722, 284, 30, 7, sisi)
            ukiran(t + math.pi / 6 + sisi * .1, 1712, 268, 20, 6, -sisi)

    mesh = bpy.data.meshes.new(NAMA_FILE)
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    lapisan = mesh.uv_layers.new(name="UVMap")
    for poli, uv, mi, licin in zip(mesh.polygons, uvs, idx, halus):
        poli.material_index = mi
        poli.use_smooth = licin
        for loop, koordinat in zip(poli.loop_indices, uv):
            lapisan.data[loop].uv = koordinat
    mesh.update()
    obj = bpy.data.objects.new(NAMA_FILE, mesh)
    bpy.context.collection.objects.link(obj)


buat_model()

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
