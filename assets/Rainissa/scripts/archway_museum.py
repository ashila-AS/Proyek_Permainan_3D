import bpy
import bmesh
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

def hex_ke_rgba(kode_hex, alpha=1.0):
    h = kode_hex.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def ke_linear(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (ke_linear(r), ke_linear(g), ke_linear(b), alpha)

# 2. Ukuran dasar bingkai pintu lengkung
lebar_bukaan = 1.80          # Lebar lubang pintu
lebar_pilar = 0.22           # Lebar bingkai pilar kiri & kanan
tinggi_pilar = 2.00          # Tinggi titik mulai lengkungan (puncak luar tetap)
tebal = 0.18                 # Dipertebal sedikit (dari 0.14) agar rapat menutup tepi panel
tebal_ekstra_dalam = 0.06    # Tambahan tebal lengkungan ke arah dalam untuk menutup celah krem
segmen = 32
hex_biru = "#1f3247"         # Biru tua senada panel bawah

radius = lebar_bukaan / 2
radius_dalam = radius - tebal_ekstra_dalam
radius_luar = radius + lebar_pilar

# 3. Kaki pilar (plinth), batang pilar, & kepala pilar (capital)
for sisi_nama, sx in [("kiri", -1.0), ("kanan", 1.0)]:
    px = sx * (radius + lebar_pilar / 2)
    balok(f"plinth_{sisi_nama}",       (lebar_pilar + 0.04, tebal + 0.06, 0.38), (px, 0.0, 0.19))
    balok(f"plinth_lis_{sisi_nama}",   (lebar_pilar + 0.07, tebal + 0.09, 0.06), (px, 0.0, 0.41))

    tinggi_batang = (tinggi_pilar - 0.14) - 0.44
    z_batang = 0.44 + tinggi_batang / 2
    balok(f"batang_pilar_{sisi_nama}", (lebar_pilar,        tebal,        tinggi_batang), (px, 0.0, z_batang))

    balok(f"kapital_lis_{sisi_nama}",  (lebar_pilar + 0.05, tebal + 0.06, 0.06), (px, 0.0, tinggi_pilar - 0.11))
    balok(f"kapital_{sisi_nama}",      (lebar_pilar + 0.08, tebal + 0.10, 0.08), (px, 0.0, tinggi_pilar - 0.04))

# 4. Bingkai lengkung atas (utuh depan, belakang, sisi dalam & luar)
def buat_lengkung(nama, r_dalam, r_luar, tebal_lengkung):
    mesh = bpy.data.meshes.new(f"{nama}_mesh")
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    y0 = -tebal_lengkung / 2
    y1 = tebal_lengkung / 2

    for i in range(segmen):
        a0 = math.pi * i / segmen
        a1 = math.pi * (i + 1) / segmen
        titik = [
            (r_dalam * math.cos(a0), y0, tinggi_pilar + r_dalam * math.sin(a0)),
            (r_luar  * math.cos(a0), y0, tinggi_pilar + r_luar  * math.sin(a0)),
            (r_luar  * math.cos(a1), y0, tinggi_pilar + r_luar  * math.sin(a1)),
            (r_dalam * math.cos(a1), y0, tinggi_pilar + r_dalam * math.sin(a1)),
            (r_dalam * math.cos(a0), y1, tinggi_pilar + r_dalam * math.sin(a0)),
            (r_luar  * math.cos(a0), y1, tinggi_pilar + r_luar  * math.sin(a0)),
            (r_luar  * math.cos(a1), y1, tinggi_pilar + r_luar  * math.sin(a1)),
            (r_dalam * math.cos(a1), y1, tinggi_pilar + r_dalam * math.sin(a1)),
        ]
        v = [bm.verts.new(p) for p in titik]
        bm.faces.new((v[0], v[1], v[2], v[3]))  # depan
        bm.faces.new((v[5], v[4], v[7], v[6]))  # belakang
        bm.faces.new((v[4], v[0], v[3], v[7]))  # sisi dalam lengkung
        bm.faces.new((v[1], v[5], v[6], v[2]))  # sisi luar lengkung

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

buat_lengkung("lengkung_utama", radius_dalam, radius_luar, tebal)
buat_lengkung("lengkung_lis_depan", radius_dalam, radius_luar + 0.03, tebal + 0.04)

# 5. Material
biru_frame = bahan("biru_frame_archway", hex_ke_rgba(hex_biru), 0.72)

for obj in bpy.data.objects:
    obj.data.materials.append(biru_frame)

# 6. Gabungkan semua jadi satu objek "archway_museum" dengan origin di (0, 0, 0)
induk = bpy.data.objects["lengkung_utama"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "archway_museum"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 7. Ekspor ke assets/Rainissa/glb/archway_museum.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "archway_museum.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: archway_museum.glb (frame pintu) diekspor ke", folder_glb)
