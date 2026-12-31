import bpy

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

def mat(name, color, metallic=0.0, roughness=0.4):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    return m

def box(name, loc, dims, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Polished edge", "BEVEL")
        b.width = bevel
        b.segments = 4
        w = o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=b.name)
        bpy.ops.object.modifier_apply(modifier=w.name)
    return o

def tapered_base(name, z0, z1, width0, depth0, width1, depth1, material):
    verts = [
        (-width0 / 2, -depth0 / 2, z0), (width0 / 2, -depth0 / 2, z0),
        (width0 / 2, depth0 / 2, z0), (-width0 / 2, depth0 / 2, z0),
        (-width1 / 2, -depth1 / 2, z1), (width1 / 2, -depth1 / 2, z1),
        (width1 / 2, depth1 / 2, z1), (-width1 / 2, depth1 / 2, z1)
    ]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name + " mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    b = o.modifiers.new("Sculpted bevel", "BEVEL")
    b.width = 0.025
    b.segments = 4
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=b.name)
    return o

stone = mat("Honed warm gray marble", (0.68, 0.66, 0.60), 0.0, 0.28)
walnut = mat("Light warm walnut", (0.34, 0.23, 0.15), 0.08, 0.32)
bronze = mat("Fine antique bronze", (0.38, 0.27, 0.14), 0.72, 0.22)
shadow = mat("Medium brown inset", (0.22, 0.15, 0.10), 0.04, 0.36)

box("Broad bronze foot line", (0, 0, 0.0175), (1.02, 0.70, 0.035), bronze, 0.009)
box("Walnut base plinth", (0, 0, 0.095), (1.08, 0.74, 0.15), walnut, 0.035)
box("Lower inset base panel", (0, -0.375, 0.14), (0.68, 0.018, 0.075), shadow, 0.012)
tapered_base("Tapered sculpted pedestal", 0.205, 0.69, 0.62, 0.40, 0.88, 0.62, walnut)
box("Front central bronze inlay", (0, -0.327, 0.45), (0.026, 0.012, 0.38), bronze, 0.005)
box("Upper shoulder plinth", (0, 0, 0.72), (0.94, 0.68, 0.12), walnut, 0.028)
box("Shoulder bronze reveal", (0, -0.002, 0.785), (0.92, 0.66, 0.018), bronze, 0.005)
box("Oversized marble display top", (0, 0, 0.86), (2.15, 1.34, 0.13), stone, 0.035)
box("Inset walnut perimeter", (0, 0, 0.93), (2.04, 1.23, 0.018), walnut, 0.018)
box("Flat archival display surface", (0, 0, 0.941), (1.98, 1.17, 0.018), stone, 0.012)
box("Front bronze pinstripe", (0, -0.659, 0.86), (2.08, 0.012, 0.018), bronze, 0.004)
box("Back bronze pinstripe", (0, 0.659, 0.86), (2.08, 0.012, 0.018), bronze, 0.004)
box("Left bronze pinstripe", (-1.066, 0, 0.86), (0.012, 1.31, 0.018), bronze, 0.004)
box("Right bronze pinstripe", (1.066, 0, 0.86), (0.012, 1.31, 0.018), bronze, 0.004)
for x in (-0.99, 0.99):
    for y in (-0.59, 0.59):
        box("Bronze corner cap", (x, y, 0.943), (0.065, 0.065, 0.012), bronze, 0.012)

bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
bpy.context.object.name = "Meja Pajang"
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")

