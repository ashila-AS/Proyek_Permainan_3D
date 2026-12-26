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

def mat(name, color, metallic=0.0, roughness=0.45):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic; p.inputs["Roughness"].default_value = roughness
    return m
wood=mat("Kayu walnut",(.22,.095,.035),.05,.3); canvas=mat("Langit senja",(.12,.28,.39),0,.85)
gold=mat("Cahaya matahari",(.9,.53,.16),.15,.5); terracotta=mat("Bukit jauh",(.44,.19,.12),0,.75); cream=mat("Bukit depan",(.16,.25,.19))
blue=mat("Bukit tengah",(.12,.22,.25),0,.75)
col=bpy.data.collections.new("Bingkai lukisan"); bpy.context.scene.collection.children.link(col)
def put(o,n,m,edge=0):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); o.name=n
    if m:o.data.materials.append(m)
    if edge:
        b=o.modifiers.new("Tepi halus","BEVEL"); b.width=edge; b.segments=2
        o.modifiers.new("Normal sudut","WEIGHTED_NORMAL")
    return o
def box(n,loc,dim,m,edge=.01):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=put(bpy.context.object,n,m,edge); o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return o
box("Kanvas",(0,0,1.55),(.78,.045,1.05),canvas,.004)
box("Bingkai atas",(0,-.045,2.13),(1.02,.12,.12),wood,.025)
box("Bingkai bawah",(0,-.045,.97),(1.02,.12,.12),wood,.025)
box("Bingkai kiri",(-.45,-.045,1.55),(.12,.12,1.08),wood,.025)
box("Bingkai kanan",(.45,-.045,1.55),(.12,.12,1.08),wood,.025)

bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=(.18,-.079,1.84)); o=put(bpy.context.object,"Matahari senja",gold); o.scale=(.105,.018,.105); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
box("Punggung bukit jauh kiri",(-.20,-.086,1.43),(.55,.022,.26),terracotta,.09)
box("Punggung bukit jauh kanan",(.25,-.087,1.39),(.50,.022,.20),terracotta,.08)
box("Lembah tengah",(.0,-.092,1.23),(.81,.022,.25),blue,.09)
box("Lereng depan",(.0,-.098,1.12),(.81,.022,.20),cream,.055)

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