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
import math

def material(name, color, metallic=0, roughness=.4):
    mat=bpy.data.materials.new(name); mat.diffuse_color=(*color,1); mat.use_nodes=True
    p=mat.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic; p.inputs["Roughness"].default_value=roughness
    return mat

wood=material("Bingkai | kayu gelap",(.19,.075,.027),.08,.3)
face=material("Muka jam | gading",(.91,.84,.67),0,.65)
ink=material("Jarum dan indeks | hitam",(.025,.03,.035),.45,.28)
gold=material("Aksen kuningan",(.68,.43,.12),.75,.23)
col=bpy.data.collections.new("Jam dinding"); bpy.context.scene.collection.children.link(col)

def put(obj,name,mat):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj); obj.name=name; obj.data.materials.append(mat); return obj

def disk(name, radius, depth, y, mat, bevel=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth,
        location=(0,y,0), rotation=(math.pi/2,0,0))
    obj=put(bpy.context.object,name,mat)
    if bevel:
        mod=obj.modifiers.new("Tepi halus","BEVEL"); mod.width=bevel; mod.segments=3
        obj.modifiers.new("Normal sudut","WEIGHTED_NORMAL")
    return obj

disk("Bingkai jam",.56,.13,0,wood,.025)
disk("Muka jam",.475,.025,-.079,face,.008)
def bar(name, start_radius, length, angle, width, depth, y, mat):
    ux = math.sin(angle)
    uz = math.cos(angle)
    px = math.cos(angle)
    pz = -math.sin(angle)
    half_width = width * .5
    inner_x = math.sin(angle) * start_radius
    inner_z = math.cos(angle) * start_radius
    outer_radius = start_radius + length
    outer_x = math.sin(angle) * outer_radius
    outer_z = math.cos(angle) * outer_radius
    vertices = []
    for y_pos in (y - depth * .5, y + depth * .5):
        vertices.extend((
            (inner_x + px * half_width, y_pos, inner_z + pz * half_width),
            (inner_x - px * half_width, y_pos, inner_z - pz * half_width),
            (outer_x - px * half_width, y_pos, outer_z - pz * half_width),
            (outer_x + px * half_width, y_pos, outer_z + pz * half_width),
        ))
    faces = ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))
    mesh = bpy.data.meshes.new(name + " Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj

for i in range(12):
    angle = 2 * math.pi * i / 12
    major = (i % 3 == 0)
    length = .078 if major else .055
    width = .016 if major else .010
    bar("Indeks jam" if major else "Indeks jam kecil", .475 - .038 - length, length, angle, width, .012, -.101, ink)

hour_length = .24
bar("Jarum jam", 0, hour_length, 0, .035, .018, -.118, ink)
minute_length = .34
minute_angle = math.radians(30)
bar("Jarum menit", 0, minute_length, minute_angle, .022, .014, -.134, gold)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=(0, -.15, 0))
hub = put(bpy.context.object, "Poros jarum", gold)
hub.scale = (.045, .025, .045)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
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