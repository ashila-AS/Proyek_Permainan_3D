import bpy
import os

# 1. Bersihkan scene supaya skrip bisa dijalankan ulang
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def balok(nama, ukuran, posisi):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posisi)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = ukuran
    bpy.ops.object.transform_apply(location=True, scale=True)
    return obj

# 2. Dimensi utama rak (lebar 1.2 m, dalam 0.4 m, tinggi 1.8 m)
lebar = 1.20
dalam = 0.40
tinggi = 1.80
tebal = 0.04

# 3. Sisi tegak kiri & kanan + panel belakang
balok("sisi_kiri",      (tebal, dalam, tinggi), (-(lebar - tebal) / 2, 0, tinggi / 2))
balok("sisi_kanan",     (tebal, dalam, tinggi), ( (lebar - tebal) / 2, 0, tinggi / 2))
balok("panel_belakang", (lebar, 0.02, tinggi),  (0, (dalam - 0.02) / 2, tinggi / 2))

# 4. Papan rak (4 tingkat: bawah, tengah 1, tengah 2, atas)
lebar_papan = lebar - (tebal * 2)
posisi_z_papan = [0.10, 0.65, 1.20, 1.76]

for idx, z in enumerate(posisi_z_papan, start=1):
    balok(f"papan_{idx}", (lebar_papan, dalam - 0.02, tebal), (0, -0.01, z))
    # Lis depan tipis warna emas pudar biar nyambung dengan palet museum
    balok(f"lis_papan_{idx}", (lebar_papan, 0.015, 0.025), (0, -dalam / 2, z))

# Lis mahkota atas sederhana
balok("lis_atas", (lebar + 0.06, dalam + 0.04, 0.05), (0, 0, tinggi + 0.025))

# Properti buku/kotak arsip sederhana di papan rak
# Papan 2 (z = 0.65 -> atas papan di 0.67)
balok("buku_1",        (0.06, 0.24, 0.28), (-0.42, -0.02, 0.81))
balok("buku_2",        (0.05, 0.22, 0.25), (-0.36, -0.02, 0.795))
balok("buku_3",        (0.07, 0.24, 0.30), (-0.29, -0.02, 0.82))
balok("kotak_arsip_1", (0.30, 0.26, 0.20), ( 0.30, -0.02, 0.77))

# Papan 3 (z = 1.20 -> atas papan di 1.22)
balok("kotak_arsip_2", (0.32, 0.26, 0.22), (-0.30, -0.02, 1.33))
balok("buku_4",        (0.24, 0.20, 0.06), ( 0.32, -0.02, 1.25))   # tidur
balok("buku_5",        (0.20, 0.18, 0.05), ( 0.32, -0.02, 1.305))  # tidur

# 5. Material sesuai palet GDD (biru malam, emas pudar, & krem gelap untuk buku/arsip)
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m

biru  = bahan("biru_malam", (0.10, 0.14, 0.22, 1))
emas  = bahan("emas_pudar", (0.72, 0.55, 0.22, 1))
arsip = bahan("krem_gelap", (0.45, 0.39, 0.30, 1))

for obj in bpy.data.objects:
    if obj.name.startswith("lis_"):
        obj.data.materials.append(emas)
    elif obj.name.startswith(("buku_", "kotak_arsip_")):
        obj.data.materials.append(arsip)
    else:
        obj.data.materials.append(biru)

# 6. Gabungkan semua bagian jadi satu objek bernama "rak"
acuan = bpy.data.objects["sisi_kiri"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = acuan
bpy.ops.object.join()
bpy.context.active_object.name = "rak"

# Origin tepat di tengah bawah (0, 0, 0)
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 7. Ekspor ke assets/Rainissa/glb/rak.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "rak.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: rak.glb diekspor ke", folder_glb)
