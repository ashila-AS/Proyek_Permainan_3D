"""
Patung kayu: sosok berjongkok memegang perisai ukir tembus, di atas alas bundar.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Serat kayu dibuat oleh kode, tanpa memuat file gambar.
"""
import os
import math
import bpy
import numpy as np
from mathutils import Vector

NAMA_FILE = "patung"
TINGGI = 0.5                 # meter
SK = TINGGI / 370            # satuan model = piksel foto

rng = np.random.default_rng(8)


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
# Material serat kayu
# ------------------------------------------------------------------
def tekstur_kayu(nama, terang, gelap):
    W = H = 768
    x = np.linspace(0, 1, W, endpoint=False)[None, :]
    y = np.linspace(0, 1, H, endpoint=False)[:, None]

    def noise(nx, ny):
        g = rng.random((ny + 1, nx + 1))
        fx, fy = x[0] * nx, y[:, 0] * ny
        xi, yi = fx.astype(int), fy.astype(int)
        u, v = fx - xi, (fy - yi)[:, None]
        atas = g[yi][:, xi] * (1 - u) + g[yi][:, xi + 1] * u
        bawah = g[yi + 1][:, xi] * (1 - u) + g[yi + 1][:, xi + 1] * u
        return atas * (1 - v) + bawah * v

    serat = .5 + .5 * np.sin((x * 38 + noise(9, 4) * 4) * 2 * math.pi)
    m = np.clip(serat ** 3 * .3 + (noise(14, 10) - .45) * 1.1 + (noise(180, 40) - .5) * .8, 0, 1)
    warna = np.array(terang) * (1 - m[..., None]) + np.array(gelap) * m[..., None]
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = np.clip(warna, 0, 255) / 255
    img = bpy.data.images.new(nama, W, H, alpha=True)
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
    skala = 1 / (380 * SK)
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
# Bagian-bagian patung
# ------------------------------------------------------------------
def buat_badan(kayu):
    b = []
    # batang tubuh
    b.append(pipa([(0, 20, 88), (0, 18, 120), (0, 12, 155), (0, 10, 190), (0, 12, 222)],
                  (34, 29, 31, 41, 30), kayu, 24, .8))
    b.append(elipsoid((0, 22, 90), (40, 32, 27), kayu))
    b.append(elipsoid((0, 10, 205), (52, 29, 30), kayu))
    for s in (-1, 1):
        b.append(elipsoid((s * 19, -7, 206), (23, 10, 14), kayu))          # dada
        b += anggota((s * 45, 10, 212), (s * 68, 2, 154), 18, 13, kayu)     # lengan atas
        b += anggota((s * 68, 2, 154), (s * 58, -48, 170), 13, 9, kayu)     # lengan bawah
        b += anggota((s * 24, 18, 92), (s * 46, -30, 118), 23, 15, kayu)    # paha
        b += anggota((s * 46, -30, 118), (s * 42, -6, 52), 15, 9, kayu)     # betis
        b.append(elipsoid((s * 42, -18, 46), (13, 25, 10), kayu))           # kaki
    b.append(elipsoid((0, 30, 56), (22, 18, 22), kayu))                     # tumpuan duduk

    # leher dan kepala
    b.append(pipa([(0, 12, 218), (0, 4, 262)], (23, 21), kayu))
    b.append(elipsoid((0, 6, 318), (39, 45, 52), kayu, 36, 24))             # tengkorak
    b.append(elipsoid((0, -14, 288), (33, 32, 36), kayu))                   # wajah bawah
    b.append(elipsoid((0, -34, 263), (20, 16, 15), kayu))                   # dagu
    b.append(pipa(halus([(-33, -22, 318), (-18, -38, 327), (0, -40, 322),
                         (18, -38, 327), (33, -22, 318)]), 6.5, kayu))      # alis
    b.append(pipa([(0, -40, 322), (0, -50, 303), (0, -55, 291)], (5, 7, 8), kayu))
    for s in (-1, 1):
        b.append(elipsoid((s * 7, -48, 291), (7, 7, 6), kayu))              # cuping hidung
        b.append(elipsoid((s * 39, 8, 303), (7, 13, 20), kayu))             # telinga
        b.append(elipsoid((s * 22, -28, 293), (13, 13, 14), kayu))          # pipi
    badan = gabung(b, "badan")
    lebur(badan, 2.6)
    return badan


def rincian(kayu, tua, putih, biru, hitam):
    d = []
    for s in (-1, 1):
        d.append(elipsoid((s * 16, -40.5, 311), (9.5, 5, 6), putih, 20, 12))
        d.append(elipsoid((s * 16, -45.5, 311), (4.3, 2, 4.3), biru, 16, 10))
        d.append(elipsoid((s * 16, -47.3, 311), (1.7, 1, 1.7), hitam, 10, 6))
        for dz in (6.5, -6):                                                # kelopak mata
            d.append(pipa(halus([(s * 4, -43, 311), (s * 16, -46, 311 + dz),
                                 (s * 29, -38, 312)]), 2.2, kayu, 8))
        d.append(pipa(halus([(s * 39, -1, 314), (s * 46, 7, 309), (s * 45, 13, 295),
                             (s * 40, 5, 290)]), 2.8, tua, 8))              # lekuk telinga
        d.append(elipsoid((s * 5, -53, 286), (3, 3, 2), hitam, 10, 6))      # lubang hidung
    d.append(pipa(halus([(-16, -42, 275), (0, -48, 277), (16, -42, 275)]), 3.6, tua, 10))
    d.append(pipa(halus([(-14, -42, 269), (0, -47, 268), (14, -42, 269)]), 3.2, tua, 10))
    d.append(pipa(halus([(-34, -6, 292), (-27, -33, 263), (0, -50, 255),
                         (27, -33, 263), (34, -6, 292)]), 3, tua, 8))       # garis janggut
    d.append(pipa(halus([(-33, -14, 336), (-19, -24, 348), (0, -27, 353),
                         (19, -24, 348), (33, -14, 336)]), 1.8, tua, 8))    # batas rambut
    for s in (-1, 1):                                                       # jari tangan
        for k in range(4):
            z = 185 - k * 9
            d.append(pipa(halus([(s * 61, -46, z - 6), (s * 57, -63, z - 2),
                                 (s * 45, -66, z)]), 4, kayu, 10))
        d.append(elipsoid((s * 59, -50, 170), (9, 11, 17), kayu))
        for k in range(4):                                                  # jari kaki
            d.append(elipsoid((s * 42 - 9 + k * 6, -42, 42), (3.3, 6, 4), kayu, 12, 8))
    return d


