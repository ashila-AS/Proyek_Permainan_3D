import bpy
import bmesh
import os

# 1. Bersihkan scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# 2. Import wall_cream_2m.glb
file_sumber = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\external\wall_cream_2m.glb"
bpy.ops.import_scene.gltf(filepath=file_sumber)

# 3. Tinggi batas potong dari lantai (dalam meter)
# Bagian DI BAWAH angka ini akan dihapus, bagian DI ATASnya tetap utuh
batas_potong_z = 2.48

for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bm = bmesh.new()
    bm.from_mesh(obj.data)

    # Potong mesh pada bidang Z = batas_potong_z dan buang bagian bawahnya
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        plane_co=(0.0, 0.0, batas_potong_z),
        plane_no=(0.0, 0.0, 1.0),
        clear_inner=True,   # buang bagian bawah
        clear_outer=False,  # simpan bagian atas (krem + lis plafon)
    )

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

# 4. Ekspor hasil potongan ke assets/Rainissa/glb/wall_cream_atas_2m.glb
folder_glb = r"C:\C\Hush Hour\Proyek_Permainan_3D\assets\Rainissa\glb"
os.makedirs(folder_glb, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(folder_glb, "wall_cream_atas_2m.glb"),
    export_format='GLB',
    export_apply=True,
)
print("Selesai: wall_cream_atas_2m.glb diekspor ke", folder_glb)
