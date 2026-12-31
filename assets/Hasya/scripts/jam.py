import bpy
import math

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = "METRIC"

def mat(name, color, metallic=0.0, rough=0.4, alpha=1.0, aged=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, alpha)
    m.metallic, m.roughness = metallic, rough
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    p.inputs["Alpha"].default_value = alpha
    if alpha < 1 and hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    if aged:  # serat kayu / noda usia
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        scale = nt.nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = (22, 22, 2.5)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0.35, (*[c * 0.6 for c in color], 1)
        e[1].position, e[1].color = 0.68, (*[c * 1.35 for c in color], 1)
        nt.links.new(geo.outputs["Position"], scale.inputs[0])
        nt.links.new(scale.outputs[0], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    return m

wood = mat("Mahoni tua", (0.115, 0.038, 0.016), 0.0, 0.28, aged=True)
trim = mat("Walnut ukir", (0.19, 0.082, 0.032), 0.0, 0.3, aged=True)
dark = mat("Cekungan gelap", (0.035, 0.014, 0.008), 0.0, 0.5)
brass = mat("Kuningan tua", (0.45, 0.30, 0.10), 0.85, 0.32)
ivory = mat("Gading kusam", (0.72, 0.63, 0.44), 0.0, 0.5)
ink = mat("Tinta angka", (0.02, 0.015, 0.01), 0.0, 0.6)
glass = mat("Kaca", (0.35, 0.42, 0.42), 0.0, 0.05, alpha=0.14)

def finish(o, name, material, bevel=0.0):
    o.name = name
    o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = bevel, 3
    return o

def box(name, loc, dims, material, bevel=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, material, bevel)

def cyl(name, loc, r, depth, material, front=False):
    rot = (math.pi / 2, 0, 0) if front else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=depth, location=loc, rotation=rot)
    return finish(bpy.context.object, name, material, min(0.004, depth / 4))

def ball(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    o = bpy.context.object
    o.scale = scale
    return finish(o, name, material)

def ring(name, loc, major, minor, material):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=(math.pi / 2, 0, 0))
    return finish(bpy.context.object, name, material)

