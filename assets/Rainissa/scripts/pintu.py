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

# Fungsi untuk membuat setengah lingkaran (arch)
def lengkung(nama, r_dalam, r_luar, tebal, z_dasar, segmen=20):
    mesh = bpy.data.meshes.new(nama)
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    y0, y1 = -tebal / 2, tebal / 2
    di, dl, bi, bl = [], [], [], []

    for i in range(segmen + 1):
        sudut = math.pi * (i / segmen)
        c, s = math.cos(sudut), math.sin(sudut)
        di.append(bm.verts.new((r_dalam * c, y0, z_dasar + r_dalam * s)))
        dl.append(bm.verts.new((r_luar * c,  y0, z_dasar + r_luar * s)))
        bi.append(bm.verts.new((r_dalam * c, y1, z_dasar + r_dalam * s)))
        bl.append(bm.verts.new((r_luar * c,  y1, z_dasar + r_luar * s)))

    for i in range(segmen):
        bm.faces.new((di[i], dl[i], dl[i + 1], di[i + 1]))       # depan
        bm.faces.new((bi[i + 1], bl[i + 1], bl[i], bi[i]))       # belakang
        bm.faces.new((dl[i], bl[i], bl[i + 1], dl[i + 1]))       # luar
        bm.faces.new((bi[i], di[i], di[i + 1], bi[i + 1]))       # dalam

    bm.faces.new((di[0], bi[0], bl[0], dl[0]))                   # ujung kanan
    bm.faces.new((dl[-1], bl[-1], bi[-1], di[-1]))               # ujung kiri

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

# 2. Ukuran dasar (bukaan dalam 1.5 m sesuai GDD)
r_dalam = 0.75        # setengah dari lebar 1.5 m
z_lengkung = 1.90     # tinggi bagian lurus sebelum mulai melengkung
tebal_panel = 0.06
tebal_bingkai = 0.14
lebar_bingkai = 0.14

# 3. Panel pintu ganda + pengisi lengkungan atas
balok("panel_kiri",  (0.74, tebal_panel, z_lengkung), (-0.38, 0, z_lengkung / 2))
balok("panel_kanan", (0.74, tebal_panel, z_lengkung), ( 0.38, 0, z_lengkung / 2))
lengkung("panel_lengkung", 0.0, r_dalam, tebal_panel, z_lengkung)

# Lis kotak timbul di depan & belakang pintu (biar tidak rata kayak lift)
for sisi_x, label in [(-0.38, "kiri"), (0.38, "kanan")]:
    for sisi_y, arah in [(-0.035, "depan"), (0.035, "belakang")]:
        balok(f"dekor_atas_{label}_{arah}",  (0.48, 0.015, 0.70), (sisi_x, sisi_y, 1.35))
        balok(f"dekor_bawah_{label}_{arah}", (0.48, 0.015, 0.55), (sisi_x, sisi_y, 0.50))

# Palang pemisah tipis antara daun pintu dan lengkungan atas
balok("bingkai_transom", (1.52, tebal_panel + 0.03, 0.06), (0, 0, z_lengkung))

# 4. Bingkai emas pudar: dua tiang samping + lengkungan atas
balok("bingkai_kiri",  (lebar_bingkai, tebal_bingkai, z_lengkung), (-0.82, 0, z_lengkung / 2))
balok("bingkai_kanan", (lebar_bingkai, tebal_bingkai, z_lengkung), ( 0.82, 0, z_lengkung / 2))
lengkung("bingkai_lengkung", r_dalam, r_dalam + lebar_bingkai, tebal_bingkai, z_lengkung)

# 5. Gagang pintu klasik (pelat + tuas horizontal)
for sisi_x, arah_tuas, label in [(-0.09, -1, "kiri"), (0.09, 1, "kanan")]:
    for sisi_y, arah in [(-0.035, "depan"), (0.035, "belakang")]:
        balok(f"pelat_{label}_{arah}", (0.04, 0.01, 0.18), (sisi_x, sisi_y, 1.02))
        balok(f"tuas_{label}_{arah}",  (0.10, 0.025, 0.025), (sisi_x + (0.04 * arah_tuas), sisi_y * 1.8, 1.05))

# 6. Material: emas pudar & biru malam
def bahan(nama, warna):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = warna
    return m

emas = bahan("emas_pudar", (0.72, 0.55, 0.22, 1))
biru = bahan("biru_malam", (0.10, 0.14, 0.22, 1))

for obj in bpy.data.objects:
    if obj.name.startswith("panel_"):
        obj.data.materials.append(biru)
    else:
        obj.data.materials.append(emas)

# 7. Gabungkan semua jadi satu objek "pintu" dengan origin di (0, 0, 0)
panel = bpy.data.objects["panel_kiri"]
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.data.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = panel
bpy.ops.object.join()
bpy.context.active_object.name = "pintu"

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# 8. Ekspor ke assets/Rainissa/glb/pintu.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "pintu.glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai: pintu.glb diekspor ke", folder_glb)
