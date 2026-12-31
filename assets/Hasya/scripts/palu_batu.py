import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, noise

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

random.seed(7)

# Ukuran luar bingkai (meter)
LEBAR, TINGGI, TEBAL_BINGKAI = 1.60, 1.25, 0.20
SKALA = LEBAR / 5.41

def mat(name, color, metallic=0.0, roughness=0.45, grain=0.0, scale=30.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nt = m.node_tree; p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic; p.inputs["Roughness"].default_value = roughness
    if grain:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 8
        ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
        e[0].position = .35; e[0].color = (*[c * .55 for c in color], 1)
        e[1].position = .68; e[1].color = (*[min(c * 1.35, 1) for c in color], 1)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = grain; bump.inputs["Distance"].default_value = .015
        nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m
white=mat("Putih bingkai",(.8,.8,.8)); paper=mat("Latar putih",(.9,.9,.9),0,.9)
stone=mat("Batu andesit",(.19,.19,.18),0,.75,.8,30)
wood=mat("Kayu",(.23,.10,.035),0,.65,.5,37)
rope=mat("Tali ikat",(.45,.29,.12),0,.85,.6,101)
col=bpy.data.collections.new("Palu batu"); bpy.context.scene.collection.children.link(col)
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

def link(name, bm, material, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for f in me.polygons: f.use_smooth = smooth
    return put(bpy.data.objects.new(name, me), name, material)

def rock(name, points, material, jitter=0.02, cuts=2, smooth=False):
    """Batu pecah: convex hull dari titik, dipecah lalu diacak."""
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in points]
    bmesh.ops.convex_hull(bm, input=verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    bm.normal_update()
    for v in bm.verts:
        n = noise.noise(v.co * 7.0)
        v.co += v.normal * (n * jitter * 1.6 + random.uniform(-jitter, jitter) * 0.35)
    return link(name, bm, material, smooth)


def loft(name, path, material, sides=20, squash=1.0, smooth=True):
    """Tabung mengikuti path [(x, y, z, radius), ...]."""
    bm = bmesh.new()
    pts = [Vector(p[:3]) for p in path]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(t).normalized()
        r = path[i][3]
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + side * math.cos(a) * r + up * math.sin(a) * r * squash))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return link(name, bm, material, smooth)


def lashing(name, center, axis, radius, turns, width, material, thick=0.022):
    """Lilitan tali melingkari gagang searah axis."""
    c = Vector(center)
    a = Vector(axis).normalized()
    u = a.orthogonal().normalized()
    v = a.cross(u)
    n = int(turns * 24)
    path = []
    for i in range(n + 1):
        t = i / n
        ang = t * turns * 2 * math.pi
        p = c + a * (t - 0.5) * width + (u * math.cos(ang) + v * math.sin(ang)) * radius
        path.append((p.x, p.y, p.z, thick))
    return loft(name, path, material, sides=8)


# Bingkai berdiri menghadap depan (-Y), sisi bawah di Z = 0
TEGAK = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(SKALA, 4)
def tegakkan(objs, atur=Matrix.Identity(4)):
    for o in objs:
        o.data.transform(TEGAK @ atur @ o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)

# ---------------------------------------------------------------- kanvas + bingkai
W, H = 5.41, TINGGI / SKALA
box("Kanvas",(0,.009,0),(LEBAR-.06,.018,TINGGI-.06),paper,.003)

def frame():
    profile = [
        (0.000, 0.000), (0.000, 0.110), (0.025, 0.150), (0.080, 0.215),
        (0.170, 0.270), (0.260, 0.285), (0.335, 0.260), (0.380, 0.215),
        (0.395, 0.150), (0.420, 0.150), (0.440, 0.205), (0.475, 0.225),
        (0.510, 0.200), (0.525, 0.145), (0.590, 0.135), (0.605, 0.175),
        (0.630, 0.190), (0.655, 0.170), (0.670, 0.110), (0.670, 0.000),
    ]
    bm = bmesh.new()
    rings = []
    for d, z in profile:
        d *= TEBAL_BINGKAI / SKALA / 0.67
        x, y = W / 2 - d, H / 2 - d
        rings.append([bm.verts.new(c) for c in ((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))])
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], a[j], b[j], b[k]))
    return link("Bingkai", bm, white)

tegakkan([frame()])
sudah = set(col.objects)

# ---------------------------------------------------------------- 3. palu batu
handle = loft("Gagang palu", [
    (-0.68, -0.02, 0.085, 0.070), (-0.62, -0.02, 0.085, 0.078), (-0.35, 0.00, 0.085, 0.056),
    (0.05, 0.01, 0.085, 0.060), (0.35, 0.00, 0.085, 0.066), (0.66, 0.00, 0.085, 0.060),
], wood, squash=0.85)

head_pts = []
for i in range(70):
    z = 1 - 2 * (i + 0.5) / 70
    r = math.sqrt(1 - z * z)
    a = i * 2.39996
    head_pts.append((0.43 + 0.17 * r * math.cos(a), 0.32 * r * math.sin(a), 0.15 + 0.14 * z))
head = rock("Kepala batu", head_pts, stone, jitter=0.018, cuts=1)

tali_palu = [
    lashing("Ikat palu depan", (0.23, 0, 0.085), (1, 0, 0), 0.075, 4, 0.11, rope),
    lashing("Ikat palu ujung", (0.62, 0, 0.085), (1, 0, 0), 0.072, 3, 0.08, rope),
]
for sx in (-1, 1):
    tali_palu.append(loft("Tali silang", [
        (0.43 - 0.19 * sx, -0.07, 0.17, 0.022), (0.43 - 0.08 * sx, -0.035, 0.30, 0.022),
        (0.43 + 0.08 * sx, 0.035, 0.30, 0.022), (0.43 + 0.19 * sx, 0.07, 0.17, 0.022),
    ], rope, sides=8))

atur = Matrix.Translation((0, 0.04, 0)) @ Matrix.Rotation(math.radians(8), 4, "Z") @ Matrix.Scale(2.4, 4)
bpy.context.view_layer.update()
tegakkan([o for o in col.objects if o not in sudah], atur)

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
    bpy.context.view_layer.update()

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