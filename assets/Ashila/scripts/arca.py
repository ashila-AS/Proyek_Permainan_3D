"""
Arca Jambhala di singgasana perunggu.
Jalankan di file Blender baru: Scripting > Open > Run Script.
"""
import os
import math
import bpy

NAMA_FILE = "arca"
TINGGI = 0.5           # tinggi total (meter)
S = TINGGI / (540 - 22)       # ukuran memakai piksel foto
verts, faces = [], []


def P(x, y, d=0):
    """(x, y) piksel foto, d = maju ke arah penonton."""
    return ((x - 195) * S, -d * S, (540 - y) * S)


def bulat(x, y, d, rx, ry, rd, n=20, m=12):
    a = len(verts)
    cx, cy, cz = P(x, y, d)
    for j in range(m + 1):
        t = math.pi * j / m
        for i in range(n):
            u = 2 * math.pi * i / n
            verts.append((cx + rx * S * math.sin(t) * math.cos(u),
                          cy + rd * S * math.sin(t) * math.sin(u),
                          cz + ry * S * math.cos(t)))
    for j in range(m):
        for i in range(n):
            p, q = a + j * n + i, a + j * n + (i + 1) % n
            faces.append((p, p + n, q + n, q))


def tabung(titik, r0, r1=None, n=12):
    """Pipa melalui titik (x, y, d); jari-jari berubah dari r0 ke r1."""
    r1 = r0 if r1 is None else r1
    for k in range(len(titik) - 1):
        A, B = P(*titik[k]), P(*titik[k + 1])
        v = [B[i] - A[i] for i in range(3)]
        L = math.sqrt(sum(c * c for c in v)) or 1
        v = [c / L for c in v]
        h = (0, 0, 1) if abs(v[2]) < .9 else (1, 0, 0)
        e = (v[1] * h[2] - v[2] * h[1], v[2] * h[0] - v[0] * h[2], v[0] * h[1] - v[1] * h[0])
        le = math.sqrt(sum(c * c for c in e))
        e = [c / le for c in e]
        f = (v[1] * e[2] - v[2] * e[1], v[2] * e[0] - v[0] * e[2], v[0] * e[1] - v[1] * e[0])
        a = len(verts)
        ra = r0 + (r1 - r0) * k / (len(titik) - 1)
        rb = r0 + (r1 - r0) * (k + 1) / (len(titik) - 1)
        for C, r in ((A, ra), (B, rb)):
            for i in range(n):
                u = 2 * math.pi * i / n
                verts.append(tuple(C[j] + r * S * (e[j] * math.cos(u) + f[j] * math.sin(u))
                                   for j in range(3)))
        for i in range(n):
            faces.append((a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i))
        x, y, d = titik[k + 1]
        bulat(x, y, d, rb, rb, rb, n, 6)          # sambungan halus


def balok(x0, x1, y0, y1, d0, d1):
    a = len(verts)
    for d in (d0, d1):
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            verts.append(P(x, y, d))
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        faces.append(tuple(a + i for i in f))


def lingkar(x, y, d, rx, ry, a0=0, a1=360, n=48):
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             y - ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)), d) for i in range(n + 1)]


def manik(titik, r):
    for t in titik:
        bulat(*t, r, r, r, 8, 6)


# ---------- alas bertingkat ----------
balok(62, 328, 512, 540, -35, 45)
balok(72, 318, 500, 512, -32, 38)
balok(84, 306, 462, 500, -35, 5)              # dinding belakang alas
balok(92, 298, 450, 464, -35, 35)
balok(100, 290, 405, 418, -35, 40)
balok(108, 282, 392, 406, -35, 32)
for x in (105, 148, 195, 242, 285):           # lima kendi harta
    bulat(x, 494, 46, 15, 14, 14)
    tabung([(x, 481, 46), (x, 473, 46)], 6)
    bulat(x, 472, 46, 9, 4, 9)

for s in (-1, 1):                             # semua bagian bingkai dicerminkan
    X = lambda dx: 195 + s * dx
    # singa kecil penyangga
    balok(X(52), X(84), 418, 450, -20, 15)
    bulat(X(68), 436, 22, 19, 16, 16)
    bulat(X(64), 424, 34, 13, 12, 12)
    for dx in (52, 76):
        tabung([(X(dx), 440, 30), (X(dx), 450, 40)], 6)
        bulat(X(dx - 6 if dx < 60 else dx - 18), 421, 45, 3, 3, 3)
    # tiang singgasana
    tabung([(X(98), 405, -15), (X(92), 170, -20)], 7)
    # hewan mitos (vyala) berdiri di sisi
    tabung([(X(120), 400, -5), (X(112), 370, 0), (X(122), 340, 0), (X(108), 318, 5)], 10, 8)
    bulat(X(110), 308, 8, 12, 11, 11)
    tabung([(X(116), 300, 8), (X(128), 286, 5)], 4, 2)
    for y0, y1 in ((345, 335), (372, 392), (322, 345)):
        tabung([(X(112), y0, 4), (X(134), y1, 8)], 5, 3)
    # hewan atas
    bulat(X(100), 268, -5, 14, 22, 11)
    bulat(X(106), 240, 0, 11, 11, 10)
    tabung([(X(98), 290, -5), (X(122), 300, 0), (X(128), 275, 0)], 5, 2)
    # palang sandaran
    tabung([(X(0), 222, -28), (X(122), 222, -18)], 7)
    tabung([(X(30), 208, -28), (X(112), 208, -20)], 4)
    bulat(X(125), 222, -18, 9, 12, 9)

