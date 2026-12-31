"""
Lukisan 3D "Lancipan Tulang" untuk aset museum.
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
# BAGIAN 1: MELUKIS LANCIPAN TULANG
# ============================================================
# Koordinat mengikuti kanvas acuan 1199 x 714.
# Tiap tulang: potongan (y, x kiri, x kanan) dari atas ke bawah,
# lalu warna atas, warna tengah, dan warna pangkal.
TULANG = [
    ([(267, 49, 55), (280, 43, 61), (320, 39, 63), (360, 33, 61), (400, 31, 55),
      (425, 34, 50), (436, 40, 44)],
     (196, 132, 62), (214, 152, 70), (170, 96, 46)),
    ([(243, 103, 113), (250, 97, 119), (264, 102, 119), (300, 98, 117), (350, 94, 112),
      (400, 92, 110), (450, 93, 105), (483, 96, 98)],
     (212, 176, 128), (228, 196, 148), (222, 190, 146)),
    ([(173, 150, 154), (185, 147, 157), (260, 149, 158), (380, 148, 156),
      (470, 146, 152), (511, 147, 149)],
     (138, 76, 40), (170, 102, 52), (150, 88, 48)),
    ([(124, 208, 210), (150, 202, 213), (200, 197, 216), (300, 192, 217), (400, 187, 216),
      (470, 181, 213), (505, 179, 214), (522, 172, 213), (538, 206, 212)],
     (246, 226, 188), (240, 216, 172), (176, 126, 84)),
    ([(148, 294, 296), (175, 290, 300), (250, 280, 303), (350, 271, 302), (430, 269, 300),
      (475, 265, 303), (495, 268, 310), (508, 272, 297)],
     (214, 160, 80), (226, 176, 92), (136, 70, 40)),
    ([(78, 343, 347), (100, 341, 351), (180, 345, 355), (300, 346, 360), (420, 344, 362),
      (500, 342, 359), (575, 336, 349), (590, 328, 354), (606, 343, 353)],
     (170, 108, 50), (208, 148, 76), (178, 112, 58)),
    ([(170, 404, 410), (185, 402, 419), (220, 411, 437), (270, 424, 455), (320, 431, 467),
      (370, 430, 474), (410, 423, 475), (445, 414, 470), (465, 412, 463), (479, 432, 452)],
     (222, 170, 92), (236, 196, 120), (138, 66, 48)),
    ([(90, 535, 545), (105, 530, 549), (160, 526, 556), (240, 520, 564), (330, 517, 568),
      (420, 514, 571), (500, 512, 573), (550, 510, 576), (562, 511, 540), (568, 512, 518)],
     (216, 176, 136), (232, 204, 172), (208, 174, 142)),
    ([(29, 622, 626), (60, 620, 633), (120, 619, 637), (220, 620, 641), (340, 624, 647),
      (460, 625, 657), (560, 627, 665), (620, 625, 670), (645, 628, 669), (656, 642, 660)],
     (224, 180, 112), (228, 188, 128), (238, 212, 164)),
    ([(203, 708, 718), (212, 692, 724), (240, 687, 731), (280, 703, 744), (320, 717, 754),
      (355, 726, 766), (390, 727, 760), (420, 724, 760), (437, 707, 763), (450, 712, 768),
      (459, 728, 752)],
     (112, 46, 24), (168, 90, 38), (182, 108, 46)),
    ([(153, 805, 807), (185, 803, 813), (260, 807, 828), (340, 813, 838), (420, 819, 851),
      (500, 827, 861), (530, 825, 866), (555, 823, 867), (566, 857, 864)],
     (232, 196, 132), (230, 190, 122), (188, 130, 74)),
    ([(195, 870, 879), (215, 871, 884), (270, 876, 896), (350, 884, 909), (430, 883, 921),
      (465, 879, 928), (482, 877, 930), (485, 890, 912)],
     (216, 168, 98), (212, 162, 92), (112, 68, 38)),
    ([(247, 946, 952), (265, 944, 958), (310, 944, 968), (380, 949, 981), (440, 953, 993),
      (475, 954, 1001), (496, 950, 1003), (498, 962, 990)],
     (240, 212, 156), (236, 204, 142), (204, 152, 88)),
    ([(241, 1028, 1034), (260, 1024, 1042), (320, 1021, 1050), (335, 1020, 1067),
      (370, 1020, 1064), (385, 1018, 1083), (400, 1016, 1102), (430, 1012, 1096),
      (470, 1013, 1093), (492, 1028, 1096), (505, 1034, 1062), (512, 1044, 1056)],
     (170, 92, 42), (204, 138, 76), (192, 122, 70)),
    ([(220, 1080, 1092), (226, 1076, 1097), (240, 1082, 1096), (290, 1088, 1103),
      (350, 1099, 1115), (400, 1111, 1127), (430, 1121, 1132), (445, 1130, 1132)],
     (210, 164, 100), (232, 200, 144), (206, 156, 96)),
    ([(333, 1150, 1163), (338, 1131, 1170), (365, 1138, 1172), (400, 1148, 1170),
      (440, 1160, 1177), (490, 1169, 1180), (522, 1175, 1177)],
     (178, 110, 60), (222, 180, 128), (196, 132, 82)),
]

# Guratan pada permukaan tulang: (titik-titik, warna, tebal, kekuatan)
GURATAN = [
    # pita ukiran silang pada tulang besar di tengah
    ([(516, 338), (542, 336), (569, 339)], (104, 66, 42), 2.0, 0.85),
    ([(515, 359), (542, 357), (570, 360)], (104, 66, 42), 2.0, 0.85),
    ([(518, 340), (531, 357), (544, 338), (557, 358), (568, 341)], (104, 66, 42), 1.8, 0.8),
    ([(518, 357), (531, 339), (544, 357), (557, 339), (568, 357)], (104, 66, 42), 1.8, 0.8),
    ([(540, 190), (552, 186), (555, 205), (543, 208), (540, 190)], (150, 106, 76), 1.6, 0.6),
    ([(521, 450), (545, 446), (566, 455)], (156, 114, 84), 1.5, 0.5),
    # retakan
    ([(621, 264), (632, 260), (644, 257)], (108, 64, 34), 1.8, 0.8),
    ([(816, 392), (830, 384), (843, 380)], (110, 66, 34), 1.8, 0.8),
    ([(193, 362), (204, 356), (213, 355)], (130, 88, 54), 1.4, 0.6),
    ([(960, 360), (976, 392)], (168, 118, 70), 1.3, 0.55),
    ([(968, 355), (982, 384)], (168, 118, 70), 1.3, 0.45),
    ([(432, 340), (426, 380), (430, 420)], (158, 102, 58), 1.3, 0.45),
    # ujung gelap
    ([(344, 80), (346, 98)], (50, 26, 14), 4.0, 0.9),
    ([(872, 196), (877, 202)], (50, 26, 14), 5.0, 0.9),
    # gerigi
    ([(724, 222), (734, 236), (729, 240), (740, 254), (734, 258), (743, 271), (737, 276),
      (747, 289), (741, 294), (752, 308), (746, 312), (756, 326)], (238, 196, 138), 2.2, 0.85),
    ([(1030, 345), (1052, 356), (1062, 372)], (116, 62, 30), 2.5, 0.6),
    ([(1143, 345), (1158, 372), (1165, 410)], (108, 44, 34), 6.0, 0.55),
]

# Bercak pangkal dan rongga: (x, y, jari-jari x, jari-jari y, warna, kekuatan)
BERCAK = [
    (441, 452, 34, 30, (134, 56, 48), 0.75),
    (286, 494, 26, 20, (124, 58, 36), 0.7),
    (906, 455, 24, 34, (96, 60, 36), 0.6),
    (722, 232, 34, 50, (92, 34, 20), 0.6),
    (738, 447, 28, 13, (206, 140, 68), 0.7),
    (1048, 494, 13, 12, (240, 206, 164), 0.7),
    (1060, 350, 20, 22, (132, 70, 34), 0.6),
    (1156, 350, 16, 24, (118, 50, 40), 0.65),
    (647, 640, 26, 18, (186, 140, 92), 0.45),
    (342, 596, 14, 10, (224, 180, 124), 0.6),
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
    s = w * 0.92 / 1160.0
    px = (xx - w / 2) / s + 605
    py = (yy - h / 2) / s + 342

    ex = px + noise(h, w, 12, 5) * 0.9 + noise(h, w, 5, 6) * 0.6
    ey = py + noise(h, w, 12, 7) * 0.9 + noise(h, w, 5, 8) * 0.6

    # Latar putih gading
    pudar = np.hypot((xx - w / 2) / w, (yy - h / 2) / h)
    hasil = np.zeros((h, w, 3)) + (240, 237, 231)
    hasil -= (pudar * 30)[..., None]
    hasil += (noise(h, w, 70, 9) * 3 + noise(h, w, 3, 10) * 2)[..., None]

    # Tekstur yang dipakai bersama oleh semua tulang
    serat = noise(h, w // 6 + 2, 9, 11)
    serat = np.repeat(serat, 6, axis=0)[::6]
    serat = np.array([np.interp(np.arange(w) / 6, np.arange(serat.shape[1]), b) for b in serat])
    bercak_tua = noise(h, w, 24, 12)
    bercak_muda = noise(h, w, 14, 13)
    pori = np.clip((noise(h, w, 3, 18) - 0.5) * 3, 0, 1)
    butir = noise(h, w, 2.5, 16)
    relief = noise(h, w, 9, 20) * 0.6 + noise(h, w, 4, 21) * 0.4
    gy, gx = np.gradient(relief)
    timbul = np.clip((gx - gy) * 0.45, -0.12, 0.14)

    for potongan, atas, tengah, pangkal in TULANG:
        y = [p[0] for p in potongan]
        kiri = [p[1] for p in potongan]
        kanan = [p[2] for p in potongan]
        garis = list(zip(kiri, y)) + list(zip(kanan[::-1], y[::-1]))

        # Hanya hitung di kotak sekitar tulang supaya cepat
        x0 = max(int((min(kiri) - 605 - 25) * s + w / 2), 0)
        x1 = min(int((max(kanan) - 605 + 35) * s + w / 2), w)
        y0 = max(int((y[0] - 342 - 20) * s + h / 2), 0)
        y1 = min(int((y[-1] - 342 + 35) * s + h / 2), h)
        k = (slice(y0, y1), slice(x0, x1))
        qx, qy, tx, ty = px[k], py[k], ex[k], ey[k]

        # Bayangan lembut
        bayang = jarak_ke_garis(qx - 6, qy - 8, garis)
        bayang = np.where(di_dalam(qx - 6, qy - 8, garis), -bayang, bayang)
        hasil[k] = campur(hasil[k], (125, 112, 100), np.clip((10 - bayang) / 18, 0, 1) * 0.4)

        # Gradasi warna dari ujung ke pangkal
        posisi = np.clip((qy - y[0]) / (y[-1] - y[0]), 0, 1)
        tulang = np.stack([np.interp(posisi, [0, 0.45, 0.8, 1],
                                     [atas[c], tengah[c], tengah[c], pangkal[c]])
                           for c in range(3)], axis=-1)

        # Volume silinder: terang di kiri-tengah, gelap di tepi kanan
        a = np.interp(qy, y, kiri)
        b = np.interp(qy, y, kanan)
        u = np.clip((qx - (a + b) / 2) / np.maximum((b - a) / 2, 1), -1, 1)
        cahaya = np.interp(u, [-1, -0.55, -0.15, 0.35, 0.75, 1],
                           [0.80, 1.05, 1.12, 0.94, 0.72, 0.56])
        tulang = tulang * cahaya[..., None]
        kilau = np.exp(-((u + 0.25) / 0.2) ** 2) * 0.22
        tulang = campur(tulang, (255, 244, 214), kilau)

        # Serat memanjang, bercak, dan pori
        tulang += (serat[k] * 14)[..., None]
        tulang = campur(tulang, (130, 78, 42), np.clip(bercak_tua[k] - 0.1, 0, 0.45))
        tulang = campur(tulang, (246, 226, 190), np.clip(bercak_muda[k] - 0.3, 0, 0.45))
        tulang = campur(tulang, (112, 70, 42), pori[k] * 0.35)
        tulang *= (1 + timbul[k])[..., None]
        tulang += (butir[k] * 7)[..., None]

        for x, yb, rx, ry, warna, kuat in BERCAK:
            r = np.hypot((tx - x) / rx, (ty - yb) / ry) + bercak_muda[k] * 0.25
            tulang = campur(tulang, warna, np.clip((1.1 - r) * 2, 0, 1) * kuat)

        for titik, warna, tebal, kuat in GURATAN:
            d = np.full(tx.shape, 1e9)
            for p, q in zip(titik, titik[1:]):
                d = np.minimum(d, jarak_ke_garis(tx, ty, [p, q]))
            tulang = campur(tulang, warna, np.clip(tebal - d, 0, 1) * kuat)

        jarak = jarak_ke_garis(tx, ty, garis)
        dalam = di_dalam(tx, ty, garis)
        tulang = campur(tulang, (96, 56, 32), np.clip(1 - jarak / 2.5, 0, 1) * 0.4)
        alpha = np.clip(np.where(dalam, jarak, -jarak) * s * 0.9 + 0.5, 0, 1)[..., None]
        hasil[k] = hasil[k] * (1 - alpha) + np.clip(tulang, 0, 255) * alpha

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
img = bpy.data.images.new("Lukisan_LancipanTulang", RES_X, res_y, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.update()
img.pack()

mat_lukisan = buat_material("M_Lukisan", kasar=0.85, gambar=img)
x, z = kanvas_l / 2, kanvas_t / 2
kanvas = buat_objek(
    "Kanvas_LancipanTulang",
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
nama = "lancipan_tulang"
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
