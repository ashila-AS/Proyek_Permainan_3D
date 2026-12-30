"""
Vas gerabah tinggi dengan hiasan segitiga di bahu.
Jalankan di file Blender baru: Scripting > Open > Run Script.
Tekstur dan motif digambar oleh kode, tanpa memuat file gambar.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "vas_gerabah"
TINGGI = 0.9          # meter
SEGMEN = 96

# profil diukur dari foto: (y_piksel, radius_piksel), dari bawah ke atas
PROFIL = [
    (933, 84), (924, 91), (890, 94), (840, 95), (800, 95), (750, 99), (700, 110),
    (600, 131), (500, 150), (400, 167), (320, 180), (270, 188), (230, 191),
    (200, 190), (180, 184), (160, 170), (145, 150), (136, 128), (128, 113),
    (115, 107), (80, 105), (62, 109), (52, 122), (46, 140), (38, 145), (30, 142),
    (26, 132),
]
DALAM = [(30, 114), (45, 100), (70, 93), (140, 95)]
Y_DASAR, Y_ATAS = 933.0, 26.0
R_MAKS = 191.0

# ------------------------------------------------------------------
# Tekstur tanah liat berbintik
# ------------------------------------------------------------------
LEBAR = 2 * math.pi * R_MAKS
S = 1.5
W, H = int(LEBAR * S), int((Y_DASAR - Y_ATAS) * S)
rng = np.random.default_rng(11)


def noise(skala):
    """Noise halus yang menyambung di jahitan kiri-kanan."""
    nx, ny = max(W // skala, 2), H // skala + 2
    g = rng.random((ny, nx))
    x = np.arange(W) * nx / W
    y = np.arange(H) * (ny - 1) / H
    xi, yi = x.astype(int), y.astype(int)
    fx, fy = x - xi, (y - yi)[:, None]
    a = g[yi][:, xi % nx] * (1 - fx) + g[yi][:, (xi + 1) % nx] * fx
    b = g[yi + 1][:, xi % nx] * (1 - fx) + g[yi + 1][:, (xi + 1) % nx] * fx
    return (a * (1 - fy) + b * fy).astype(np.float32)


def campur(warna, masker):
    m = np.clip(masker, 0, 1)[..., None]
    kanvas[:] = kanvas * (1 - m) + np.array(warna, np.float32) * m


kanvas = np.empty((H, W, 3), np.float32)
kanvas[:] = (132, 58, 24)
campur((165, 82, 32), (noise(120) - .42) * 2.2)     # awan warna terang
campur((100, 40, 22), (noise(70) - .5) * 2.0)       # awan warna gelap
campur((72, 30, 24), (noise(9) - .65) * 3.0)        # bintik besar
campur((55, 24, 22), (noise(4) - .74) * 3.0)        # bintik halus
campur((180, 98, 45), (noise(5) - .72) * 3.0)
y_foto = Y_ATAS + np.arange(H) / S
campur((152, 92, 58), ((y_foto - 840) / 110)[:, None] * np.ones((1, W)) * .8)  # kaki pudar


def segitiga(x, y, lebar, tinggi):
    """(x, y): pusat segitiga. x dalam satuan desain, y piksel foto."""
    for geser, k, warna in ((1.2, 1.25, (70, 30, 18)), (0, 1.0, (224, 212, 178))):
        px, py = x * S, (y + geser - Y_ATAS) * S
        w, t = lebar * k * S / 2, tinggi * k * S
        for iy in range(int(py - t / 2), int(py + t / 2) + 1):
            setengah = w * (iy - (py - t / 2)) / t
            kolom = np.arange(int(px - setengah), int(px + setengah) + 1) % W
            kanvas[iy, kolom] = warna


# barisan segitiga kecil mengelilingi leher
for i in range(96):
    segitiga((i + .5) * LEBAR / 96, 133, 8, 7)

# 4 kelompok segitiga yang mengerucut ke bawah
for k in range(4):
    tengah = LEBAR / 2 + k * LEBAR / 4
    for baris, jumlah in enumerate((7, 6, 5, 4, 3, 2, 1, 1)):
        y = 144 + baris * 12.6
        jarak = 17 if baris < 6 else 15
        for i in range(jumlah):
            segitiga(tengah + (i - (jumlah - 1) / 2) * jarak, y, 9, 10)

kanvas = np.clip(kanvas, 0, 255) / 255.0


# ------------------------------------------------------------------
# Model Blender
# ------------------------------------------------------------------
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

    m = bpy.data.materials.new("Gerabah")
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.28
    tex = m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    profil = PROFIL + DALAM
    skala = TINGGI / (Y_DASAR - Y_ATAS)
    verts, faces, uvs = [], [], []
    for y, r in profil:
        for i in range(SEGMEN):
            th = -math.pi + 2 * math.pi * i / SEGMEN
            verts.append((r * skala * math.sin(th), -r * skala * math.cos(th),
                          (Y_DASAR - y) * skala))
    for j in range(len(profil) - 1):
        for i in range(SEGMEN):
            n = (i + 1) % SEGMEN
            a, b = j * SEGMEN, (j + 1) * SEGMEN
            faces.append((a + i, a + n, b + n, b + i))
            v0 = (Y_DASAR - profil[j][0]) / (Y_DASAR - Y_ATAS)
            v1 = (Y_DASAR - profil[j + 1][0]) / (Y_DASAR - Y_ATAS)
            u0, u1 = i / SEGMEN, (i + 1) / SEGMEN
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    akhir = len(verts) - SEGMEN
    faces.append(tuple(range(SEGMEN))[::-1])           # alas
    faces.append(tuple(range(akhir, akhir + SEGMEN)))  # dasar bagian dalam
    uvs += [[(.5, .03)] * SEGMEN] * 2

    mesh = bpy.data.meshes.new(NAMA_FILE)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(m)
    lapisan = mesh.uv_layers.new(name="UVMap")
    for poli, uv in zip(mesh.polygons, uvs):
        poli.use_smooth = len(poli.vertices) == 4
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
