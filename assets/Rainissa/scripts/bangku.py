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

# 2. Dimensi utama bangku (panjang 1.6 m, lebar 0.5 m, tinggi 0.46 m)
panjang = 1.60
lebar   = 0.50
tinggi_kaki = 0.36
tebal_dudukan = 0.10

# 3. Dudukan bangku (biru malam) + lis tipis emas di bawah dudukan
z_dudukan = tinggi_kaki + (tebal_dudukan / 2)
balok("dudukan",     (panjang, lebar, tebal_dudukan), (0, 0, z_dudukan))
balok("lis_dudukan", (panjang - 0.04, lebar - 0.04, 0.03), (0, 0, tinggi_kaki - 0.015))

# 4. Empat kaki bangku + alas kaki kecil
posisi_kaki = [
    (-0.68, -0.18, "kiri_depan"),
    ( 0.68, -0.18, "kanan_depan"),
    (-0.68,  0.18, "kiri_belakang"),
    ( 0.68,  0.18, "kanan_belakang"),
]

for x, y, label in posisi_kaki:
    balok(f"kaki_{label}", (0.07, 0.07, tinggi_kaki), (x, y, tinggi_kaki / 2))
    balok(f"alas_{label}", (0.10, 0.10, 0.02),        (x, y, 0.01))

# Palang penguat di bawah agar kaki bangku terlihat kokoh
balok("palang_tengah",   (1.36, 0.04, 0.04), ( 0.00, 0, 0.14))
balok("palang_kiri",     (0.04, 0.36, 0.04), (-0.68, 0, 0.14))
balok("palang_kanan",    (0.04, 0.36, 0.04), ( 0.68, 0, 0.14))

# 5. Material sesuai palet GDD (biru malam & emas pudar)
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m

biru = bahan("biru_malam", (0.10, 0.14, 0.22, 1))
emas = bahan("emas_pudar", (0.72, 0.55, 0.22, 1))

for obj in bpy.data.objects:
    if obj.name == "dudukan":
        obj.data.materials.append(biru)
    else:
        obj.data.materials.append(emas)

# 6. Gabungkan semua bagian jadi satu objek bernama "bangku"
acuan = bpy.data.objects["dudukan"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = acuan
bpy.ops.object.join()
bpy.context.active_object.name = "bangku"

# Origin tepat di tengah bawah (0, 0, 0)
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 7. Ekspor ke assets/Rainissa/glb/bangku.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "bangku.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: bangku.glb diekspor ke", folder_glb)
