import bpy
import math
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

def bahan(nama, warna, roughness=0.65, metallic=0.0):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m

# 2. Ukuran dasar meja pameran miring (diperpanjang jadi 6.00 m)
lebar = 6.00          # X
dalam = 0.72          # Y
tebal_kaki = 0.055
kaki_depan_t = 0.78   # Sisi -Y (lebih rendah)
kaki_belakang_t = 1.02 # Sisi +Y (lebih tinggi)

x_kaki = lebar / 2 - tebal_kaki / 2 - 0.06
y_depan = -dalam / 2 + tebal_kaki / 2 + 0.04
y_belakang = dalam / 2 - tebal_kaki / 2 - 0.04

dy = y_belakang - y_depan
dz = kaki_belakang_t - kaki_depan_t
sudut = math.atan2(dz, dy)  # ~22 derajat miring ke depan (-Y)
panjang_miring_rangka = math.hypot(dy, dz)
z_tengah = (kaki_depan_t + kaki_belakang_t) / 2

# 3. Rangka kaki kayu (4 pasang kaki: ujung kiri, tengah kiri, tengah kanan, ujung kanan)
daftar_kaki_x = [
    ("kiri", -x_kaki),
    ("tengah_kiri", -x_kaki / 3),
    ("tengah_kanan", x_kaki / 3),
    ("kanan", x_kaki),
]

for sisi_nama, sx in daftar_kaki_x:
    balok(f"kaki_depan_{sisi_nama}",    (tebal_kaki, tebal_kaki, kaki_depan_t),    (sx, y_depan, kaki_depan_t / 2))
    balok(f"kaki_belakang_{sisi_nama}", (tebal_kaki, tebal_kaki, kaki_belakang_t), (sx, y_belakang, kaki_belakang_t / 2))
    balok(f"palang_bawah_{sisi_nama}",  (tebal_kaki * 0.9, dy, 0.05), (sx, 0.0, 0.045))
    balok(f"palang_atas_{sisi_nama}",   (tebal_kaki * 0.9, panjang_miring_rangka, 0.055),
          (sx, 0.0, z_tengah - 0.02), (sudut, 0, 0))

# Palang penghubung panjang kiri-kanan (depan & belakang)
panjang_palang_x = x_kaki * 2
balok("palang_depan_atas",    (panjang_palang_x, 0.04, 0.055), (0.0, y_depan, kaki_depan_t - 0.04))
balok("palang_belakang_atas", (panjang_palang_x, 0.04, 0.055), (0.0, y_belakang, kaki_belakang_t - 0.04))

# 4. Papan atas miring (dark matte)
tebal_papan = 0.032
panjang_papan = (dalam + 0.14) / math.cos(sudut)
nx, ny, nz = 0.0, -math.sin(sudut), math.cos(sudut)

papan_pos = (0.0, ny * (tebal_papan / 2 + 0.008), z_tengah + nz * (tebal_papan / 2 + 0.008))
balok("papan_atas", (lebar + 0.08, panjang_papan, tebal_papan), papan_pos, (sudut, 0, 0))

# Penahan tipis di tepi bawah
offset_bibir = -panjang_papan / 2 + 0.015
by = papan_pos[1] + offset_bibir * math.cos(sudut) + ny * 0.02
bz = papan_pos[2] + offset_bibir * math.sin(sudut) + nz * 0.02
balok("bibir_penahan", (lebar + 0.08, 0.016, 0.018), (0.0, by, bz), (sudut, 0, 0))

# 5. Tujuh lembar foto / dokumen arsip tersebar merata sepanjang 6.00 m
tebal_lembar = 0.004
jarak_lembar = tebal_papan / 2 + tebal_lembar / 2 + 0.001
posisi_lembar = [
    (-2.40, 0.44, 0.50),
    (-1.60, 0.50, 0.52),
    (-0.80, 0.44, 0.48),
    ( 0.00, 0.52, 0.54),
    ( 0.80, 0.44, 0.48),
    ( 1.60, 0.50, 0.52),
    ( 2.40, 0.44, 0.50),
]

for i, (lx, lw, lh) in enumerate(posisi_lembar, start=1):
    px = lx
    py = papan_pos[1] + ny * jarak_lembar
    pz = papan_pos[2] + nz * jarak_lembar
    balok(f"arsip_{i:02d}", (lw, lh, tebal_lembar), (px, py, pz), (sudut, 0, 0))

    py_isi = py + ny * 0.003
    pz_isi = pz + nz * 0.003
    balok(f"foto_{i:02d}", (lw * 0.84, lh * 0.72, 0.002), (px, py_isi, pz_isi), (sudut, 0, 0))

# 6. Material
kayu   = bahan("kayu_meja_pameran", (0.36, 0.20, 0.09, 1), 0.55)  # cokelat kayu hangat
papan  = bahan("papan_gelap_matte", (0.04, 0.035, 0.03, 1), 0.80) # hitam arang/espresso
kertas = bahan("kertas_arsip",      (0.90, 0.84, 0.72, 1), 0.88)  # krem hangat
foto   = bahan("foto_sepia",        (0.18, 0.14, 0.10, 1), 0.65)  # sepia gelap


for obj in bpy.data.objects:
    if obj.name.startswith("arsip_"):
        obj.data.materials.append(kertas)
    elif obj.name.startswith("foto_"):
        obj.data.materials.append(foto)
    elif obj.name in ("papan_atas", "bibir_penahan"):
        obj.data.materials.append(papan)
    else:
        obj.data.materials.append(kayu)

# 7. Gabungkan semua jadi satu objek "meja_pameran" dengan origin di (0, 0, 0)
induk = bpy.data.objects["papan_atas"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "meja_pameran"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 8. Ekspor ke assets/Rainissa/glb/meja_pameran.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "meja_pameran.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: meja_pameran.glb (6m) diekspor ke", folder_glb)
