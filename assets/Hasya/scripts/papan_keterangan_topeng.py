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

JUDUL_MUSEUM = "KOLEKSI HUSH HOUR"
NAMA_KARYA = "Topeng"

def mat(name,color):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*color,1); return m
wood=mat("Kayu walnut",(.22,.095,.035)); paper=mat("Panel krem",(.83,.75,.58)); ink=mat("Tinta gelap",(.035,.04,.045))
col=bpy.data.collections.new("Papan keterangan"); bpy.context.scene.collection.children.link(col)
def put(o,n,m):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); o.name=n; o.data.materials.append(m); return o
def box(n,loc,dim,m,edge):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=put(bpy.context.object,n,m); o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new("Tepi halus","BEVEL"); b.width=edge; b.segments=2; o.modifiers.new("Normal sudut","WEIGHTED_NORMAL"); return o
def label(body,z,size,name):
    d=bpy.data.curves.new(name,"FONT"); d.body=body; d.size=size; d.align_x="CENTER"; d.extrude=.0008
    o=bpy.data.objects.new(name,d); col.objects.link(o); o.location=(0,-.056,z); o.rotation_euler=(1.5707963,0,0); o.data.materials.append(ink)
box("Papan dasar",(0,0,1.35),(.9,.07,.58),wood,.025)
box("Panel informasi",(0,-.041,1.35),(.79,.018,.47),paper,.008)

box("Tiang penyangga",(0,.0,.59),(.085,.065,.98),wood,.012)
box("Kaki alas",(0,0,.075),(.48,.34,.15),wood,.025)
label(JUDUL_MUSEUM,1.40,.070,"Judul museum")
label(NAMA_KARYA,1.25,.090,"Nama karya")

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