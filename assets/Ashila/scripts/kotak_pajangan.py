"""
Kotak pajangan kaca untuk ditaruh di atas pedestal.
Lebar dan dalamnya sama dengan pedestal (0.58 x 0.58 m).
Jalankan di file Blender baru: Scripting > Open > Run Script.
"""
import os
import bpy

NAMA_FILE = "kotak_pajangan"
LEBAR = DALAM = 0.58    # sama dengan pedestal
TINGGI = 0.75           # tinggi total kotak
TINGGI_DASAR = 0.04     # papan dasar putih
TEBAL_KACA = 0.006
TEBAL_TEPI = 0.007

# alas penonjol di dalam kaca: (lebar, tinggi)
ALAS_BAWAH = (0.40, 0.09)
ALAS_ATAS = (0.30, 0.04)

# kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
for lama in list(bpy.context.scene.objects):
    if lama.type == 'MESH':
        bpy.data.objects.remove(lama, do_unlink=True)


def buat_material(nama, warna, kasar, logam=0.0, alpha=1.0):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*warna, 1)
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Metallic"].default_value = logam
    bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = (*warna, alpha)
    if alpha < 1:
        if hasattr(mat, "surface_render_method"):   # Blender 4.2 ke atas
            mat.surface_render_method = 'BLENDED'
        else:
            mat.blend_method = 'BLEND'
    return mat


def buat_balok(nama, ukuran, posisi, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posisi)
    obj = bpy.context.object
    obj.name = nama
    obj.scale = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        tepi = obj.modifiers.new("Tepi_Halus", "BEVEL")
        tepi.width = bevel
        tepi.segments = 2
    return obj


putih = buat_material("Putih_Alas", (0.8, 0.79, 0.77), 0.6)
kaca = buat_material("Kaca_Bening", (0.75, 0.90, 0.92), 0.05, alpha=0.12)
tepi_kaca = buat_material("Tepi_Kaca", (0.55, 0.78, 0.76), 0.1, alpha=0.55)
logam = buat_material("Rangka_Logam", (0.45, 0.46, 0.47), 0.3, logam=1.0)
hitam = buat_material("Label_Hitam", (0.02, 0.02, 0.02), 0.5)

# ---------- Papan dasar ----------
buat_balok("Papan_Dasar", (LEBAR, DALAM, TINGGI_DASAR),
           (0, 0, TINGGI_DASAR / 2), putih, bevel=0.004)

# ---------- Alas penonjol (tempat artefak) ----------
z = TINGGI_DASAR
for nama, (lebar, tinggi) in (("Alas_Bawah", ALAS_BAWAH), ("Alas_Atas", ALAS_ATAS)):
    buat_balok(nama, (lebar, lebar, tinggi), (0, 0, z + tinggi / 2), putih, bevel=0.004)
    z += tinggi
TINGGI_TARUH = z   # artefak diletakkan di ketinggian ini

# label kecil di sisi depan alas bawah
buat_balok("Label", (0.12, 0.003, 0.03),
           (0.09, -ALAS_BAWAH[0] / 2 - 0.0015, TINGGI_DASAR + ALAS_BAWAH[1] / 2), hitam)

# ---------- Dinding dan tutup kaca ----------
tinggi_dinding = TINGGI - TINGGI_DASAR - TEBAL_KACA
z_dinding = TINGGI_DASAR + tinggi_dinding / 2
sisi_x = LEBAR / 2 - TEBAL_KACA / 2
sisi_y = DALAM / 2 - TEBAL_KACA / 2

for nama, y in (("Kaca_Depan", -sisi_y), ("Kaca_Belakang", sisi_y)):
    buat_balok(nama, (LEBAR, TEBAL_KACA, tinggi_dinding), (0, y, z_dinding), kaca)
for nama, x in (("Kaca_Kiri", -sisi_x), ("Kaca_Kanan", sisi_x)):
    buat_balok(nama, (TEBAL_KACA, DALAM - 2 * TEBAL_KACA, tinggi_dinding),
               (x, 0, z_dinding), kaca)
buat_balok("Kaca_Atas", (LEBAR, DALAM, TEBAL_KACA),
           (0, 0, TINGGI - TEBAL_KACA / 2), kaca)

# ---------- Garis tepi supaya bentuk kacanya kelihatan ----------
tx = LEBAR / 2 - TEBAL_TEPI / 2 + 0.001
ty = DALAM / 2 - TEBAL_TEPI / 2 + 0.001
for x in (-tx, tx):
    for y in (-ty, ty):
        buat_balok("Tepi_Tegak", (TEBAL_TEPI, TEBAL_TEPI, tinggi_dinding),
                   (x, y, z_dinding), tepi_kaca)

# rangka logam tipis di keliling atas
z_atas = TINGGI - TEBAL_TEPI / 2 + 0.001
for y in (-ty, ty):
    buat_balok("Rangka_Atas", (LEBAR + 0.002, TEBAL_TEPI, TEBAL_TEPI), (0, y, z_atas), logam)
for x in (-tx, tx):
    buat_balok("Rangka_Atas", (TEBAL_TEPI, DALAM - 2 * TEBAL_TEPI, TEBAL_TEPI),
               (x, 0, z_atas), logam)

print("Tinggi tempat artefak:", TINGGI_TARUH, "m dari dasar kotak")

if bpy.context.screen:
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'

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
