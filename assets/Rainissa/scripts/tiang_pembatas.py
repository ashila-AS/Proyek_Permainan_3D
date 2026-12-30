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

# 2. Dimensi utama tiang pembatas (jarak antar tiang 1.4 m, tinggi 0.9 m)
jarak_setengah = 0.70
tinggi_tiang   = 0.85

# 3. Dua tiang kiri & kanan (alas, batang tiang, tutup atas, dan pengait palang)
for x, label in [(-jarak_setengah, "kiri"), (jarak_setengah, "kanan")]:
    balok(f"alas_{label}",    (0.26, 0.26, 0.04), (x, 0, 0.02))
    balok(f"tiang_{label}",   (0.06, 0.06, tinggi_tiang), (x, 0, 0.04 + tinggi_tiang / 2))
    balok(f"tutup_{label}",   (0.10, 0.10, 0.06), (x, 0, 0.04 + tinggi_tiang + 0.03))
    balok(f"pengait_{label}", (0.08, 0.08, 0.07), (x, 0, 0.78))

# 4. Palang pembatas horizontal di tengah
balok("palang_pembatas", (1.36, 0.04, 0.05), (0, 0, 0.78))

# 5. Material sesuai palet GDD (emas pudar & biru malam)
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m

emas = bahan("emas_pudar", (0.72, 0.55, 0.22, 1))
biru = bahan("biru_malam", (0.10, 0.14, 0.22, 1))

for obj in bpy.data.objects:
    if obj.name == "palang_pembatas":
        obj.data.materials.append(biru)
    else:
        obj.data.materials.append(emas)

# 6. Gabungkan semua bagian jadi satu objek bernama "tiang_pembatas"
acuan = bpy.data.objects["palang_pembatas"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = acuan
bpy.ops.object.join()
bpy.context.active_object.name = "tiang_pembatas"

# Origin tepat di tengah bawah (0, 0, 0)
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 7. Ekspor ke assets/Rainissa/glb/tiang_pembatas.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "tiang_pembatas.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: tiang_pembatas.glb diekspor ke", folder_glb)
