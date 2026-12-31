"""
Pedestal putih setengah tinggi normal.
Jalankan di file Blender baru: Scripting > Open > Run Script.
"""
import os
import math
import bpy

NAMA_FILE = "pedestral_mini"
TINGGI = 0.5           # tinggi total (meter)
LEBAR = DALAM = 0.58   # sama untuk kedua pedestal

# kosongkan mesh lama (termasuk Cube bawaan) agar tidak ikut terekspor
for lama in list(bpy.context.scene.objects):
    if lama.type == 'MESH':
        bpy.data.objects.remove(lama, do_unlink=True)

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, TINGGI / 2))
obj = bpy.context.object
obj.name = NAMA_FILE
obj.scale = (LEBAR, DALAM, TINGGI)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

mat = bpy.data.materials.new("Putih_Pedestal")
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.8, 0.79, 0.77, 1)
bsdf.inputs["Roughness"].default_value = 0.6
mat.diffuse_color = (0.8, 0.79, 0.77, 1)
obj.data.materials.append(mat)

tepi = obj.modifiers.new("Tepi_Halus", "BEVEL")
tepi.width = 0.005
tepi.segments = 2

# ------------------------------------------------------------------
# Ekspor GLB
# ------------------------------------------------------------------
folder_glb = r"C:\Users\ashila\Documents\Politeknik Negeri Bandung\Komputer Grafik\Proyek_Permainan_3D\assets\Ashila\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, NAMA_FILE + ".glb"),
    export_format='GLB',
    use_selection=True,
    export_apply=True,
)
print("Selesai:", os.path.join(folder_glb, NAMA_FILE + ".glb"))
