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

def mat(name, color, metallic=0.0, roughness=0.45, grain=0.0, scale=10.0,
        kontras=.45, serat=(1, 1, 1), bintik=None):
    """Tekstur prosedural: serat = arah tarikan pola, bintik = warna bintik."""
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nt = m.node_tree; p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic; p.inputs["Roughness"].default_value = roughness
    coord = nt.nodes.new("ShaderNodeTexCoord")
    peta = nt.nodes.new("ShaderNodeMapping"); peta.inputs["Scale"].default_value = serat
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 10
    tex.inputs["Roughness"].default_value = .65
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = .36; e[0].color = (*[c * (1 - kontras) for c in color], 1)
    e[1].position = .66; e[1].color = (*[min(c * (1 + kontras), 1) for c in color], 1)
    tengah = ramp.color_ramp.elements.new(.5); tengah.color = (*color, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = grain; bump.inputs["Distance"].default_value = .015
    nt.links.new(coord.outputs["Object"], peta.inputs["Vector"])
    nt.links.new(peta.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    warna = ramp.outputs["Color"]
    if bintik:
        vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = scale * 5
        batas = nt.nodes.new("ShaderNodeMath"); batas.operation = "LESS_THAN"
        batas.inputs[1].default_value = .28
        campur = nt.nodes.new("ShaderNodeMix"); campur.data_type = "RGBA"
        masuk = [s for s in campur.inputs if s.type == "RGBA"]
        masuk[1].default_value = (*bintik, 1)
        nt.links.new(coord.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], batas.inputs[0])
        nt.links.new(batas.outputs[0], campur.inputs[0])
        nt.links.new(warna, masuk[0])
        warna = [s for s in campur.outputs if s.type == "RGBA"][0]
    nt.links.new(warna, p.inputs["Base Color"])
    return m
white=mat("Putih bingkai",(.8,.8,.8),0,.4,.08,30,.03,(.3,3,3))
paper=mat("Latar putih",(.9,.9,.9),0,.9,.12,90,.03)
adze=mat("Batu asah",(.065,.115,.09),0,.2,.12,6,.6,(1,3,1),(.19,.27,.20))
wood=mat("Kayu",(.23,.10,.035),0,.6,.6,9,.65,(.2,4,4))
rope=mat("Tali ikat",(.45,.29,.12),0,.85,1.0,55,.6)

col=bpy.data.collections.new("Kapak pahat"); bpy.context.scene.collection.children.link(col)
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

# ---------------------------------------------------------------- 4. kapak pahat / beliung
haft = loft("Gagang siku", [
    (-0.72, -0.27, 0.085, 0.072), (-0.66, -0.25, 0.085, 0.064), (-0.30, -0.14, 0.085, 0.056),
    (0.08, -0.02, 0.085, 0.062), (0.30, 0.08, 0.085, 0.076), (0.40, 0.18, 0.085, 0.085),
    (0.44, 0.32, 0.085, 0.070),
], wood, squash=0.85)

# beliung persegi: pangkal di kanan, mata tajam miring di kiri-bawah
def beliung():
    bm = bmesh.new()
    sisi = [
        [(0.66, 0.20), (0.67, 0.37)],
        [(0.40, 0.16), (0.40, 0.42)],
        [(0.08, 0.15), (0.07, 0.44)],
        [(-0.09, 0.17), (-0.12, 0.42)],
    ]
    tebal = [0.055, 0.070, 0.060, 0.004]
    rings = []
    for (a, b), t in zip(sisi, tebal):
        z = 0.17
        rings.append([bm.verts.new((a[0], a[1], z - t)), bm.verts.new((b[0], b[1], z - t)),
                      bm.verts.new((b[0], b[1], z + t)), bm.verts.new((a[0], a[1], z + t))])
    for p, q in zip(rings, rings[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((p[k], p[j], q[j], q[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    o = link("Mata beliung", bm, adze)
    mod = o.modifiers.new("Tepi halus", "BEVEL")
    mod.width = 0.009
    mod.segments = 3
    return o


mata = beliung()
ikat = []
for x in (0.34, 0.43, 0.52):
    ikat.append(loft("Tali beliung", [
        (x - 0.035, 0.12, 0.09, 0.022), (x - 0.02, 0.17, 0.235, 0.022),
        (x + 0.02, 0.40, 0.255, 0.022), (x + 0.035, 0.46, 0.10, 0.022),
    ], rope, sides=8))

atur = Matrix.Translation((0.04, -0.12, 0)) @ Matrix.Rotation(math.radians(0), 4, "Z") @ Matrix.Scale(2.3, 4)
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