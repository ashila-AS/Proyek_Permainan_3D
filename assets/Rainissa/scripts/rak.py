import bpy
import os

# 1. Bersihkan scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# 2. Helper pembuat kotak
def buat_kotak(nama, ukuran, lokasi, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=lokasi)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = ukuran
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj

# 3. Helper material
def buat_material(nama, warna, roughness=0.5):
    mat = bpy.data.materials.new(name=nama)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

mat_gelap = buat_material("mat_kabinet_gelap", (0.014, 0.032, 0.063, 1.0), roughness=0.65)
mat_belakang = buat_material("mat_panel_belakang", (0.332, 0.262, 0.147, 1.0), roughness=0.90)
mat_krem = buat_material("mat_display_krem", (0.380, 0.305, 0.180, 1.0), roughness=0.85)

# 4. Dimensi modul (dalam meter)
LEBAR = 2.00
DALAM = 0.75
TINGGI_TOTAL = 3.20

TINGGI_KICK = 0.08
TINGGI_BASE = 0.77   # sebelumnya 0.57
TEBAL_ALAS = 0.05    # Permukaan atas alas pajang = 0.70
TINGGI_ATAS = 0.35   # Lis gelap atas (2.85 -> 3.20)
TEBAL_BACK = 0.04

Z_ALAS_TOP = TINGGI_KICK + TINGGI_BASE + TEBAL_ALAS          # 0.70
Z_ATAS_BOT = TINGGI_TOTAL - TINGGI_ATAS                      # 2.85
TINGGI_RUANG = Z_ATAS_BOT - Z_ALAS_TOP                       # 2.15

bagian = []

# Toe-kick (kaki gelap agak mundur)
bagian.append(buat_kotak(
    "toe_kick",
    (LEBAR, DALAM - 0.06, TINGGI_KICK),
    (0.0, 0.03, TINGGI_KICK / 2.0),
    mat_gelap,
))

# Kabinet bawah gelap
bagian.append(buat_kotak(
    "kabinet_bawah",
    (LEBAR, DALAM, TINGGI_BASE),
    (0.0, 0.0, TINGGI_KICK + TINGGI_BASE / 2.0),
    mat_gelap,
))

# Alas pajang krem datar (tempat taruh pedestal & artefak)
bagian.append(buat_kotak(
    "alas_krem",
    (LEBAR, DALAM, TEBAL_ALAS),
    (0.0, 0.0, TINGGI_KICK + TINGGI_BASE + TEBAL_ALAS / 2.0),
    mat_krem,
))

# Dinding belakang dalam etalase
bagian.append(buat_kotak(
    "panel_belakang",
    (LEBAR, TEBAL_BACK, TINGGI_RUANG),
    (0.0, (DALAM / 2.0) - (TEBAL_BACK / 2.0), Z_ALAS_TOP + TINGGI_RUANG / 2.0),
    mat_belakang,
))

# Lis atas gelap (fascia/canopy)
lis_atas = buat_kotak(
    "lis_atas",
    (LEBAR, DALAM, TINGGI_ATAS),
    (0.0, 0.0, Z_ATAS_BOT + TINGGI_ATAS / 2.0),
    mat_gelap,
)

# Terapkan material krem (mat_krem) pada sisi bawah lis_atas
lis_atas.data.materials.append(mat_belakang)
for poly in lis_atas.data.polygons:
    if poly.normal.z < -0.9:   # face yang menghadap lurus ke bawah (-Z Blender)
        poly.material_index = 1

bagian.append(lis_atas)

# 5. Gabungkan semua bagian jadi satu objek "rak"
bpy.ops.object.select_all(action='DESELECT')
for obj in bagian:
    obj.select_set(True)
bpy.context.view_layer.objects.active = bagian[0]
bpy.ops.object.join()
bpy.context.active_object.name = "rak"

# Origin tepat di tengah bawah (0, 0, 0)
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 6. Ekspor ke assets/Rainissa/glb/rak.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "rak.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: rak.glb diekspor ke", folder_glb)
