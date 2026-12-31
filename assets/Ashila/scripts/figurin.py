"""
Figurin batu: sosok duduk bersila di atas alas.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Tekstur batu dibuat oleh kode, tanpa memuat file gambar.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "figurin"
TINGGI = 0.45                # meter
SK = TINGGI / 865            # satuan model = piksel foto

rng = np.random.default_rng(12)


# ------------------------------------------------------------------
# Pembuat bentuk dasar (x kanan, y negatif = depan, z atas)
# ------------------------------------------------------------------
def objek(nama, verts, faces, mat):
    mesh = bpy.data.meshes.new(nama)
    mesh.from_pydata([tuple(np.array(v) * SK) for v in verts], [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def elipsoid(pusat, jari, mat, N=28, M=16):
    cx, cy, cz = pusat
    rx, ry, rz = jari
    v = [(cx, cy, cz - rz)]
    for k in range(1, M):
        f = -math.pi / 2 + math.pi * k / M
        for i in range(N):
            a = 2 * math.pi * i / N
            v.append((cx + rx * math.cos(f) * math.cos(a), cy + ry * math.cos(f) * math.sin(a),
                      cz + rz * math.sin(f)))
    v.append((cx, cy, cz + rz))
    f = [(0, 1 + (i + 1) % N, 1 + i) for i in range(N)]
    for k in range(M - 2):
        a, b = 1 + k * N, 1 + (k + 1) * N
        f += [(a + i, a + (i + 1) % N, b + (i + 1) % N, b + i) for i in range(N)]
    a, atas = 1 + (M - 2) * N, len(v) - 1
    f += [(a + i, a + (i + 1) % N, atas) for i in range(N)]
    return objek("elips", v, f, mat)


def pipa(titik, jari, mat, M=16, pipih=1.0):
    """Pipa tertutup; jari boleh berbeda di tiap titik. pipih: skala arah depan."""
    p = np.array(titik, float)
    r = np.broadcast_to(np.array(jari, float), len(p))
    v, f = [], []
    for i in range(len(p)):
        arah = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]
        arah /= np.linalg.norm(arah) + 1e-9
        acuan = (0, 1, 0) if abs(arah[1]) < .9 else (1, 0, 0)
        a = np.cross(arah, acuan)
        a /= np.linalg.norm(a)
        b = np.cross(arah, a)
        for j in range(M):
            s = 2 * math.pi * j / M
            q = (a * math.cos(s) + b * math.sin(s)) * r[i]
            q[1] *= pipih
            v.append(tuple(p[i] + q))
    for i in range(len(p) - 1):
        for j in range(M):
            a0, a1 = i * M, (i + 1) * M
            f.append((a0 + j, a0 + (j + 1) % M, a1 + (j + 1) % M, a1 + j))
    f.append(tuple(range(M))[::-1])
    f.append(tuple(range(len(v) - M, len(v))))
    return objek("pipa", v, f, mat)


def anggota(a, b, ra, rb, mat):
    """Lengan/kaki: pipa mengecil dengan sendi bulat."""
    return [pipa([a, b], (ra, rb), mat), elipsoid(a, (ra,) * 3, mat), elipsoid(b, (rb,) * 3, mat)]


def halus(titik, n=8):
    p = np.array(titik, float)
    p = np.r_[p[:1], p, p[-1:]]
    h = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            h.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                           + (3 * b - a - 3 * c + d) * t ** 3))
    h.append(p[-2])
    return np.array(h)


# ------------------------------------------------------------------
# Material
# ------------------------------------------------------------------
def tekstur_batu():
    N = 1024

    def noise(n):
        g = rng.random((n + 1, n + 1))
        t = np.linspace(0, n, N, endpoint=False)
        i = t.astype(int)
        f = t - i
        a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f
        b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f
        return a * (1 - f[:, None]) + b * f[:, None]

    warna = np.zeros((N, N, 3)) + (208, 192, 160)
    warna += ((noise(9) - .5) * 46)[..., None] * (1, .95, .8)      # bercak kekuningan
    warna += ((noise(60) - .5) * 30)[..., None]
    warna += ((noise(330) - .5) * 44)[..., None]                   # butiran pasir
    warna[noise(180) > .83] -= 45                                  # pori gelap
    rgba = np.ones((N, N, 4), np.float32)
    rgba[..., :3] = np.clip(warna, 0, 255) / 255
    img = bpy.data.images.new("batu", N, N, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def material(nama, warna=None, gambar=None, kasar=.45):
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


def gabung(objs, nama):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = nama
    return objs[0]


def lebur(obj, ukuran):
    """Voxel remesh agar bagian yang bertumpuk menyatu seperti satu balok kayu."""
    mod = obj.modifiers.new("lebur", "REMESH")
    mod.mode = 'VOXEL'
    mod.voxel_size = ukuran * SK
    mod.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod.name)


def uv_kotak(obj):
    lapisan = obj.data.uv_layers.get("UVMap") or obj.data.uv_layers.new(name="UVMap")
    skala = 1 / (880 * SK)
    for poli in obj.data.polygons:
        n = poli.normal
        for li in poli.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            datar = co.y if abs(n.x) > abs(n.y) else co.x
            tegak = co.z
            if abs(n.z) > .8:
                datar, tegak = co.x, co.y
            lapisan.data[li].uv = (datar * skala + .5, tegak * skala)


# ------------------------------------------------------------------
def busur(x, z, y, rx, rz, a0, a1, tebal, mat, n=16):
    """Lengkungan menghadap depan."""
    return pipa([(x + rx * math.cos(a), y, z + rz * math.sin(a))
                 for a in np.linspace(a0, a1, n)], tebal, mat, 10)


def bagian(m):
    b = []
    E, P = elipsoid, pipa

    # alas batu bersudut membulat
    N = 64
    v = []
    for z, k in ((0, .96), (8, 1.0), (72, .98), (86, .93)):
        for i in range(N):
            a = 2 * math.pi * i / N
            c, s = math.cos(a), math.sin(a)
            v.append((190 * k * math.copysign(abs(c) ** .3, c),
                      140 * k * math.copysign(abs(s) ** .3, s) - 10, z))
    f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i)
         for j in range(3) for i in range(N)]
    f += [tuple(range(N))[::-1], tuple(range(3 * N, 4 * N))]
    b.append(objek("alas", v, f, m))

    # pinggul, perut, dada
    b.append(E((0, 20, 175), (145, 105, 95), m))
    b.append(P([(0, 20, 180), (0, 15, 300), (0, 15, 400), (0, 20, 500)],
               (134, 122, 132, 136), m, 40, .72))
    for s in (-1, 1):
        b.append(E((s * 45, -36, 325), (78, 62, 92), m))           # perut dua belahan
        b.append(E((s * 62, -34, 450), (82, 58, 62), m))           # dada
        b.append(E((s * 58, -90, 438), (9, 7, 9), m, 12, 8))
    b.append(E((0, 15, 488), (168, 78, 62), m))                    # bahu
    b.append(E((0, 25, 215), (162, 100, 82), m))                   # pangkuan

    # lengan dan tangan memegang benda bulat
    for s in (-1, 1):
        b += anggota((s * 152, 10, 492), (s * 180, 5, 345), 48, 36, m)
        b += anggota((s * 180, 5, 345), (s * 128, -108, 252), 36, 24, m)
        b.append(E((s * 122, -126, 238), (46, 38, 30), m))
        b.append(E((s * 118, -134, 266), (34, 30, 24), m))
        for k in range(4):
            x = s * (88 + k * 19)
            b.append(P(halus([(x, -138, 248), (x, -168, 232), (x, -150, 214)]), 10, m, 10))

    # kaki bersila
    for s in (-1, 1):
        b += anggota((s * 80, 15, 165), (s * 178, -55, 128), 68, 46, m)        # paha
    b += anggota((-178, -55, 122), (40, -135, 122), 40, 27, m)                 # betis kiri
    b += anggota((178, -55, 135), (-60, -115, 160), 40, 27, m)                 # betis kanan
    b.append(E((66, -142, 112), (52, 27, 21), m))                              # telapak
    for k in range(4):
        b.append(E((100 + k * 7, -146 + k * 9, 108), (11, 12, 11), m, 12, 8))

    # sabuk dan hiasan tengah
    b.append(P([(125 * math.sin(a), 15 - 115 * math.cos(a), 218)
                for a in np.linspace(-1.9, 1.9, 30)], 22, m, 14))
    b.append(E((0, -108, 215), (34, 20, 32), m))
    b.append(busur(0, 215, -128, 19, 18, 0, 2 * math.pi, 7, m))
    b.append(E((0, -128, 215), (8, 8, 8), m, 12, 8))
    for s in (-1, 1):
        for x, z, r in ((48, 232, 17), (50, 196, 16), (84, 218, 14), (24, 172, 17)):
            b.append(E((s * x, -112 + x * .12, z), (r, 14, r), m, 16, 10))
            b.append(busur(s * x, z, -126 + x * .12, r * .55, r * .55, 0, 2 * math.pi, 4.5, m))
    b.append(E((0, -112, 158), (20, 18, 24), m))

    # leher dan kepala
    b.append(P([(0, 8, 510), (0, -2, 600)], (72, 62), m, 32))
    b.append(E((0, 8, 700), (112, 108, 115), m, 48, 32))           # tengkorak
    b.append(E((0, -22, 660), (100, 92, 88), m, 40, 24))           # wajah
    b.append(E((0, -74, 603), (50, 36, 30), m))                    # dagu
    for s in (-1, 1):
        b.append(E((s * 52, -84, 650), (40, 32, 34), m))           # pipi
        b.append(P(halus([(s * 8, -115, 710), (s * 42, -116, 722), (s * 82, -92, 708)]),
                   8, m, 12))                                      # alis
        b.append(E((s * 43, -109, 692), (23, 11, 11), m))          # bola mata
        for dz, t in ((7, 5), (-8, 3.8)):                          # kelopak
            b.append(P(halus([(s * 20, -114, 691), (s * 43, -122, 692 + dz),
                              (s * 68, -108, 694)]), t, m, 10))
        b.append(E((s * 17, -125, 649), (16, 16, 13), m))          # cuping hidung
        # telinga, anting besar, bunga
        b.append(E((s * 112, 5, 668), (17, 25, 42), m))
        b.append(busur(s * 128, 617, -30, 30, 32, 0, 2 * math.pi, 13, m, 24))
        for k in range(6):
            a = k * math.pi / 3
            b.append(E((s * 108 + 17 * math.cos(a), -48, 714 + 17 * math.sin(a)),
                       (11, 11, 11), m, 12, 8))
        b.append(E((s * 108, -56, 714), (10, 10, 10), m, 12, 8))
    b.append(P([(0, -110, 708), (0, -126, 680), (0, -138, 654)], (10, 15, 20), m, 16))
    b.append(P(halus([(-34, -112, 627), (-14, -124, 632), (0, -122, 629),
                      (14, -124, 632), (34, -112, 627)]), 7, m, 12))       # bibir atas
    b.append(P(halus([(-30, -112, 621), (0, -123, 612), (30, -112, 621)]), 8, m, 12))

    # rambut: ikal di dahi, alur, dan sanggul
    for x in range(-90, 91, 30):
        y = 8 - 108 * math.sqrt(max(1 - (x / 112) ** 2 - (58 / 115) ** 2, .05)) - 4
        s = 1 if x >= 0 else -1
        t = np.linspace(0, 1, 16)
        a = s * t * 7 + math.pi / 2
        r = 17 * (1 - .65 * t)
        b.append(P([(x + r[i] * math.cos(a[i]), y, 755 + r[i] * math.sin(a[i]))
                    for i in range(16)], 6, m, 10))
    for x in range(-84, 85, 21):                                   # alur sisiran ke belakang
        k = math.sqrt(1 - (x / 112) ** 2)
        b.append(P([(x, 8 + 108 * k * math.cos(a), 700 + 116 * k * math.sin(a))
                    for a in np.linspace(2.25, .15, 24)], 5, m, 8))
    b.append(P([(0, 15, 800), (0, 15, 825)], (52, 40), m, 32))
    b.append(busur(0, 818, -28, 44, 6, math.pi, 2 * math.pi, 7, m))
    b.append(E((0, 15, 840), (46, 46, 34), m))
    for z, r in ((832, 44), (846, 40), (860, 28)):
        b.append(P([(r * math.cos(a), 15 + r * math.sin(a), z)
                    for a in np.linspace(0, 2 * math.pi, 30)], 5, m, 8))
    b.append(P(halus([(60, 75, 660), (78, 92, 580), (66, 92, 525)]), (28, 24, 20, 18, 17, 16,
               15, 15, 14, 13, 13, 12, 12, 11, 11, 10, 10), m))    # juntaian rambut
    return b


def kasarkan(obj, kuat):
    """Permukaan batu yang tidak rata."""
    mesh = obj.data
    n = len(mesh.vertices)
    co = np.empty(n * 3)
    mesh.vertices.foreach_get("co", co)
    nor = np.array([v.normal[:] for v in mesh.vertices])
    p = co.reshape(n, 3) / SK
    g = (np.sin(p[:, 0] * .11 + np.sin(p[:, 2] * .07) * 3)
         * np.sin(p[:, 1] * .13 + p[:, 0] * .03) * np.sin(p[:, 2] * .12))
    geser = (g * .6 + (rng.random(n) - .5) * .8) * kuat * SK
    mesh.vertices.foreach_set("co", (p * SK + nor * geser[:, None]).ravel())
    mesh.update()


def buat_model():
    # kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
    for lama in list(bpy.context.scene.objects):
        if lama.type == 'MESH':
            bpy.data.objects.remove(lama, do_unlink=True)

    batu = material("batu_kapur", gambar=tekstur_batu(), kasar=.95)
    figur = gabung(bagian(batu), NAMA_FILE)
    lebur(figur, 4.0)
    kasarkan(figur, 1.4)
    uv_kotak(figur)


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
