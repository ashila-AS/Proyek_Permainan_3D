"""
Fragmen rahang bawah (mandibula) Homo erectus, model ilustratif dari foto.
Jalankan di file Blender baru: Scripting > Open > Run Script.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "rahang_homo_erectus"
PANJANG = 0.11              # panjang fragmen (meter), perkiraan
S = PANJANG / 530           # ukuran memakai piksel foto

verts, faces, warna_uv = [], [], []
rng = np.random.default_rng(4)


def kasar(x, y, z):
    """Permukaan tidak rata, dalam piksel."""
    return (2.6 * math.sin(.09 * x + .05 * z) * math.sin(.07 * z - .06 * y)
            + 1.5 * math.sin(.23 * x + .17 * y) * math.sin(.19 * z))


def kisi(titik, nu, nv, jenis):
    a = len(verts)
    for x, py, d in titik:
        k = kasar(x, d, py)
        verts.append(((x - 292 + k * .5) * S, -(d + k) * S, (360 - py - k * .5) * S))
        warna_uv.append((x / 600, 1 - py / 402, jenis))
    for i in range(nu):
        for j in range(nv):
            p, q = a + i * (nv + 1) + j, a + i * (nv + 1) + (j + 1)
            faces.append((p, q, q + nv + 1, p + nv + 1))


# ---------- badan rahang ----------
X    = [28,  40, 60, 95, 135, 200, 280, 370, 420, 470, 525, 545, 556]
ATAS = [150, 105, 86, 80, 95,  132, 152, 170, 162, 172, 170, 205, 245]
BAWAH= [205, 260, 292, 298, 302, 315, 342, 357, 346, 318, 285, 275, 262]
TEBAL= [8,   32, 50, 58, 58,  60,  58,  55,  52,  46,  38,  28,  6]
SOKET = [(435, 195, 22, 30), (490, 207, 23, 32), (532, 212, 14, 30)]

NU, NV = 200, 96
titik = []
for x in np.linspace(28, 556, NU + 1):
    atas, bawah, t = (float(np.interp(x, X, v)) for v in (ATAS, BAWAH, TEBAL))
    for j in range(NV + 1):
        a = 2 * math.pi * j / NV
        c, s = math.cos(a), math.sin(a)
        py = (atas + bawah) / 2 - (bawah - atas) / 2 * math.copysign(abs(c) ** .7, c)
        d = t * math.copysign(abs(s) ** .7, s)
        if d > 0:
            def bukit(cx, cy, rx, ry):
                return math.exp(-(((x - cx) / rx) ** 4 + ((py - cy) / ry) ** 4))
            d += 24 * bukit(100, 228, 42, 40) - 14 * bukit(103, 232, 16, 14)  # tonjolan kiri
            d += 7 * math.exp(-((py - 300 + .06 * x) / 22) ** 2)              # gurat bawah
            for sx, sy, rx, ry in SOKET:                                      # rongga gigi
                d -= .75 * t * bukit(sx, sy, rx, ry)
        titik.append((float(x), py, d))
kisi(titik, NU, NV, 0)


# ---------- gigi ----------
def gigi(cx, cy, rx, ry, rd, miring):
    titik, m, n = [], 40, 56
    for i in range(m + 1):
        t = math.pi * i / m
        st, ct = math.sin(t), math.cos(t)
        for j in range(n + 1):
            u = 2 * math.pi * j / n
            cu, su = math.cos(u), math.sin(u)
            dx = rx * math.copysign(abs(st * cu) ** .7, cu)
            naik = ry * math.copysign(abs(ct) ** .6, ct)
            d = rd * math.copysign(abs(st * su) ** .7, su)
            leher = 1 - .09 * math.exp(-((naik / ry + .35) / .2) ** 2)
            if ct > 0:                       # alur dan tonjolan kunyah
                naik -= 4 * math.exp(-(dx / 7) ** 2) * ct + 3 * math.exp(-(d / 7) ** 2) * ct
            titik.append((cx + dx * leher, cy - naik + miring * dx / rx, 8 + d * leher))
    kisi(titik, m, n, 1)


gigi(175, 98, 45, 38, 40, 6)
gigi(242, 115, 47, 39, 42, 5)
gigi(322, 128, 44, 40, 40, 3)
gigi(394, 135, 32, 42, 34, 2)

# ---------- tekstur fosil ----------
W, H = 600, 402
yy, xx = np.mgrid[0:H, 0:W]


def bising(petak):
    kecil = rng.random((H // petak + 2, W // petak + 2))
    fx, fy = xx / petak, yy / petak
    i, j = fy.astype(int), fx.astype(int)
    a, b = fy - i, fx - j
    return (kecil[i, j] * (1 - a) * (1 - b) + kecil[i + 1, j] * a * (1 - b)
            + kecil[i, j + 1] * (1 - a) * b + kecil[i + 1, j + 1] * a * b)


def campur(dasar, warna, topeng):
    topeng = np.clip(topeng, 0, 1)[..., None]
    return dasar * (1 - topeng) + np.array(warna) / 255 * topeng


def bercak(cx, cy, rx, ry):
    return np.exp(-(((xx - cx) / rx) ** 4 + ((yy - cy) / ry) ** 4))


halus, sedang, besar = bising(4), bising(16), bising(60)
kanvas = np.zeros((H, W, 3)) + np.array([156, 128, 94]) / 255
kanvas = campur(kanvas, (92, 78, 62), (besar - .4) * 2.2)
kanvas = campur(kanvas, (198, 168, 128), (sedang - .55) * 2.5)
kanvas = campur(kanvas, (60, 44, 30), (halus - .72) * 3)
kanvas = campur(kanvas, (105, 112, 114), bercak(390, 205, 70, 30) * sedang * 1.5)
kanvas = campur(kanvas, (66, 50, 36), bercak(105, 265, 70, 40) * .7)
for sx, sy, rx, ry in SOKET:
    kanvas = campur(kanvas, (34, 28, 26), bercak(sx, sy, rx, ry))
    kanvas = campur(kanvas, (120, 130, 140), bercak(sx + 4, sy + 6, rx * .35, ry * .5) * .8)

email = campur(kanvas, (176, 134, 90), np.full((H, W), .6))
email = campur(email, (224, 196, 158), (sedang - .5) * 2.5)
for cx, cy in ((172, 80), (250, 98), (318, 122), (392, 122)):
    email = campur(email, (52, 44, 40), bercak(cx, cy, 2.5, 12) * .6)

# ---------- objek Blender ----------
# kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
for lama in list(bpy.context.scene.objects):
    if lama.type == 'MESH':
        bpy.data.objects.remove(lama, do_unlink=True)

mesh = bpy.data.meshes.new(NAMA_FILE)
mesh.from_pydata(verts, [], faces)

for nama, gambar, licin in (("Tulang", kanvas, .5), ("Email_Gigi", email, .3)):
    img = bpy.data.images.new(nama, W, H, alpha=True)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = gambar[::-1]
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = licin
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat)

lapisan = mesh.uv_layers.new(name="UVMap")
for poli, f in zip(mesh.polygons, faces):
    poli.material_index = warna_uv[f[0]][2]
    poli.use_smooth = True
    for loop, vi in zip(poli.loop_indices, poli.vertices):
        lapisan.data[loop].uv = warna_uv[vi][:2]
mesh.update()

obj = bpy.data.objects.new(NAMA_FILE, mesh)
bpy.context.collection.objects.link(obj)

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