def curve(name, pts, thick, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.use_fill_caps = "3D", thick, True
    s = data.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, co in zip(s.points, pts):
        p.co = (*co, 1)
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    return o

def column(x, y, z0, z1, r):
    cyl("Kolom", (x, y, (z0 + z1) / 2), r * 0.72, z1 - z0, trim)
    for turn in (0, math.pi):  # ulir ganda
        pts = []
        for i in range(161):
            t = i / 160
            a = t * math.tau * 4 + turn
            pts.append((x + r * 0.72 * math.cos(a), y + r * 0.72 * math.sin(a), z0 + (z1 - z0) * t))
        curve("Ulir", pts, r * 0.28, trim)
    for z in (z0, z1):
        cyl("Cincin kolom", (x, y, z), r * 1.35, 0.028, brass)

# Kaki dan alas
for x in (-0.37, 0.37):
    for y in (-0.18, 0.18):
        ball("Kaki bulat", (x, y, 0.05), (0.065, 0.065, 0.05), dark)
box("Plint", (0, 0, 0.13), (0.90, 0.50, 0.09), wood, 0.025)
box("Alas", (0, 0, 0.35), (0.76, 0.42, 0.36), wood, 0.015)
box("Panel alas", (0, -0.215, 0.35), (0.54, 0.02, 0.24), trim, 0.02)
box("Panel dalam", (0, -0.23, 0.35), (0.44, 0.012, 0.16), wood, 0.012)
ring("Medali alas", (0, -0.24, 0.35), 0.055, 0.009, brass)
ball("Inti medali", (0, -0.24, 0.35), (0.022, 0.012, 0.022), brass)
box("Lis alas 1", (0, 0, 0.55), (0.80, 0.45, 0.045), trim, 0.016)
box("Lis alas 2", (0, 0, 0.59), (0.70, 0.40, 0.04), dark, 0.012)

# Badan berongga
box("Punggung", (0, 0.15, 1.23), (0.56, 0.03, 1.26), dark)
for x in (-0.265, 0.265):
    box("Sisi badan", (x, 0, 1.23), (0.05, 0.33, 1.26), wood)
    column(x * 1.02, -0.19, 0.66, 1.79, 0.034)
box("Pintu bawah", (0, -0.175, 0.67), (0.50, 0.04, 0.12), wood)
box("Pintu atas", (0, -0.175, 1.79), (0.50, 0.04, 0.12), wood)
for x in (-0.20, 0.20):
    box("Bingkai pintu", (x, -0.175, 1.23), (0.08, 0.04, 1.02), wood)
    box("Lis kaca tegak", (x * 0.82, -0.198, 1.23), (0.012, 0.012, 1.0), brass, 0.003)
for z in (0.735, 1.725):
    box("Lis kaca datar", (0, -0.198, z), (0.34, 0.012, 0.012), brass, 0.003)
box("Kaca pintu", (0, -0.17, 1.23), (0.32, 0.006, 1.0), glass, 0)
ball("Kenop pintu", (0.21, -0.21, 1.23), (0.018, 0.018, 0.018), brass)

# Pendulum dan bandul pemberat (di dalam badan)
box("Batang pendulum", (0, -0.04, 1.36), (0.014, 0.01, 0.90), brass, 0.002)
cyl("Piringan pendulum", (0, -0.05, 0.89), 0.11, 0.025, brass, True)
ring("Lingkar pendulum", (0, -0.065, 0.89), 0.082, 0.007, brass)
for x, z in ((-0.11, 1.33), (0.11, 1.18)):
    box("Rantai", (x, 0.06, (z + 1.83) / 2), (0.006, 0.006, 1.83 - z), brass, 0)
    cyl("Pemberat", (x, 0.06, z - 0.13), 0.042, 0.27, brass)

# Lis pinggang dan kepala jam
box("Lis pinggang 1", (0, 0, 1.875), (0.68, 0.40, 0.04), dark, 0.012)
box("Lis pinggang 2", (0, 0, 1.915), (0.80, 0.46, 0.045), trim, 0.018)
box("Kepala jam", (0, 0.01, 2.22), (0.70, 0.40, 0.57), wood, 0.015)
for x in (-0.345, 0.345):
    column(x, -0.215, 1.97, 2.47, 0.033)
box("Pelat dial", (0, -0.20, 2.215), (0.54, 0.03, 0.52), brass, 0.012)
for x in (-0.215, 0.215):
    for z in (2.01, 2.42):
        ring("Ukiran sudut", (x, -0.217, z), 0.028, 0.006, trim)
        ball("Titik sudut", (x, -0.217, z), (0.012, 0.008, 0.012), trim)

cz = 2.215
ring("Bezel", (0, -0.222, cz), 0.232, 0.014, brass)
cyl("Lingkar angka", (0, -0.22, cz), 0.222, 0.014, ivory, True)
cyl("Tengah dial", (0, -0.228, cz), 0.138, 0.008, brass, True)
ring("Lis tengah", (0, -0.232, cz), 0.138, 0.004, dark)
for i in range(60):
    a = math.tau * i / 60
    t = box("Garis menit", (math.sin(a) * 0.209, -0.229, cz + math.cos(a) * 0.209),
            (0.006 if i % 5 == 0 else 0.0025, 0.003, 0.016), ink, 0)
    t.rotation_euler[1] = a
for i, n in enumerate(("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
    a = math.tau * i / 12
    bpy.ops.object.text_add(location=(math.sin(a) * 0.172, -0.229, cz + math.cos(a) * 0.172), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.data.body, o.data.size, o.data.extrude = n, 0.036, 0.001
    o.data.align_x = o.data.align_y = "CENTER"
    finish(o, "Angka " + n, ink)

def hand(name, deg, length, width, y):  # jarum berpangkal di poros, jam 10:10
    a, mid = math.radians(deg), length / 2 - 0.02
    o = box(name, (math.sin(a) * mid, y, cz + math.cos(a) * mid), (width, 0.006, length), dark, 0.002)
    o.rotation_euler[1] = a
    ring(name + " hias", (math.sin(a) * length * 0.62, y, cz + math.cos(a) * length * 0.62), width * 1.3, 0.004, dark)

hand("Jarum jam", 305, 0.125, 0.014, -0.244)
hand("Jarum menit", 60, 0.185, 0.009, -0.254)
cyl("Poros", (0, -0.262, cz), 0.018, 0.016, brass, True)

# Mahkota: cornice, leher angsa, tiga finial
box("Cornice 1", (0, 0, 2.53), (0.76, 0.44, 0.05), dark, 0.014)
box("Cornice 2", (0, 0, 2.575), (0.86, 0.50, 0.05), trim, 0.022)
box("Lis emas", (0, -0.253, 2.56), (0.80, 0.008, 0.01), brass, 0.002)
for side in (-1, 1):
    pts = []
    for i in range(31):
        t = i / 30
        pts.append((side * (0.39 - 0.31 * t), -0.20, 2.61 + 0.17 * (3 * t * t - 2 * t * t * t)))
    curve("Leher angsa", pts, 0.032, trim)
    ring("Gulungan", (side * 0.08, -0.20, 2.75), 0.035, 0.018, trim)
    ball("Mata gulungan", (side * 0.08, -0.21, 2.75), (0.017, 0.017, 0.017), brass)

for x, z in ((-0.38, 2.60), (0.0, 2.60), (0.38, 2.60)):
    top = z + (0.10 if x == 0 else 0.03)
    box("Dudukan finial", (x, -0.19, (z + top) / 2), (0.07, 0.07, top - z + 0.02), wood)
    ball("Guci finial", (x, -0.19, top + 0.04), (0.035, 0.035, 0.04), brass)
    cyl("Leher finial", (x, -0.19, top + 0.085), 0.012, 0.04, brass)
    ball("Puncak finial", (x, -0.19, top + 0.115), (0.016, 0.016, 0.026), brass)

bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
bpy.context.object.name = "Jam Tua Museum"
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")