import bpy
from mathutils import Vector

if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def _remove_collection_tree(collection):
    for child in list(collection.children):
        collection.children.unlink(child)
        _remove_collection_tree(child)
    if collection.users == 0:
        bpy.data.collections.remove(collection)

for _child in list(bpy.context.scene.collection.children):
    bpy.context.scene.collection.children.unlink(_child)
    _remove_collection_tree(_child)
for _material in list(bpy.data.materials):
    if _material.users == 0:
        bpy.data.materials.remove(_material)
for _blocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    for _block in list(_blocks):
        if _block.users == 0:
            _blocks.remove(_block)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

def material(name, color, roughness=0.42):
    mat=bpy.data.materials.new(name); mat.diffuse_color=(*color,1); mat.use_nodes=True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*color,1)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=roughness
    return mat

wood=material("Kayu meja | walnut",(.28,.13,.055),.32)
dark=material("Penguat | logam gelap",(.075,.08,.085),.55)
col=bpy.data.collections.new("Meja pindahan"); bpy.context.scene.collection.children.link(col)

def box(name, loc, dims, mat, bevel=.015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); obj=bpy.context.object
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj); obj.name=name; obj.dimensions=dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); obj.data.materials.append(mat)
    if bevel:
        mod=obj.modifiers.new("Tepi membulat", "BEVEL"); mod.width=bevel; mod.segments=2
        obj.modifiers.new("Normal sudut", "WEIGHTED_NORMAL")
    return obj

box("Papan meja",(0,0,.77),(1.45,.88,.10),wood,.025)
for x in (-.59,.59):
    for y in (-.31,.31):
        box("Kaki meja",(x,y,.37),(.11,.11,.74),wood,.018)

box("Balok pengikat depan",(0,-.31,.68),(1.18,.065,.09),dark,.012)
box("Balok pengikat belakang",(0,.31,.68),(1.18,.065,.09),dark,.012)
box("Balok pengikat kiri",(-.59,0,.68),(.065,.56,.09),dark,.012)
box("Balok pengikat kanan",(.59,0,.68),(.065,.56,.09),dark,.012)

def finalize_asset():
    for obj in list(col.objects):
        if obj.type == "MESH":
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            for modifier in list(obj.modifiers):
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            obj.select_set(False)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = []
    for obj in list(col.objects):
        evaluated = obj.evaluated_get(depsgraph)
        corners.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)
    min_x = min(point.x for point in corners)
    max_x = max(point.x for point in corners)
    min_y = min(point.y for point in corners)
    max_y = max(point.y for point in corners)
    min_z = min(point.z for point in corners)
    pivot = Vector(((min_x + max_x) * 0.5, (min_y + max_y) * 0.5, min_z))
    for obj in list(col.objects):
        obj.location -= pivot

    root = bpy.data.objects.new(col.name + " | Root", None)
    col.objects.link(root)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    for obj in list(col.objects):
        if obj is root:
            continue
        world_matrix = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = world_matrix

finalize_asset()