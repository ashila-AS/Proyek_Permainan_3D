import math
import os

import bmesh
import bpy
from mathutils import Matrix


NAMA_FILE = "papan_info_metacarpal"
JUDUL = "TULANG TELAPAK TANGAN\n(METACARPAL)"
KETERANGAN = "Tulang kecil memanjang dengan ujung sedikit membulat."


# ============================================================
# UKURAN (meter)
# ============================================================
PED_D = 0.58          # kedalaman pedestal di pedestral.py
PANEL_L = 0.40        # lebar papan info
PANEL_T = 0.28        # tinggi papan info
PANEL_TEBAL = 0.012   # tebal papan info
TINGGI_PAPAN = 0.74   # tinggi titik tengah papan dari lantai


# ============================================================
# BERSIHKAN SCENE
# ============================================================
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for kumpulan in (bpy.data.meshes, bpy.data.materials, bpy.data.images,
                 bpy.data.curves):
    for data in list(kumpulan):
        if data.users == 0:
            kumpulan.remove(data)


# ============================================================
# MATERIAL DAN OBJEK
# ============================================================
def buat_material(nama, warna, kasar=0.5, logam=0.0, gambar=None):
    mat = bpy.data.materials.new(nama)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = warna
    bsdf.inputs["Roughness"].default_value = kasar
    bsdf.inputs["Metallic"].default_value = logam
    if gambar:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = gambar
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mat.node_tree.nodes.active = tex
    mat.diffuse_color = warna
    return mat


def pasang(nama, mesh, mat):
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(nama, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def buat_balok(nama, lebar, dalam, bawah, atas, mat, sudut=0.008):
    """Balok bersudut tumpul. bawah dan atas berupa fungsi tinggi terhadap y."""
    verts = []
    for tinggi in (bawah, atas):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            py = y * dalam / 2
            verts.append((x * lebar / 2, py, tinggi(py)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    bm = bmesh.new()
    titik = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([titik[i] for i in f])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=sudut, segments=3,
                    profile=0.5, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # UV kotak supaya tekstur beton tidak melar
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        sumbu = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != sumbu]
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = (co[a] + 0.5, co[b])
    mesh = bpy.data.meshes.new(nama)
    bm.to_mesh(mesh)
    bm.free()
    return pasang(nama, mesh, mat)


mat_rangka = buat_material("M_Rangka", (0.42, 0.43, 0.45, 1), 0.35, 0.8)
mat_muka = buat_material("M_Muka", (0.80, 0.78, 0.72, 1), 0.7)
mat_tinta = buat_material("M_Tinta", (0.012, 0.010, 0.008, 1), 0.8)
mat_aksen = buat_material("M_Aksen", (0.16, 0.055, 0.018, 1), 0.7)


# ============================================================
# PAPAN INFO (posisinya pas di sisi depan pedestal)
# ============================================================
# Semua isi papan dibuat datar dulu, lalu ditegakkan bersama-sama
TEMPELKAN = (Matrix.Translation((0, -PED_D / 2 - PANEL_TEBAL / 2, TINGGI_PAPAN))
             @ Matrix.Rotation(math.radians(90), 4, 'X'))


def lembar(nama, lebar, tinggi, z0, z1, mat, cx=0.0, cy=0.0, sudut=0.002):
    obj = buat_balok(nama, lebar, tinggi, lambda y: z0, lambda y: z1, mat, sudut)
    obj.data.transform(Matrix.Translation((cx, cy, 0)))
    obj.data.transform(TEMPELKAN)
    return obj


muka_z = PANEL_TEBAL / 2 + 0.002
lembar("Papan_Rangka", PANEL_L, PANEL_T,
       -PANEL_TEBAL / 2, PANEL_TEBAL / 2, mat_rangka, sudut=0.003)
lembar("Papan_Muka", PANEL_L - 0.014, PANEL_T - 0.014,
       PANEL_TEBAL / 2 - 0.001, muka_z, mat_muka, sudut=0.0005)


# ============================================================
# TULISAN
# ============================================================
def buat_teks(isi, ukuran, lebar, tebal=0.0):
    """Membuat mesh tulisan datar, pojok kiri atas berada di (0, 0)."""
    kurva = bpy.data.curves.new("Teks", 'FONT')
    kurva.body = isi
    kurva.size = ukuran
    kurva.space_line = 1.15
    kurva.align_x = 'CENTER'
    kurva.resolution_u = 6
    kurva.text_boxes[0].width = lebar
    sementara = bpy.data.objects.new("Teks", kurva)
    bpy.context.collection.objects.link(sementara)
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(sementara.evaluated_get(deps))
    bpy.data.objects.remove(sementara)
    bpy.data.curves.remove(kurva)
    # Huruf tebal: salinan tulisan digeser sedikit, lalu digabung
    if tebal:
        bm = bmesh.new()
        for i, geser in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
            salinan = mesh.copy()
            salinan.transform(Matrix.Translation(
                (geser * ukuran * tebal, 0, i * 0.00002)))
            bm.from_mesh(salinan)
            bpy.data.meshes.remove(salinan)
        bm.to_mesh(mesh)
        bm.free()
    atas = max(v.co.y for v in mesh.vertices)
    mesh.transform(Matrix.Translation((0, -atas, 0)))
    return mesh


def tulis(nama, isi, ukuran, x, y, lebar, mat, tebal=0.0):
    """Menulis di panel. Mengembalikan posisi bawah tulisan."""
    mesh = buat_teks(isi, ukuran, lebar, tebal)
    bawah = y + min(v.co.y for v in mesh.vertices)
    mesh.transform(Matrix.Translation((x, y, muka_z + 0.0005)))
    mesh.transform(TEMPELKAN)
    pasang(nama, mesh, mat)
    return bawah


tepi = PANEL_L / 2 - 0.022
lebar_penuh = 2 * tepi


def tinggi_teks(isi, ukuran, tebal=0.0):
    mesh = buat_teks(isi, ukuran, lebar_penuh, tebal)
    h = -min(v.co.y for v in mesh.vertices)
    bpy.data.meshes.remove(mesh)
    return h


# Nama, garis, dan keterangan diletakkan tepat di tengah panel
UKURAN_NAMA, UKURAN_KET, JARAK = 0.0255, 0.019, 0.022
h_nama = tinggi_teks(JUDUL, UKURAN_NAMA, 0.022)
h_ket = tinggi_teks(KETERANGAN, UKURAN_KET, 0.006)
atas = (h_nama + h_ket + 2 * JARAK) / 2

y = tulis("Judul", JUDUL, UKURAN_NAMA, -tepi, atas, lebar_penuh, mat_tinta, 0.022)
lembar("Garis", 0.13, 0.0025, muka_z - 0.0005, muka_z + 0.0005,
       mat_aksen, cy=y - JARAK, sudut=0.0005)
tulis("Keterangan", KETERANGAN, UKURAN_KET, -tepi, y - 2 * JARAK, lebar_penuh,
      mat_tinta, 0.006)
