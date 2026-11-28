"""Dal seme alle stelle v2 — base comune per le icone 3D (Blender/bpy, Cycles su CPU).
Ogni pezzo è un modello costruito nel codice; il render esce con sfondo trasparente."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 96
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 512
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'Standard'   # colori pieni da cartone
    s.view_settings.exposure = -0.3
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.85, 0.9, 1.0, 1); bg.inputs[1].default_value = 0.22
    return s

def mat(name, color, rough=0.32, coat=0.6, metal=0.0, sss=0.0, emit=None, emit_str=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(color), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.08
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.3, 0.3, 0.3)
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        b.inputs['Emission Strength'].default_value = emit_str
    return m

def srgb(hexcol):
    h = hexcol.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def obj_from_bm(name, bm, m=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    if m: me.materials.append(m)
    return o

def lathe(name, prof, m=None, seg=48, sub=2):
    """Solido di rotazione attorno a Z da una lista di (raggio, z), dal basso in alto."""
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)) if r > 1e-6 else None)
        rings.append(ring)
    caps = []
    for k, ring in enumerate(rings):
        if ring[0] is None:
            caps.append((k, bm.verts.new((0, 0, prof[k][1]))))
    capd = dict(caps)
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(seg):
            j = (i + 1) % seg
            if A[0] is None:
                bm.faces.new((capd[k], B[i], B[j]))
            elif B[0] is None:
                bm.faces.new((A[i], A[j], capd[k + 1]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, m)
    if sub: subsurf(o, sub)
    return o

def subsurf(o, lv=2):
    md = o.modifiers.new('sub', 'SUBSURF'); md.levels = lv; md.render_levels = lv
    return md

def bevel(o, w=0.08, seg=4):
    md = o.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
    return md

def box(name, sx, sy, sz, m=None, loc=(0, 0, 0), bev=0.1, seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    if bev: bevel(o, bev, seg)
    for p in o.data.polygons: p.use_smooth = True
    if m: o.data.materials.append(m)
    return o

def sphere(name, r, m=None, loc=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.shade_smooth()
    if m: o.data.materials.append(m)
    return o

def cyl(name, r, h, m=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=0.04, verts=40):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name
    if bev: bevel(o, bev, 4)
    for p in o.data.polygons: p.use_smooth = True
    if m: o.data.materials.append(m)
    return o

def tube_curve(name, pts, radius, m=None, taper=None, res=24):
    """Tubo morbido lungo una curva (lista di punti 3D)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 8; cu.use_fill_caps = True; cu.resolution_u = res
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    if taper:
        for bp, t in zip(sp.bezier_points, taper): bp.radius = t
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    if m: cu.materials.append(m)
    return o

def star_mesh(name, R, r, depth, m=None, n=5):
    bm = bmesh.new(); vs = []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n; rr = R if i % 2 == 0 else r
        vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0)))
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.z += depth
    bmesh.ops.translate(bm, vec=(0, 0, -depth / 2), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, m, smooth=False)
    md = bevel(o, depth * 0.45, 5); md.limit_method = 'NONE'
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o

def light(kind, loc, energy, size=3.0, color=(1, 1, 1), target=(0, 0, 0.6)):
    d = bpy.data.lights.new(kind + str(loc), kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size; d.shape = 'DISK'
    o = bpy.data.objects.new(d.name, d); bpy.context.collection.objects.link(o); o.location = loc
    dirv = Vector(target) - Vector(loc); o.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler()
    return o

def studio(target=(0, 0, 0.7)):
    light('AREA', (-3.2, -4.0, 5.0), 900, 4.0, (1.0, 0.97, 0.92), target)   # luce principale, morbida
    light('AREA', (4.5, -2.5, 2.2), 260, 4.0, (0.85, 0.9, 1.0), target)    # riempimento
    light('AREA', (1.5, 4.5, 4.5), 500, 2.5, (1.0, 1.0, 1.0), target)     # controluce per il bordo lucido

def camera(center=(0, 0, 0.7), scale=2.6, elev=24, azim=-22):
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = scale
    c = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(c)
    e, a = math.radians(elev), math.radians(azim)
    dist = 12
    c.location = Vector(center) + Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
    c.rotation_euler = (Vector(center) - c.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c
    return c

def ground(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, z))
    g = bpy.context.active_object; g.name = 'ground'; g.is_shadow_catcher = True
    return g

def render(path, samples=None):
    s = bpy.context.scene
    if samples: s.cycles.samples = samples
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)

# ---------- materiali con dettaglio ----------
def _bsdf(m): return m.node_tree.nodes['Principled BSDF']

def add_bump(m, scale=8.0, strength=0.12, detail=4.0):
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale; tex.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], tex.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength
    nt.links.new(tex.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], _bsdf(m).inputs['Normal'])
    return m

def add_tint(m, c1, c2, scale=4.0, lo=0.35, hi=0.7):
    """Colore che varia un po' sulla superficie (tra c1 e c2), uniforme in tutte le direzioni."""
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale; tex.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], tex.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position, el[1].position = lo, hi
    el[0].color = (*srgb(c1), 1); el[1].color = (*srgb(c2), 1)
    nt.links.new(tex.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], _bsdf(m).inputs['Base Color'])
    return m

def add_bricks(m, c1, c2, mortar, scale=3.0, row=0.25, width=0.5, strength=0.35, coord='Object'):
    """Mattoni procedurali (colore + fughe in rilievo)."""
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value = (*srgb(c1), 1); br.inputs['Color2'].default_value = (*srgb(c2), 1)
    br.inputs['Mortar'].default_value = (*srgb(mortar), 1); br.inputs['Scale'].default_value = scale
    br.inputs['Mortar Size'].default_value = 0.03; br.inputs['Mortar Smooth'].default_value = 0.4
    br.inputs['Brick Width'].default_value = width; br.inputs['Row Height'].default_value = row
    br.offset = 0.5; br.squash = 1.0
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.radians(90), 0, 0)
    nt.links.new(tc.outputs[coord], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], _bsdf(m).inputs['Base Color'])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(br.outputs['Fac'], inv.inputs[1])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.02
    nt.links.new(inv.outputs['Value'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], _bsdf(m).inputs['Normal'])
    return m

# ---------- inquadratura ----------
def scene_bbox():
    dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in bpy.context.scene.objects:
        if o.type not in ('MESH', 'CURVE', 'META', 'SURFACE') or o.name == 'ground': continue
        oe = o.evaluated_get(dg)
        for c in oe.bound_box:
            w = oe.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi

def frame(elev=24, azim=-22, margin=1.25):
    lo, hi = scene_bbox(); c = (lo + hi) / 2; r = (hi - lo).length / 2
    return camera(tuple(c), 2 * r * margin / 1.25, elev, azim), c
