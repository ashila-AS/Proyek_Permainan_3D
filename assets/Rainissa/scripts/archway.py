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

# 2. Ukuran dasar archway museum (menggantikan Panel3 + Panel4)
lebar_total = 4.00      # X
tinggi_total = 4.50     # Z (sampai LangitLangit)
tebal = 0.35            # Y
lebar_bukaan = 2.40
radius = lebar_bukaan / 2
tinggi_pilar = 2.40     # titik mulai lengkungan (puncak = 2.40 + 1.20 = 3.60 m)
segmen = 32
hex_krem = "#9c8c6b"

half_w = lebar_total / 2
y_depan = -tebal / 2
y_belakang = tebal / 2

# 3. Dinding utama berlubang lengkung
def buat_dinding_lengkung(nama):
    mesh = bpy.data.meshes.new(f"{nama}_mesh")
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    def tambah_kotak(x0, x1, z0, z1):
        v = [
            bm.verts.new((x0, y_depan, z0)), bm.verts.new((x1, y_depan, z0)),
            bm.verts.new((x1, y_depan, z1)), bm.verts.new((x0, y_depan, z1)),
            bm.verts.new((x0, y_belakang, z0)), bm.verts.new((x1, y_belakang, z0)),
            bm.verts.new((x1, y_belakang, z1)), bm.verts.new((x0, y_belakang, z1)),
        ]
        bm.faces.new((v[0], v[1], v[2], v[3]))  # depan
        bm.faces.new((v[5], v[4], v[7], v[6]))  # belakang
        bm.faces.new((v[4], v[0], v[3], v[7]))  # kiri
        bm.faces.new((v[1], v[5], v[6], v[2]))  # kanan
        bm.faces.new((v[3], v[2], v[6], v[7]))  # atas
        bm.faces.new((v[4], v[5], v[1], v[0]))  # bawah

    # Pilar kiri & kanan sampai tinggi_pilar
    tambah_kotak(-half_w, -radius, 0.0, tinggi_pilar)
    tambah_kotak(radius, half_w, 0.0, tinggi_pilar)

    # Bidang dinding di atas lengkungan sampai tinggi_total
    for i in range(segmen):
        a0 = math.pi * i / segmen
        a1 = math.pi * (i + 1) / segmen
        ax0, az0 = radius * math.cos(a0), tinggi_pilar + radius * math.sin(a0)
        ax1, az1 = radius * math.cos(a1), tinggi_pilar + radius * math.sin(a1)

        vf = [
            bm.verts.new((ax0, y_depan, az0)),
            bm.verts.new((ax1, y_depan, az1)),
            bm.verts.new((ax1, y_depan, tinggi_total)),
            bm.verts.new((ax0, y_depan, tinggi_total)),
        ]
        vb = [
            bm.verts.new((ax0, y_belakang, az0)),
            bm.verts.new((ax1, y_belakang, az1)),
            bm.verts.new((ax1, y_belakang, tinggi_total)),
            bm.verts.new((ax0, y_belakang, tinggi_total)),
        ]
        bm.faces.new((vf[0], vf[1], vf[2], vf[3]))  # depan
        bm.faces.new((vb[1], vb[0], vb[3], vb[2]))  # belakang
        f_dalam = bm.faces.new((vb[0], vf[0], vf[1], vb[1]))  # sisi dalam lengkung
        f_dalam.material_index = 1
        bm.faces.new((vf[3], vf[2], vb[2], vb[3]))  # atas

    # Sudut kiri-atas & kanan-atas di atas pilar
    tambah_kotak(-half_w, -radius, tinggi_pilar, tinggi_total)
    tambah_kotak(radius, half_w, tinggi_pilar, tinggi_total)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

buat_dinding_lengkung("dinding_archway")

# 4. Kaki pilar (plinth), batang pilar, & kepala pilar (capital)
for sisi_nama, sx in [("kiri", -1.0), ("kanan", 1.0)]:
    px = sx * (radius + 0.14)
    balok(f"plinth_{sisi_nama}",       (0.36, tebal + 0.14, 0.55), (px, 0.0, 0.275))
    balok(f"plinth_lis_{sisi_nama}",   (0.40, tebal + 0.18, 0.08), (px, 0.0, 0.59))
    # Tambahan batang pilar biru di tengah:
    tinggi_batang = (tinggi_pilar - 0.18) - 0.63
    z_batang = 0.63 + tinggi_batang / 2
    balok(f"batang_pilar_{sisi_nama}", (0.30, tebal + 0.08, tinggi_batang), (px, 0.0, z_batang))
    balok(f"kapital_lis_{sisi_nama}",  (0.36, tebal + 0.12, 0.08), (px, 0.0, tinggi_pilar - 0.14))
    balok(f"kapital_{sisi_nama}",      (0.42, tebal + 0.20, 0.12), (px, 0.0, tinggi_pilar - 0.04))

# 5. Lis lengkung (arch molding) di sisi depan & belakang
def buat_lis_lengkung(nama, posisi_y, r_dalam, r_luar, tebal_lis):
    mesh = bpy.data.meshes.new(f"{nama}_mesh")
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    y0 = posisi_y - tebal_lis / 2
    y1 = posisi_y + tebal_lis / 2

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
        bm.faces.new((v[0], v[1], v[2], v[3]))
        bm.faces.new((v[5], v[4], v[7], v[6]))
        bm.faces.new((v[4], v[0], v[3], v[7]))
        bm.faces.new((v[1], v[5], v[6], v[2]))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

buat_lis_lengkung("lis_lengkung_depan",    y_depan - 0.04,    radius, radius + 0.30, 0.10)
buat_lis_lengkung("lis_lengkung_belakang", y_belakang + 0.04, radius, radius + 0.30, 0.10)

# 5b. Lis atas berundak (crown molding) biar nyambung sama wall_cream_2m
# Lapis bawah (sedikit lebih tipis & lebih kecil majunya)
balok("lis_atas_bawah", (lebar_total, tebal + 0.10, 0.14), (0.0, 0.0, tinggi_total - 0.32))
# Lapis atas (paling menonjol ke depan, pas di bawah langit-langit)
balok("lis_atas_puncak", (lebar_total, tebal + 0.22, 0.24), (0.0, 0.0, tinggi_total - 0.12))

# 6. Material
hex_biru = "#1f3247"  # Biru tua senada panel bawah (ubah kalau mau lebih terang/gelap)

krem_archway = bahan("krem_archway_museum", hex_ke_rgba(hex_krem), 0.82)
biru_lis     = bahan("biru_lis_archway",    hex_ke_rgba(hex_biru), 0.72)

for obj in bpy.data.objects:
    if obj.name == "dinding_archway":
        obj.data.materials.append(krem_archway)  # slot 0 (krem)
        obj.data.materials.append(biru_lis)      # slot 1 (biru untuk sisi dalam lengkung)
    elif obj.name.startswith("lis_atas_"):
        obj.data.materials.append(krem_archway)
    else:
        obj.data.materials.append(biru_lis)

# 7. Gabungkan semua jadi satu objek "archway_museum" dengan origin di (0, 0, 0)
induk = bpy.data.objects["dinding_archway"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = induk
bpy.ops.object.join()
bpy.context.active_object.name = "archway_museum"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 8. Ekspor ke assets/Rainissa/glb/archway_museum.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "archway_museum.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: archway_museum.glb (4m x 4.5m) diekspor ke", folder_glb)
