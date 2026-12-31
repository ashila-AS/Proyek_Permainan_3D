import bpy
import math
import random
import os

# 1. Bersihkan scene supaya skrip bisa dijalankan ulang
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def balok(nama, ukuran, posisi, rotasi=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posisi, rotation=rotasi)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = ukuran
    bpy.ops.object.transform_apply(location=True, scale=True)
    return obj

def silinder(nama, radius, tebal, posisi, rotasi=(0, 0, 0), segmen=16):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=segmen, radius=radius, depth=tebal, location=posisi, rotation=rotasi
    )
    obj = bpy.context.active_object
    obj.name = nama
    bpy.ops.object.transform_apply(location=True, scale=True)
    return obj

# 2. Ukuran dasar rangka rak (diperlebar ke 2.80 m)
lebar = 2.80
tinggi = 1.90
dalam = 0.28

# 3. Alas bawah, papan belakang (backdrop), dan bingkai
balok("rangka_alas",  (lebar, dalam + 0.06, 0.28), (0.0, 0.0, 0.14))
balok("backdrop_rak", (lebar - 0.12, 0.04, tinggi - 0.34), (0.0, -0.10, 0.28 + (tinggi - 0.34) / 2))
balok("rangka_kiri",  (0.06, dalam, tinggi - 0.28), (-lebar / 2 + 0.03, 0.0, 0.28 + (tinggi - 0.28) / 2))
balok("rangka_kanan", (0.06, dalam, tinggi - 0.28), ( lebar / 2 - 0.03, 0.0, 0.28 + (tinggi - 0.28) / 2))
balok("rangka_atas",  (lebar + 0.04, dalam + 0.04, 0.08), (0.0, 0.0, tinggi - 0.04))

# 4. Susunan 12 surat kuno, plakat keterangan, dan segel lilin
y_tempel = -0.074
rng = random.Random(42)

daftar_surat = [
    # Baris atas (x, z, lebar_surat, tinggi_surat, ada_segel, posisi_plakat)
    (-1.02, 1.48, 0.24, 0.30, False, "bawah"),
    (-0.48, 1.45, 0.28, 0.24, True,  "kanan"),
    ( 0.22, 1.50, 0.26, 0.30, False, "bawah"),
    ( 0.85, 1.46, 0.28, 0.26, True,  "kanan"),

    # Baris tengah
    (-0.98, 1.02, 0.26, 0.32, True,  "kanan"),
    (-0.22, 1.00, 0.25, 0.30, False, "bawah"),
    ( 0.38, 1.04, 0.24, 0.26, False, "bawah"),
    ( 0.96, 1.02, 0.26, 0.30, False, "bawah"),

    # Baris bawah
    (-0.96, 0.56, 0.26, 0.28, False, "kanan"),
    (-0.28, 0.58, 0.30, 0.24, True,  "kiri"),
    ( 0.35, 0.56, 0.26, 0.30, False, "kanan"),
    ( 0.98, 0.58, 0.24, 0.26, True,  "bawah"),
]

for i, (sx, sz, w, h, ada_segel, pos_plakat) in enumerate(daftar_surat, start=1):
    rot_y = math.radians(rng.uniform(-2.5, 2.5))
    balok(f"surat_{i:02d}", (w, 0.004, h), (sx, y_tempel, sz), (0, rot_y, 0))

    pw, ph = 0.20, 0.09
    if pos_plakat == "bawah":
        px, pz = sx, sz - h / 2 - ph / 2 - 0.025
    elif pos_plakat == "kanan":
        px, pz = sx + w / 2 + pw / 2 + 0.025, sz - 0.04
    else:
        px, pz = sx - w / 2 - pw / 2 - 0.025, sz - 0.04
    balok(f"plakat_{i:02d}", (pw, 0.004, ph), (px, y_tempel, pz))

    if ada_segel:
        silinder(f"segel_{i:02d}", 0.018, 0.006, (sx, y_tempel + 0.005, sz - h * 0.18), (math.radians(90), 0, 0))

# 5. Material: rangka kayu, backdrop, kertas tua, plakat, segel merah
def bahan(nama, warna, roughness=0.7):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = roughness
    return m

rangka   = bahan("rangka_rak", (0.36, 0.24, 0.13, 1), 0.72)
backdrop = bahan("backdrop_rak", (0.64, 0.55, 0.41, 1), 0.82)
kertas   = bahan("kertas_tua", (0.86, 0.78, 0.62, 1), 0.90)
plakat   = bahan("plakat_info", (0.93, 0.92, 0.88, 1), 0.85)
segel    = bahan("segel_merah", (0.48, 0.07, 0.07, 1), 0.35)

for obj in bpy.data.objects:
    if obj.name.startswith("surat_"):
        obj.data.materials.append(kertas)
    elif obj.name.startswith("plakat_"):
        obj.data.materials.append(plakat)
    elif obj.name.startswith("segel_"):
        obj.data.materials.append(segel)
    elif obj.name.startswith("backdrop_"):
        obj.data.materials.append(backdrop)
    else:
        obj.data.materials.append(rangka)

# 6. Gabungkan semua jadi satu objek "rak_surat" dengan origin di (0, 0, 0)
induk = bpy.data.objects["rangka_alas"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "rak_surat"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 7. Ekspor ke assets/Rainissa/glb/rak_surat.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "rak_surat.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: rak_surat.glb diekspor ke", folder_glb)
