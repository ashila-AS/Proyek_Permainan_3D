import bpy
import bmesh
import math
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

# Fungsi membuat sudut lengkung 90 derajat (kuarter silinder berongga) untuk sisi kiri meja
def lengkung_sudut(nama, r_dalam, r_luar, tinggi, z_dasar, pusat_x, pusat_y, sudut_awal, sudut_akhir, segmen=18):
    mesh = bpy.data.meshes.new(nama)
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    z0, z1 = z_dasar, z_dasar + tinggi
    bi, bl, ti, tl = [], [], [], []

    for i in range(segmen + 1):
        t = i / segmen
        sudut = sudut_awal + (sudut_akhir - sudut_awal) * t
        c, s = math.cos(sudut), math.sin(sudut)
        bi.append(bm.verts.new((pusat_x + r_dalam * c, pusat_y + r_dalam * s, z0)))
        bl.append(bm.verts.new((pusat_x + r_luar * c,  pusat_y + r_luar * s,  z0)))
        ti.append(bm.verts.new((pusat_x + r_dalam * c, pusat_y + r_dalam * s, z1)))
        tl.append(bm.verts.new((pusat_x + r_luar * c,  pusat_y + r_luar * s,  z1)))

    for i in range(segmen):
        bm.faces.new((bl[i], bl[i + 1], tl[i + 1], tl[i]))       # luar
        bm.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1]))       # dalam
        bm.faces.new((ti[i], tl[i], tl[i + 1], ti[i + 1]))       # atas
        bm.faces.new((bi[i], bi[i + 1], bl[i + 1], bl[i]))       # bawah

    bm.faces.new((bi[0], ti[0], tl[0], bl[0]))                   # tutup awal
    bm.faces.new((bl[-1], tl[-1], ti[-1], bi[-1]))               # tutup akhir

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

# Fungsi membuat tulisan 3D lalu diubah ke mesh agar bisa di-join ke .glb
def teks_3d(nama, isi, ukuran, posisi, tebal=0.015):
    bpy.ops.object.text_add(location=posisi, rotation=(math.radians(90), 0, math.radians(180)))
    obj = bpy.context.active_object
    obj.name = nama
    obj.data.body = isi
    obj.data.size = ukuran
    obj.data.extrude = tebal
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.data.space_character = 1.18
    bpy.ops.object.convert(target='MESH')
    return obj

# 2. Ukuran dasar meja
panjang_lurus = 3.20
x_mulai_lengkung = -1.60      # sisi kiri lurus berakhir di sini
pusat_y_lengkung = -0.60      # pusat putaran untuk sisi kiri melengkung
r_dalam = 0.25
r_luar = 0.90
r_plinth_luar = 0.80

tinggi_plinth = 0.12
tinggi_badan = 0.82
z_badan_awal = tinggi_plinth
z_led = z_badan_awal + tinggi_badan          # 0.94
tinggi_led = 0.03
z_top = z_led + tinggi_led                   # 0.97
tinggi_top = 0.08

# 3. Plinth (alas bawah menjorok ke dalam)
balok("plinth_depan", (panjang_lurus, 0.56, tinggi_plinth), (0.0, 0.0, tinggi_plinth / 2))
lengkung_sudut(
    "plinth_lengkung", r_dalam + 0.08, r_plinth_luar, tinggi_plinth, 0.0,
    x_mulai_lengkung, pusat_y_lengkung, math.radians(90), math.radians(270)
)

# 4. Badan utama depan (dibagi panel kiri & panel kanan dengan garis sambungan halus)
balok("badan_kiri",  (1.56, 0.65, tinggi_badan), (-0.81, -0.025, z_badan_awal + tinggi_badan / 2))
balok("badan_kanan", (1.60, 0.65, tinggi_badan), ( 0.80, -0.025, z_badan_awal + tinggi_badan / 2))

# Garis aksen pemisah vertikal di antara panel kiri & kanan (menjorok sedikit)
balok("aksen_pemisah", (0.04, 0.62, tinggi_badan), (-0.015, -0.035, z_badan_awal + tinggi_badan / 2))

