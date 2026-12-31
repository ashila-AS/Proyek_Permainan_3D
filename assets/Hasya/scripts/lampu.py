import bpy

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

def mat(name, color, metallic=0.0, roughness=0.4, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = emission
    return m

def cyl(name, loc, radius, depth, material, vertices=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    b = o.modifiers.new("Rounded edge", "BEVEL")
    b.width = 0.006
    b.segments = 3
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=b.name)
    return o

black = mat("Recessed dark bronze", (0.035, 0.045, 0.052), 0.55, 0.3)
brass = mat("Muted brass trim", (0.48, 0.32, 0.12), 0.72, 0.27)
opal = mat("Warm opal diffuser", (0.96, 0.72, 0.38), 0.0, 0.24, 0.45)
cyl("Ceiling housing", (0, 0, 0.055), 0.115, 0.11, black)
cyl("Brass bezel", (0, 0, 0.012), 0.102, 0.024, brass)
cyl("Recessed aperture", (0, 0, -0.002), 0.086, 0.018, black)
cyl("Opal lens", (0, 0, -0.012), 0.061, 0.012, opal)
root = bpy.data.objects.new("Lampu Plafon | Root", None)
bpy.context.scene.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
    if o is not root:
        o.location.z += 0.018
        o.parent = root

