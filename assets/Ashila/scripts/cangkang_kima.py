"""
Artefak 3D: cangkang kima raksasa (Tridacna gigas).
Bentuk dan warna seluruhnya dibuat oleh kode (tidak memuat foto apa pun).
Jalankan di Blender: tab Scripting > Run Script.
PERHATIAN: semua objek di scene akan dihapus, jadi pakai file Blender baru.
"""
import os

import bmesh
import bpy
import numpy as np

# ============================================================
# UKURAN DAN DETAIL
# ============================================================
LEBAR = 1.30        # lebar cangkang (meter)
NU, NV = 200, 110   # kehalusan mesh (turunkan kalau game terasa berat)
RES_TEX = 1024      # resolusi tekstur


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
# NOISE 3D
# ============================================================
def noise3(p, skala, seed):
    """Value noise halus di ruang 3D, hasil -1..1. p berbentuk (..., 3)."""
    q = p / skala
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def acak(dx, dy, dz):
        h = ((i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263
             + (i[..., 2] + dz) * 1440662683 + seed * 1013904223)
        h = ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF
        h = h ^ (h >> 16)
        return (h % 100003) / 50001.0 - 1.0

    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    bawah = ((acak(0, 0, 0) * (1 - fx) + acak(1, 0, 0) * fx) * (1 - fy)
             + (acak(0, 1, 0) * (1 - fx) + acak(1, 1, 0) * fx) * fy)
    atas = ((acak(0, 0, 1) * (1 - fx) + acak(1, 0, 1) * fx) * (1 - fy)
            + (acak(0, 1, 1) * (1 - fx) + acak(1, 1, 1) * fx) * fy)
    return bawah * (1 - fz) + atas * fz


# ============================================================
# BENTUK CANGKANG
# ============================================================
u1 = np.linspace(-0.98, 0.98, NU)          # kiri -> kanan
t1 = np.linspace(0.0, 1.0, NV)             # koordinat tekstur arah depan-belakang
# engsel (belakang) -> bibir (depan), dirapatkan di kedua ujung karena curam
v1 = (1 - np.cos(np.pi * t1)) / 2
U, V = np.meshgrid(u1, v1)

# Gelombang lipatan: dipakai bibir atas dan bawah supaya saling mengunci
fase = 2 * np.pi * 1.85 * U + 0.55
GELOMBANG = np.sin(fase) + 0.12 * np.sin(3 * fase)

ujung = np.clip(1 - U ** 2, 0, 1)
x = U * LEBAR / 2
y_belakang = 0.34 * ujung ** 0.75
y_depan = -0.40 * ujung ** 0.55
y = y_belakang + (y_depan - y_belakang) * V
# Bibir ikut maju mundur mengikuti lipatan
y = y - 0.045 * GELOMBANG * ujung ** 0.5 * V ** 3

kubah = ujung ** 0.55
profil = np.clip(1 - (2 * V - 1) ** 2, 0, 1) ** 0.6
z_bibir = 0.095 * GELOMBANG * ujung ** 0.35 * V ** 2.2
celah = 0.085 * ujung ** 0.8 * V ** 1.5
tebal = 0.050 * ujung ** 0.4 + 0.006


def buat_keping(arah):
    """arah = +1 keping atas, -1 keping bawah. Hasil: (dalam, luar)."""
    tinggi = 0.34 if arah > 0 else 0.29
    rusuk = 1 + 0.26 * GELOMBANG * V ** 0.6
    badan = tinggi * kubah * profil * rusuk

    z_dalam = z_bibir + arah * (celah / 2 + badan * 0.82)
    dalam = np.stack([x, y, z_dalam], axis=-1)
    luar = dalam.copy()
    luar[..., 2] += arah * (tebal + badan * 0.18)

    # Arah normal permukaan luar, untuk benjolan dan garis tumbuh
    normal = np.cross(np.gradient(luar, axis=1), np.gradient(luar, axis=0))
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9
    normal *= np.where(normal[..., 2:3] * arah < 0, -1, 1)

    seed = 10 if arah > 0 else 40
    # Garis tumbuh bertingkat, makin jelas di dekat bibir
    lapis = (V * 14 + noise3(luar, 0.12, seed) * 0.8) % 1.0
    garis = (lapis ** 2 - 0.35) * 0.014 * np.clip(V * 1.6 - 0.35, 0, 1)
    # Permukaan kasar: benjolan besar, kecil, dan lubang keropos
    kasar = (noise3(luar, 0.11, seed + 1) * 0.020
             + noise3(luar, 0.045, seed + 2) * 0.008
             + noise3(luar, 0.022, seed + 3) * 0.002)
    lubang = np.clip(noise3(luar, 0.025, seed + 4) - 0.40, 0, 1) * 0.022
    geser = (garis + kasar - lubang) * np.clip(ujung * 3, 0, 1)
    # Sambungan di bibir tetap rapi
    geser *= np.clip((1 - V) * 12 + 0.35, 0, 1)
    luar = luar + normal * geser[..., None]
    return dalam, luar


# ============================================================
# TEKSTUR
# ============================================================
def perbesar(grid, res):
    """Interpolasi grid (NV, NU, C) menjadi (res, res, C)."""
    iy = np.linspace(0, grid.shape[0] - 1, res)
    ix = np.linspace(0, grid.shape[1] - 1, res)
    y0 = np.minimum(iy.astype(int), grid.shape[0] - 2)
    x0 = np.minimum(ix.astype(int), grid.shape[1] - 2)
    ty = (iy - y0)[:, None, None]
    tx = (ix - x0)[None, :, None]
    a = grid[np.ix_(y0, x0)]
    b = grid[np.ix_(y0, x0 + 1)]
    c = grid[np.ix_(y0 + 1, x0)]
    d = grid[np.ix_(y0 + 1, x0 + 1)]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def campur(dasar, warna, alpha):
    return dasar + (np.array(warna) - dasar) * alpha[..., None]


def tekstur_luar(luar, arah):
    p = perbesar(luar, RES_TEX)
    v = perbesar(V[..., None], RES_TEX)[..., 0]
    seed = 70 if arah > 0 else 90

    warna = np.zeros((RES_TEX, RES_TEX, 3))
    warna += (186, 182, 176) if arah > 0 else (142, 137, 128)
    warna += (noise3(p, 0.16, seed) * 20 + noise3(p, 0.05, seed + 1) * 16)[..., None]

    # Bercak putih kapur, abu gelap, dan krem
    halus = noise3(p, 0.035, seed + 2) * 0.35
    warna = campur(warna, (228, 226, 220),
                   np.clip((noise3(p, 0.09, seed + 3) + halus - 0.1) * 2.2, 0, 0.85))
    warna = campur(warna, (98, 93, 86),
                   np.clip((noise3(p, 0.13, seed + 4) + halus - 0.15) * 2.6, 0, 0.80))
    warna = campur(warna, (170, 154, 130),
                   np.clip(noise3(p, 0.20, seed + 5) * 1.2 - 0.3, 0, 0.45))

    # Garis tumbuh sejajar bibir
    lapis = v * 22 + noise3(p, 0.08, seed + 6) * 1.6 + noise3(p, 0.02, seed + 10) * 0.6
    putus = np.clip(noise3(p, 0.07, seed + 11) * 1.5 + 0.6, 0, 1)
    depan = np.clip(v * 2 - 0.55, 0, 1)
    warna = campur(warna, (84, 79, 72), np.clip(np.sin(lapis * 6.283) - 0.35, 0, 1) * depan * putus)
    warna = campur(warna, (228, 225, 218), np.clip(-np.sin(lapis * 6.283) - 0.5, 0, 1) * depan * putus)

    # Lubang-lubang kecil gelap, berkelompok
    kelompok = np.clip(noise3(p, 0.14, seed + 7) * 1.6 + 0.35, 0, 1)
    pori = np.clip((noise3(p, 0.011, seed + 8) - 0.42) * 5, 0, 1)
    warna = campur(warna, (52, 47, 41), pori * kelompok)

    butir = noise3(p, 0.006, seed + 9) * 14
    return np.clip(warna + butir[..., None], 0, 255) / 255.0


def tekstur_dalam(dalam):
    p = perbesar(dalam, RES_TEX)
    v = perbesar(V[..., None], RES_TEX)[..., 0]
    warna = np.zeros((RES_TEX, RES_TEX, 3)) + (214, 205, 194)
    warna += (noise3(p, 0.10, 120) * 10 + noise3(p, 0.02, 121) * 5)[..., None]
    # Bagian dalam dekat engsel teduh
    warna *= (0.12 + 0.88 * np.clip(v * 2.2 - 1.15, 0, 1))[..., None]
    return np.clip(warna, 0, 255) / 255.0


# ============================================================
# MATERIAL DAN MESH
# ============================================================
def buat_material(nama, piksel, kasar):
    res = piksel.shape[0]
    rgba = np.ones((res, res, 4), dtype=np.float32)
    rgba[..., :3] = piksel
    img = bpy.data.images.new("T_" + nama, res, res, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()

    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Roughness"].default_value = kasar
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = 'EXTEND'
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.nodes.active = tex
    return mat


def tekstur_bibir():
    """Lapisan-lapisan tipis pada penampang tebal bibir cangkang."""
    v, u = np.mgrid[0:RES_TEX, 0:RES_TEX] / (RES_TEX - 1)
    p = np.stack([u * 5.0, v * 0.3, u * 0], axis=-1)
    lapis = v * 4.5 + noise3(p, 0.20, 130) * 0.7 + noise3(p, 0.06, 131) * 0.25
    warna = np.zeros((RES_TEX, RES_TEX, 3)) + (170, 165, 155)
    warna += (noise3(p, 0.30, 132) * 22 + noise3(p, 0.03, 133) * 14)[..., None]
    warna = campur(warna, (86, 80, 72), np.clip(np.sin(lapis * 6.283) * 1.6 - 0.6, 0, 1) * 0.8)
    warna = campur(warna, (226, 222, 213), np.clip(-np.sin(lapis * 6.283) * 1.6 - 0.6, 0, 1))
    return np.clip(warna, 0, 255) / 255.0


def buat_objek(nama, dalam, luar, mat_luar, mat_dalam, mat_bibir):
    """Gabungkan permukaan luar, dalam, dan semua tepinya jadi satu benda tertutup."""
    n = NU * NV
    verts = np.concatenate([luar.reshape(-1, 3), dalam.reshape(-1, 3)])
    T = np.repeat(t1[:, None], NU, axis=1)
    uv_grid = np.stack([(U + 0.98) / 1.96, T], axis=-1).reshape(-1, 2)

    faces, info = [], []   # info: (indeks material, uv per sudut)

    def tambah(sudut, indeks_mat):
        faces.append(sudut)
        info.append((indeks_mat, [uv_grid[s % n] for s in sudut]))

    for j in range(NV - 1):
        for i in range(NU - 1):
            a = j * NU + i
            quad = [a, a + 1, a + NU + 1, a + NU]
            tambah(quad, 0)
            tambah([q + n for q in reversed(quad)], 1)

    # Tepi keliling: engsel, sisi kanan, bibir, sisi kiri
    keliling = ([i for i in range(NU)]
                + [j * NU + NU - 1 for j in range(1, NV)]
                + [(NV - 1) * NU + i for i in range(NU - 2, -1, -1)]
                + [j * NU for j in range(NV - 2, 0, -1)])
    jumlah = len(keliling)
    for k, a in enumerate(keliling):
        b = keliling[(k + 1) % jumlah]
        u_a, u_b = k / jumlah, (k + 1) / jumlah
        faces.append([b, a, a + n, b + n])
        # v = 1 di sisi luar, v = 0 di sisi dalam
        info.append((2, [(u_b, 1), (u_a, 1), (u_a, 0), (u_b, 0)]))

    mesh = bpy.data.meshes.new(nama)
    mesh.from_pydata(verts.tolist(), [], faces)
    mesh.materials.append(mat_luar)
    mesh.materials.append(mat_dalam)
    mesh.materials.append(mat_bibir)
    uv = mesh.uv_layers.new(name="UVMap")
    for poly, (indeks_mat, uvs) in zip(mesh.polygons, info):
        poly.material_index = indeks_mat
        poly.use_smooth = True
        for loop, koordinat in zip(poly.loop_indices, uvs):
            uv.data[loop].uv = koordinat

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


objek = []
m_bibir = buat_material("M_Bibir", tekstur_bibir(), 0.75)
for nama_keping, arah in (("Keping_Atas", 1), ("Keping_Bawah", -1)):
    dalam, luar = buat_keping(arah)
    m_luar = buat_material("M_Luar_" + nama_keping, tekstur_luar(luar, arah), 0.85)
    m_dalam = buat_material("M_Dalam_" + nama_keping, tekstur_dalam(dalam), 0.4)
    objek.append(buat_objek(nama_keping, dalam, luar, m_luar, m_dalam, m_bibir))

# Taruh bagian paling bawah tepat di lantai (z = 0) supaya mudah dipajang
paling_bawah = min(v.co.z for o in objek for v in o.data.vertices)
for o in objek:
    for v in o.data.vertices:
        v.co.z -= paling_bawah
    o.data.update()

if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'


# ============================================================
# Ekspor ke GLB
# ============================================================
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
nama = "cangkang_kima_3d"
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
