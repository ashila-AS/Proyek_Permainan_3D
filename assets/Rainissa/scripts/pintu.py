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

# 2. Panel pintu: lebar 0.9, tebal 0.06, tinggi 2.1
balok("pintu_panel", (0.9, 0.06, 2.1), (0, 0, 1.05))

# 3. Bingkai: dua tiang samping dan satu palang atas (tebal 0.1)
balok("bingkai_kiri",  (0.1, 0.1, 2.2), (-0.5, 0, 1.1))
balok("bingkai_kanan", (0.1, 0.1, 2.2), ( 0.5, 0, 1.1))
balok("bingkai_atas",  (1.1, 0.1, 0.1), (0, 0, 2.15))

# 4. Gagang di kedua sisi panel
balok("gagang_depan",    (0.05, 0.06, 0.05), (0.35, -0.06, 1.0))
balok("gagang_belakang", (0.05, 0.06, 0.05), (0.35,  0.06, 1.0))

# 5. Material: emas pudar untuk bingkai dan gagang, abu-biru untuk panel
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m

emas = bahan("emas_pudar", (0.72, 0.55, 0.22, 1))
abu = bahan("abu_biru", (0.18, 0.24, 0.34, 1))

for obj in bpy.data.objects:
    obj.data.materials.append(abu if obj.name == "pintu_panel" else emas)

# 6. Gabungkan semua bagian jadi satu objek bernama "pintu"
panel = bpy.data.objects["pintu_panel"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = panel
bpy.ops.object.join()
bpy.context.active_object.name = "pintu"

# 7. Ekspor ke assets/rai/glb/pintu.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "pintu.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: pintu.glb diekspor ke", folder_glb)