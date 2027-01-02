import bpy
import math
import os

# 1. Bersihkan scene supaya skrip bisa dijalankan ulang
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

def bahan(nama, warna, roughness=0.5, metallic=0.0):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m

def hex_ke_rgba(kode_hex, alpha=1.0):
    h = kode_hex.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def ke_linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (ke_linear(r), ke_linear(g), ke_linear(b), alpha)

def silinder(nama, radius, tinggi, posisi, mat, segmen=32, rotasi=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=segmen,
        radius=radius,
        depth=tinggi,
        location=posisi,
        rotation=rotasi,
    )
    obj = bpy.context.active_object
    obj.name = nama
    obj.data.materials.append(mat)
    return obj

def bola(nama, radius, posisi, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=posisi)
    obj = bpy.context.active_object
    obj.name = nama
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    return obj

def wajik(nama, ukuran, posisi, mat, rotasi=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=ukuran[0], radius2=0.0, depth=ukuran[1], location=(posisi[0], posisi[1], posisi[2] + ukuran[1] / 2))
    atas = bpy.context.active_object
    atas.rotation_euler = rotasi
    atas.data.materials.append(mat)

    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=ukuran[0], radius2=0.0, depth=ukuran[1], location=(posisi[0], posisi[1], posisi[2] - ukuran[1] / 2))
    bawah = bpy.context.active_object
    bawah.rotation_euler = (math.pi + rotasi[0], rotasi[1], rotasi[2])
    bawah.data.materials.append(mat)

    atas.name = f"{nama}_atas"
    bawah.name = f"{nama}_bawah"
    return atas, bawah

# 2. Material senada Aula & Jam Tua
mat_biru = bahan("biru_pedestal", hex_ke_rgba("#1f3247"), roughness=0.62, metallic=0.0)
mat_krem = bahan("marmer_krem", hex_ke_rgba("#e6decb"), roughness=0.35, metallic=0.0)
mat_emas = bahan("kuningan_patung", hex_ke_rgba("#c8a24b"), roughness=0.28, metallic=0.90)
mat_besi_gelap = bahan("besi_gelap_patung", hex_ke_rgba("#2b2f36"), roughness=0.38, metallic=0.85)

# 3. Pedestal Silinder (tinggi total = 0.85 m)
# Alas bawah
silinder("alas_pedestal", 0.31, 0.06, (0.0, 0.0, 0.03), mat_emas, segmen=36)
# Badan silinder utama
silinder("badan_pedestal", 0.27, 0.72, (0.0, 0.0, 0.42), mat_biru, segmen=36)
# Tutup atas marmer krem + lis emas tipis
silinder("lis_atas_pedestal", 0.29, 0.03, (0.0, 0.0, 0.795), mat_emas, segmen=36)
silinder("tutup_atas_pedestal", 0.28, 0.04, (0.0, 0.0, 0.83), mat_krem, segmen=36)

# 4. Instalasi Logam Tinggi (total tinggi keseluruhan ~2.35 m, seimbang dengan jam.glb)
z_dasar = 0.85
# Dudukan logam di atas pedestal
silinder("dudukan_patung", 0.14, 0.04, (0.0, 0.0, z_dasar + 0.02), mat_besi_gelap, segmen=24)

# 3 Tiang tipis menjulang tinggi (seperti di referensi)
tiang_data = [
    ("tiang_tengah", 0.0,   0.0,   1.48, 0.014),
    ("tiang_kiri",  -0.085, 0.035, 1.24, 0.011),
    ("tiang_kanan",  0.085, -0.04, 1.12, 0.011),
]
for nama, tx, ty, tinggi, r in tiang_data:
    silinder(nama, r, tinggi, (tx, ty, z_dasar + 0.04 + tinggi / 2), mat_besi_gelap, segmen=16)

# Ornamen geometris kuningan & besi di sepanjang tiang
# Tiang tengah (paling tinggi)
silinder("cakram_tengah_1", 0.075, 0.016, (0.0, 0.0, 1.48), mat_emas, segmen=28, rotasi=(math.radians(90), 0, math.radians(15)))
wajik("wajik_tengah_2", (0.06, 0.09), (0.0, 0.0, 1.92), mat_emas)
bola("pucuk_tengah", 0.035, (0.0, 0.0, z_dasar + 0.04 + 1.48), mat_emas)

# Tiang kiri
bola("bola_kiri_1", 0.042, (-0.085, 0.035, 1.32), mat_besi_gelap)
wajik("wajik_kiri_2", (0.052, 0.08), (-0.085, 0.035, 1.72), mat_emas)
bola("pucuk_kiri", 0.028, (-0.085, 0.035, z_dasar + 0.04 + 1.24), mat_emas)

# Tiang kanan
silinder("cakram_kanan_1", 0.06, 0.014, (0.085, -0.04, 1.36), mat_emas, segmen=28, rotasi=(math.radians(90), 0, math.radians(-25)))
bola("bola_kanan_2", 0.036, (0.085, -0.04, 1.66), mat_besi_gelap)
wajik("pucuk_kanan", (0.042, 0.065), (0.085, -0.04, z_dasar + 0.04 + 1.12), mat_emas)

# Cincin tipis penghubung agar siluetnya lebih artistik
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.125,
    minor_radius=0.008,
    location=(0.0, 0.0, 1.58),
    rotation=(math.radians(82), math.radians(10), 0),
)
cincin = bpy.context.active_object
cincin.name = "cincin_penghubung"
cincin.data.materials.append(mat_emas)

# 5. Gabungkan semua jadi satu objek "patung_instalasi_museum" dengan origin di lantai (0, 0, 0)
induk = bpy.data.objects["badan_pedestal"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "patung_instalasi_museum"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 6. Ekspor ke assets/Rainissa/glb/patung_instalasi_museum.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "patung_instalasi_museum.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: patung_instalasi_museum.glb diekspor ke", folder_glb)
