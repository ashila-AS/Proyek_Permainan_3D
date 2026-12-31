"""
Tempurung tengkorak (skullcap) Homo erectus, model ilustratif.
Jalankan di file Blender baru: Scripting > Open > Run Script.
"""
import os
import math
import bpy
import numpy as np

NAMA_FILE = "skullcap_homo_erectus"
PANJANG = 0.184        # panjang depan-belakang (meter), kira-kira ukuran asli

# profil dari depan (u=0) ke belakang (u=1), satuan relatif terhadap panjang
U     = [0,   .06, .14, .22, .35, .50, .65, .76, .86, .93, .98, 1]
LEBAR = [.30, .31, .265, .255, .30, .345, .37, .365, .31, .23, .12, .03]
TINGGI= [.11, .14, .135, .175, .27, .325, .31, .27, .235, .16, .08, .02]

NU, NV = 90, 96
verts, faces = [], []
for i in range(NU + 1):
    u = i / NU
    w, h = np.interp(u, U, LEBAR), np.interp(u, U, TINGGI)
    for j in range(NV + 1):
        a = math.pi * j / NV
        c, s = math.cos(a), math.sin(a)
        x = w * math.copysign(abs(c) ** .85, c)
        z = h * s ** .9
        z += .018 * math.exp(-(x / .045) ** 2) * math.sin(math.pi * u) ** 2   # lunas sagital
        z += .016 * math.exp(-((u - .85) / .035) ** 2) * s                    # torus oksipital
        z += .006 * math.sin(37 * x + 11 * u) * math.sin(53 * u + 17 * x) * s  # permukaan tidak rata
        z += (1 - s) ** 6 * (.011 * math.sin(29 * u + (3 if c > 0 else 0)) + .007 * math.sin(71 * u))  # tepi patahan
        verts.append(((x) * PANJANG, (u - .5) * PANJANG, z * PANJANG))
for i in range(NU):
    for j in range(NV):
        p = i * (NV + 1) + j
        faces.append((p, p + 1, p + NV + 2, p + NV + 1))
n_kubah = len(faces)

# tonjolan alis (torus supraorbital) yang tebal dan menyambung
N, M = 60, 20
awal = len(verts)
for i in range(N + 1):
    t = -1 + 2 * i / N
    x = .325 * t
    y = -.5 + .085 * t ** 4 - .02 * math.sin(math.pi * abs(t))
    z = .070 + .045 * math.sin(math.pi * abs(t)) - .02 * t ** 4
    r = .045 * (1 - .35 * t ** 6)
    if abs(t) > .93:
        r *= math.sqrt(max(0, 1 - ((abs(t) - .93) / .07) ** 2)) + .05
    for j in range(M):
        a = 2 * math.pi * j / M
        verts.append((x * PANJANG, (y + r * math.cos(a)) * PANJANG, (z + r * math.sin(a)) * PANJANG))
for i in range(N):
    for j in range(M):
        p, q = awal + i * M + j, awal + i * M + (j + 1) % M
        faces.append((p, p + M, q + M, q))

# dasar model diletakkan di Z = 0
dasar = min(v[2] for v in verts)
verts = [(x, y, z - dasar) for x, y, z in verts]

# ---------- objek Blender ----------
# kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
for lama in list(bpy.context.scene.objects):
    if lama.type == 'MESH':
        bpy.data.objects.remove(lama, do_unlink=True)

mesh = bpy.data.meshes.new(NAMA_FILE)
mesh.from_pydata(verts, [], faces)

# tekstur fosil: cokelat gelap berbercak
rng = np.random.default_rng(2)
S = 512
noise = np.zeros((S, S))
for petak, kuat in ((8, .5), (32, .3), (128, .2)):
    noise += kuat * np.kron(rng.random((petak, petak)), np.ones((S // petak, S // petak)))
rgba = np.ones((S, S, 4), np.float32)
gelap, terang = np.array([.17, .11, .07]), np.array([.48, .36, .23])
rgba[..., :3] = gelap + (terang - gelap) * noise[..., None]
img = bpy.data.images.new(NAMA_FILE + "_tekstur", S, S, alpha=True)
img.pixels.foreach_set(rgba.ravel())
img.pack()

mat = bpy.data.materials.new("Fosil")
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Roughness"].default_value = 0.6
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
mesh.materials.append(mat)

lapisan = mesh.uv_layers.new(name="UVMap")
for poli in mesh.polygons:
    poli.use_smooth = True
    for loop, vi in zip(poli.loop_indices, poli.vertices):
        x, y, z = verts[vi]
        lapisan.data[loop].uv = (.5 + x / PANJANG, .5 + (y + .4 * z) / (1.3 * PANJANG))
mesh.update()

obj = bpy.data.objects.new(NAMA_FILE, mesh)
bpy.context.collection.objects.link(obj)

tebal = obj.modifiers.new("Tebal_Tulang", "SOLIDIFY")
tebal.thickness = PANJANG * .04
tebal.offset = 0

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