def buat_perisai(tua):
    """Perisai ukir tembus. Koordinat (x, z) pada bidang yang sedikit melengkung."""
    d = []

    def di_perisai(x, z):
        return (x, -68 + (x / 58) ** 2 * 13, z)

    def ukir(titik, tebal, ujung=None, cermin=True):
        p = halus(titik, 9)
        r = np.linspace(tebal, tebal if ujung is None else ujung, len(p))
        for s in ((1, -1) if cermin else (1,)):
            d.append(pipa([di_perisai(s * x, z) for x, z in p], r, tua, 10, 1.15))
            for i in (0, -1):
                d.append(elipsoid(di_perisai(s * p[i][0], p[i][1]), (r[i], r[i] * 1.15, r[i]),
                                  tua, 10, 8))

    # bingkai
    ukir([(0, 208), (16, 205), (28, 220), (44, 220), (55, 204), (58, 170), (54, 125),
          (55, 80), (50, 46), (25, 38), (0, 38)], 6.5)
    # tulang tengah
    ukir([(0, 40), (0, 205)], 4.5, cermin=False)
    # sulur-sulur
    ukir([(0, 182), (14, 196), (34, 200), (42, 186), (34, 176), (27, 184), (33, 188)], 5.5, 3.5)
    ukir([(55, 182), (38, 166), (22, 172), (16, 162), (23, 155), (30, 161)], 5, 3.5)
    ukir([(0, 160), (12, 146), (30, 143), (43, 154), (50, 142), (42, 134), (37, 142)], 5.5, 3.5)
    ukir([(0, 118), (20, 128), (22, 110), (36, 104), (47, 116), (40, 125), (35, 117)], 6, 3.5)
    ukir([(55, 100), (40, 88), (24, 93), (13, 82), (20, 73), (29, 78), (25, 85)], 5.5, 3.5)
    ukir([(0, 92), (10, 70), (30, 64), (43, 75), (50, 66), (42, 55), (35, 62)], 5.5, 3.5)
    ukir([(0, 62), (14, 48), (25, 40)], 5)
    ukir([(22, 172), (30, 143)], 3.5)
    ukir([(22, 110), (24, 93)], 4)
    # mata ukiran dan deretan gerigi
    for x, z in ((14, 177), (44, 98), (12, 132)):
        for s in (-1, 1):
            lingkar = [di_perisai(s * x + 6 * math.cos(a), z + 6 * math.sin(a))
                       for a in np.linspace(0, 2 * math.pi, 15)]
            d.append(pipa(lingkar, 2.6, tua, 8))
    for x in range(-18, 19, 9):
        d.append(pipa([di_perisai(x, 190), di_perisai(x, 201)], (3.6, .8), tua, 8))
    # kepala hewan kecil di puncak sudut
    for s in (-1, 1):
        d.append(elipsoid(di_perisai(s * 36, 227), (11, 9, 7), tua))
        d.append(elipsoid(di_perisai(s * 45, 227), (6, 6, 4), tua))
        for k in (-1, 1):
            d.append(elipsoid(di_perisai(s * 34 + k * 5, 234), (3, 3, 4), tua, 10, 8))
    return d


def buat_alas(kayu):
    profil = [(0, 0), (80, 0), (85, 5), (85, 31), (81, 37), (0, 37)]
    N = 72
    v, f = [], []
    for z_r in profil[1:-1]:
        r, z = z_r
        for i in range(N):
            a = 2 * math.pi * i / N
            v.append((r * math.cos(a), r * math.sin(a) - 8, z))
    for j in range(len(profil) - 3):
        a, b = j * N, (j + 1) * N
        f += [(a + i, a + (i + 1) % N, b + (i + 1) % N, b + i) for i in range(N)]
    f.append(tuple(range(N))[::-1])
    f.append(tuple(range(len(v) - N, len(v))))
    return objek("alas", v, f, kayu)


def buat_model():
    # kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
    for lama in list(bpy.context.scene.objects):
        if lama.type == 'MESH':
            bpy.data.objects.remove(lama, do_unlink=True)

    kayu = material("kayu_terang", gambar=tekstur_kayu("serat_terang", (190, 138, 70), (116, 72, 34)))
    tua = material("kayu_tua", gambar=tekstur_kayu("serat_tua", (150, 100, 52), (78, 46, 24)))
    putih = material("mata_putih", (214, 214, 206), kasar=.25)
    biru = material("mata_biru", (84, 140, 190), kasar=.2)
    hitam = material("gelap", (45, 26, 14))

    semua = [buat_badan(kayu), buat_alas(kayu)]
    semua += rincian(kayu, tua, putih, biru, hitam)
    semua += buat_perisai(tua)
    patung = gabung(semua, NAMA_FILE)
    patung.data.update()
    uv_kotak(patung)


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
