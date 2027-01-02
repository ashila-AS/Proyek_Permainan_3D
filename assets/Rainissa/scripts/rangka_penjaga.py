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

# 2. Kaki & sepatu (bagian bawah tepat di z = 0.0)
for x, label in [(-0.12, "kiri"), (0.12, "kanan")]:
    balok(f"sepatu_{label}", (0.14, 0.24, 0.10), (x, -0.04, 0.05))
    balok(f"kaki_{label}",   (0.14, 0.16, 0.72), (x,  0.00, 0.46))

# 3. Sabuk & badan (torso)
balok("sabuk",         (0.44, 0.25, 0.08), (0.00,  0.00, 0.86))
balok("aksen_gesper",  (0.10, 0.04, 0.08), (0.00, -0.13, 0.86))
balok("badan",         (0.44, 0.24, 0.52), (0.00,  0.00, 1.16))
balok("aksen_lencana", (0.07, 0.03, 0.08), (0.12, -0.125, 1.28))

# 4. Lengan & tangan
for x, label in [(-0.29, "kiri"), (0.29, "kanan")]:
    balok(f"lengan_{label}", (0.12, 0.14, 0.56), (x, 0.00, 1.12))
    balok(f"tangan_{label}", (0.10, 0.10, 0.10), (x, 0.00, 0.79))

# 5. Leher, kepala, dan topi penjaga
balok("leher",      (0.12, 0.12, 0.08), (0.00,  0.00, 1.46))
balok("kepala",     (0.24, 0.24, 0.26), (0.00,  0.00, 1.63))
balok("topi_utama", (0.28, 0.28, 0.09), (0.00,  0.00, 1.805))
balok("aksen_topi", (0.29, 0.29, 0.03), (0.00,  0.00, 1.765))
balok("topi_lidah", (0.26, 0.12, 0.03), (0.00, -0.16, 1.76))

# 5b. Muka (depan = arah -Y, permukaan kepala di y = -0.12)
# Rambut di sisi dan belakang kepala, tepat di bawah topi
for x, label in [(-0.133, "kiri"), (0.133, "kanan")]:
    balok(f"rambut_{label}", (0.03, 0.20, 0.12), (x, 0.02, 1.70))
    balok(f"telinga_{label}", (0.03, 0.05, 0.07), (x, 0.00, 1.60))
balok("rambut_belakang", (0.26, 0.03, 0.12), (0.00, 0.133, 1.70))

# Mata kecil dan alis tebal
for x, label in [(-0.055, "kiri"), (0.055, "kanan")]:
    balok(f"mata_{label}", (0.035, 0.02, 0.05),  (x, -0.125, 1.65))
    balok(f"alis_{label}", (0.08,  0.02, 0.025), (x, -0.125, 1.705))

# Hidung menonjol
balok("hidung", (0.05, 0.05, 0.07), (0.00, -0.145, 1.61))

# Kumis: bagian tengah dan dua ujung yang turun
balok("kumis_tengah", (0.12, 0.03, 0.03), (0.00, -0.135, 1.567))
for x, label in [(-0.065, "kiri"), (0.065, "kanan")]:
    balok(f"kumis_{label}", (0.035, 0.03, 0.055), (x, -0.135, 1.545))

# 5c. Senter di tangan kanan, menghadap ke depan (-Y)
balok("senter_badan",  (0.06, 0.20, 0.06), (0.29, -0.10,  0.79))
balok("senter_kepala", (0.09, 0.06, 0.09), (0.29, -0.23,  0.79))
balok("senter_lensa",  (0.07, 0.01, 0.07), (0.29, -0.262, 0.79))

# 6. Material sesuai palet GDD
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m
def bahan_menyala(nama, warna, kekuatan):
    m = bahan(nama, warna)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = warna
    bsdf.inputs["Emission Strength"].default_value = kekuatan
    return m

biru  = bahan("biru_malam",   (0.10, 0.14, 0.22, 1))
hitam = bahan("hitam_hangat", (0.07, 0.07, 0.08, 1))
hitam_pekat = bahan("hitam_pekat",  (0.02, 0.015, 0.015, 1))
emas  = bahan("emas_pudar",   (0.72, 0.55, 0.22, 1))
kulit = bahan("kulit_cokelat", (0.62, 0.28, 0.11, 1))
lensa  = bahan_menyala("lensa_senter", (1.0, 0.88, 0.66, 1), 2.0)

for obj in bpy.data.objects:
    n = obj.name
    if obj.name.startswith("aksen_") or obj.name == "senter_kepala":
        obj.data.materials.append(emas)
    elif obj.name == "senter_lensa":
        obj.data.materials.append(lensa)
    elif n.startswith(("rambut_", "alis_", "mata_", "kumis_")):
        obj.data.materials.append(hitam_pekat)
    elif obj.name.startswith(("kaki_", "sepatu_", "senter_")) or n == "sabuk":
        obj.data.materials.append(hitam)
    elif obj.name.startswith(("kepala", "leher", "tangan_", "hidung", "telinga_")):
        obj.data.materials.append(kulit)
    else:
        obj.data.materials.append(biru)

# 7. Gabungkan semua bagian jadi satu objek bernama "rangka_penjaga"
acuan = bpy.data.objects["badan"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = acuan
bpy.ops.object.join()
bpy.context.active_object.name = "rangka_penjaga"

# Origin tepat di tengah bawah (0, 0, 0) di antara kedua kaki
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 8. Ekspor ke assets/Rainissa/glb/rangka_penjaga.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "rangka_penjaga.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: rangka_penjaga.glb diekspor ke", folder_glb)