# Badan sisi kiri melengkung (180 derajat membentuk huruf U/J seperti referensi)
lengkung_sudut(
    "badan_lengkung", r_dalam, r_luar, tinggi_badan, z_badan_awal,
    x_mulai_lengkung, pusat_y_lengkung, math.radians(90), math.radians(270)
)

# 5. Lis LED hangat tipis tepat di bawah top counter
balok("led_depan", (panjang_lurus - 0.06, 0.60, tinggi_led), (0.0, -0.01, z_led + tinggi_led / 2))
lengkung_sudut(
    "led_lengkung", r_dalam + 0.03, r_luar - 0.05, tinggi_led, z_led,
    x_mulai_lengkung, pusat_y_lengkung, math.radians(90), math.radians(270)
)

# 6. Top counter (krem terang sedikit menjorok ke depan)
balok("top_depan", (panjang_lurus + 0.04, 0.72, tinggi_top), (0.02, 0.01, z_top + tinggi_top / 2))
lengkung_sudut(
    "top_lengkung", r_dalam - 0.03, r_luar + 0.04, tinggi_top, z_top,
    x_mulai_lengkung, pusat_y_lengkung, math.radians(90), math.radians(270)
)

# Meja kerja bagian dalam (lebih rendah untuk resepsionis)
balok("top_kerja_dalam", (panjang_lurus - 0.10, 0.42, 0.05), (0.0, -0.24, 0.76))

# Panel penutup samping kanan
balok("badan_tutup_kanan", (0.06, 0.68, tinggi_badan + tinggi_led), (1.60, -0.01, z_badan_awal + (tinggi_badan + tinggi_led) / 2))

# 7. Detail panel depan: tulisan "WELCOME" di kanan & strip dekoratif tipis di kiri
teks_3d("teks_welcome", "WELCOME", 0.25, (0.80, 0.305, z_badan_awal + tinggi_badan * 0.56), tebal=0.014)

# Strip garis tipis horizontal di panel kiri sebagai pengganti daftar teks salam
for i, z_offset in enumerate([0.62, 0.52, 0.42]):
    lebar_garis = 0.95 - (i % 2) * 0.15
    balok(f"aksen_garis_{i}", (lebar_garis, 0.012, 0.025), (-0.82, 0.305, z_badan_awal + z_offset))

# 8. Material: batu/krem hangat, top terang, plinth gelap, aksen perunggu, dan LED hangat
def bahan(nama, warna, roughness=0.7, metallic=0.0, emisi=None, kekuatan_emisi=0.0):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emisi is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emisi
            bsdf.inputs["Emission Strength"].default_value = kekuatan_emisi
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emisi
    return m

mat_badan  = bahan("batu_krem",     (0.68, 0.61, 0.51, 1), roughness=0.78)
mat_top    = bahan("top_krem",      (0.84, 0.80, 0.74, 1), roughness=0.45)
mat_plinth = bahan("plinth_gelap",  (0.14, 0.13, 0.12, 1), roughness=0.82)
mat_aksen  = bahan("aksen_perunggu", (0.58, 0.46, 0.30, 1), roughness=0.38, metallic=0.55)
mat_led    = bahan("led_hangat",    (1.00, 0.88, 0.68, 1), roughness=0.20, emisi=(1.0, 0.85, 0.55, 1), kekuatan_emisi=3.5)

for obj in bpy.data.objects:
    if obj.name.startswith("plinth_"):
        obj.data.materials.append(mat_plinth)
    elif obj.name.startswith("top_"):
        obj.data.materials.append(mat_top)
    elif obj.name.startswith("led_"):
        obj.data.materials.append(mat_led)
    elif obj.name.startswith("teks_") or obj.name.startswith("aksen_"):
        obj.data.materials.append(mat_aksen)
    else:
        obj.data.materials.append(mat_badan)

# 9. Gabungkan semua jadi satu objek "meja_resepsionis" dengan origin di (0, 0, 0)
induk = bpy.data.objects["badan_kanan"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "meja_resepsionis"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 10. Ekspor ke assets/Rainissa/glb/meja_resepsionis.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "meja_resepsionis.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: meja_resepsionis.glb diekspor ke", folder_glb)