# ---------- prabha (lingkaran cahaya) ----------
bulat(178, 165, -32, 62, 74, 7)
for rx, ry, r in ((50, 62, 5), (64, 77, 7)):
    tabung(lingkar(178, 165, -22, rx, ry), r)
tabung(lingkar(178, 150, -26, 72, 80, 0, 180), 6)
for a in (0, 35, 65, 115, 145, 180):
    c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
    tabung([(178 + 72 * c, 150 - 80 * s_, -26), (178 + 88 * c, 150 - 96 * s_, -26)], 5, 3)
manik(lingkar(178, 165, -14, 57, 69, n=36), 3)
# kemuncak payung
for y, rx, ry in ((66, 16, 5), (54, 8, 9), (41, 11, 5), (30, 5, 8)):
    bulat(170, y, -26, rx, ry, rx)

# ---------- bantalan teratai ----------
bulat(195, 378, 5, 85, 20, 38)
for i in range(13):
    bulat(117 + i * 13, 386, 34 - abs(i - 6) * 1.5, 7, 12, 6, 10, 8)

# ---------- tokoh (Jambhala/Kubera) ----------
bulat(182, 300, 12, 40, 38, 30)                         # perut buncit
bulat(182, 255, 8, 35, 32, 22)                          # dada
bulat(180, 338, 8, 46, 22, 30)                          # pinggul
tabung([(180, 235, 10), (177, 215, 14)], 11)            # leher
bulat(172, 194, 18, 24, 26, 23)                         # kepala
for x in (163, 184):
    bulat(x, 189, 39, 7, 3, 3, 10, 6)                   # mata
tabung([(173, 189, 40), (173, 201, 45)], 2.5, 4)        # hidung
tabung([(165, 208, 39), (174, 210, 42), (183, 207, 39)], 2)
for x in (146, 199):                                    # telinga dan anting
    bulat(x, 198, 15, 5, 12, 6)
    tabung(lingkar(x, 214, 18, 7, 8, n=16), 2.5)
# mahkota
tabung(lingkar(172, 176, 20, 25, 6, 180, 360), 4)
for x, y in ((153, 168), (172, 160), (191, 168)):
    tabung([(x, 175, 34), (x, y - 8, 28)], 7, 2)
bulat(166, 155, 12, 16, 17, 15)
bulat(164, 135, 10, 9, 11, 9)
# kalung, tali dada, sabuk
manik(lingkar(180, 228, 29, 25, 22, 200, 340, 14), 3.5)
manik(lingkar(182, 240, 32, 34, 42, 205, 335, 20), 3)
tabung([(208, 240, 26), (200, 285, 42), (175, 325, 40), (150, 335, 25)], 2.5)
tabung(lingkar(181, 324, 16, 43, 12, 180, 360), 5)
# lengan kanan (kiri foto): memegang buah
tabung([(152, 245, 14), (128, 285, 18), (125, 318, 38)], 14, 8)
bulat(125, 320, 46, 10, 10, 9)
bulat(122, 308, 50, 9, 11, 9)
# lengan kiri (kanan foto): memegang garangan
tabung([(214, 245, 14), (238, 280, 18), (240, 312, 36)], 14, 8)
bulat(241, 314, 42, 10, 9, 9)
tabung([(246, 292, 45), (243, 320, 48), (240, 350, 45), (246, 372, 40)], 9, 3)
bulat(248, 287, 47, 9, 9, 9)
for x, y in ((136, 292), (232, 291)):                   # gelang lengan atas
    bulat(x, y - 22, 17, 14, 5, 14)
# kaki kiri dilipat
tabung([(195, 338, 25), (250, 350, 35), (215, 365, 48), (180, 362, 50)], 20, 9)
bulat(172, 362, 52, 14, 8, 10)
# kaki kanan ditekuk turun menapak teratai
tabung([(165, 335, 25), (132, 325, 45), (148, 372, 52)], 20, 9)
bulat(153, 382, 58, 15, 8, 13)
tabung(lingkar(165, 385, 50, 24, 8), 5)                 # teratai kaki
# untaian kain
tabung([(185, 362, 40), (175, 385, 45), (200, 398, 46), (228, 392, 40)], 6, 3)

# ---------- objek Blender ----------
# kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
for lama in list(bpy.context.scene.objects):
    if lama.type == 'MESH':
        bpy.data.objects.remove(lama, do_unlink=True)
mesh = bpy.data.meshes.new(NAMA_FILE)
mesh.from_pydata(verts, [], faces)
mesh.update()
for p in mesh.polygons:
    p.use_smooth = len(p.vertices) == 4 and p.area < 200 * S * S

mat = bpy.data.materials.new("Perunggu_Gelap")
mat.use_nodes = True
b = mat.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.035, 0.032, 0.03, 1)
b.inputs["Metallic"].default_value = 0.85
b.inputs["Roughness"].default_value = 0.38
mat.diffuse_color = (0.06, 0.055, 0.05, 1)
mesh.materials.append(mat)
bpy.context.collection.objects.link(bpy.data.objects.new(NAMA_FILE, mesh))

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
