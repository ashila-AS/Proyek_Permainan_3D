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
def mat(name,color,metallic=0,rough=.4):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1); p.inputs["Metallic"].default_value=metallic; p.inputs["Roughness"].default_value=rough; return m
black=mat("Logam hitam doff",(.025,.032,.04),.55,.3); brass=mat("Kuningan",(.82,.58,.2),.75,.22); opal=mat("Kaca opal",(.95,.72,.36),.1,.22)
col=bpy.data.collections.new("Lampu dinding"); bpy.context.scene.collection.children.link(col)
def put(o,n,m,edge=0):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); o.name=n; o.data.materials.append(m)
    if edge:
        b=o.modifiers.new("Tepi halus","BEVEL"); b.width=edge; b.segments=2; o.modifiers.new("Normal sudut","WEIGHTED_NORMAL")
    return o
def cyl(n,loc,r,depth,m,rot=(0,0,0),edge=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=loc,rotation=rot); return put(bpy.context.object,n,m,edge)
def sphere(n,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc); o=put(bpy.context.object,n,m); o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for p in o.data.polygons:p.use_smooth=True
    return o
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.04,1.65)); o=put(bpy.context.object,"Pelat dinding",black,.035); o.dimensions=(.24,.07,.42); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for z in (1.52,1.78): cyl("Sekrup pelat",(0,-.003,z),.025,.012,brass,(1.5708,0,0),.003)
cyl("Lengan lampu",(0,-.19,1.72),.035,.40,brass,(1.5708,0,0),.008)
sphere("Sambungan lengan",(0,-.34,1.72),(.07,.07,.07),brass)
cyl("Dudukan kap",(0,-.39,1.72),.06,.14,black,(1.5708,0,0),.01)
bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.22,radius2=.09,depth=.22,location=(0,-.5,1.58)); put(bpy.context.object,"Kap lampu",black,.008)
sphere("Bohlam opal",(0,-.5,1.46),(.09,.10,.070),opal)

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