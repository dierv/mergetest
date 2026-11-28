"""Dal seme alle stelle v2 — modelli 3D del mondo 1.
Uso: python mondo1.py OUT_DIR [A2 A12 ...]   (serve bpy, Blender come modulo Python)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib3d import *

M = {}  # modelli: chiave 'A2' → funzione che costruisce la scena; restituisce opzioni di post (glow, ecc.)

def model(key):
    def deco(f): M[key] = f; return f
    return deco

def leaf(name, length, width, m, bend=0.25, cup=0.10, nu=18, nv=8):
    """Foglia morbida: punta a +X, base all'origine."""
    bm = bmesh.new(); grid = []
    for i in range(nu + 1):
        t = i / nu; hw = width * (math.sin(math.pi * min(1, t * 1.02)) ** 0.75) * (1 - 0.25 * t) + 1e-4
        row = []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x = length * t; y = hw * v; z = bend * t * t + cup * v * v * (hw / width)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    o = obj_from_bm(name, bm, m)
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.05; so.offset = 0
    subsurf(o, 2)
    return o

def put(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    o.location = loc; o.rotation_euler = tuple(math.radians(a) for a in rot); return o

# ---------------- A2 Germoglio ----------------
@model('A2')
def germoglio():
    soil = add_bump(add_tint(mat('terra', '#7a4524', rough=0.75, coat=0.15), '#8a5230', '#5e321a', 6), 14, 0.35)
    green = mat('verde', '#45b52e', rough=0.28, coat=0.7, sss=0.15)
    leafm = add_tint(mat('foglia', '#4cc236', rough=0.25, coat=0.8, sss=0.2), '#6fd84a', '#2f9a2a', 2.5, 0.3, 0.8)
    s = sphere('zolla', 0.75, soil, (0, 0, 0.05), (1.0, 0.9, 0.36))
    random.seed(3)
    for k in range(7):
        a = random.uniform(0, 2 * math.pi); d = random.uniform(0.35, 0.62)
        sphere('grumo%d' % k, random.uniform(0.07, 0.12), soil, (d * math.cos(a), d * math.sin(a) * 0.85, 0.12 + random.uniform(0, 0.06)))
    tube_curve('stelo', [(0, 0, 0.12), (0.03, 0, 0.55), (-0.02, 0, 0.95)], 0.075, green)
    l1 = leaf('fogliaD', 0.95, 0.34, leafm, bend=0.28, cup=0.08); put(l1, (-0.02, -0.02, 0.93), (-72, -34, -6))
    l2 = leaf('fogliaS', 0.75, 0.28, leafm, bend=0.22, cup=0.08); put(l2, (-0.02, -0.02, 0.9), (72, -30, 186))
    return {}

# ---------------- A12 Albero delle stelle ----------------
@model('A12')
def albero_stelle():
    bark = add_bump(add_tint(mat('corteccia', '#8a4a22', rough=0.55, coat=0.3), '#9a5a2c', '#6e3818', 3), 10, 0.3)
    leafm = add_tint(mat('chioma', '#35b043', rough=0.3, coat=0.7, sss=0.1), '#52c94a', '#24914a', 1.6, 0.3, 0.75)
    gold = mat('oro', '#ffc400', rough=0.24, coat=0.45, metal=0.0)
    lathe('tronco', [(0.42, 0.0), (0.3, 0.05), (0.2, 0.18), (0.16, 0.5), (0.17, 0.9), (0.0, 0.92)], bark, sub=1)
    mb = bpy.data.metaballs.new('chioma'); mb.resolution = 0.06; mb.render_resolution = 0.035
    o = bpy.data.objects.new('chioma', mb); bpy.context.collection.objects.link(o); mb.materials.append(leafm)
    blobs = [(0, 0, 1.75, 0.78), (-0.62, 0.05, 1.35, 0.62), (0.62, 0.05, 1.35, 0.62), (-0.35, -0.2, 2.15, 0.55),
             (0.38, -0.15, 2.12, 0.55), (0, -0.25, 1.2, 0.6), (0, 0.3, 1.6, 0.6)]
    for x, y, z, r in blobs:
        e = mb.elements.new(); e.co = (x, y, z); e.radius = r * 1.08; e.stiffness = 1.7
    stars = [(0.02, 2.25, 0.34, 8), (-0.6, 1.5, 0.27, -14), (0.62, 1.55, 0.27, 12), (0.05, 1.22, 0.3, -6)]
    for i, (x, z, R, tw) in enumerate(stars):
        st = star_mesh('stella%d' % i, R, R * 0.48, R * 0.42, gold)
        y = -0.95 if abs(x) < 0.3 else -0.78
        put(st, (x, y, z), (90 - 12, tw * 0.3, tw))
    return {'glow': '#ffe07a', 'sparkles': True}

# ---------------- B3 Mattone ----------------
@model('B3')
def mattone():
    m = add_bump(add_tint(mat('cotto', '#d4522a', rough=0.5, coat=0.35), '#e2643a', '#b8411f', 5, 0.3, 0.75), 18, 0.25, 6)
    box('mattone', 2.0, 0.95, 0.62, m, (0, 0, 0.31), bev=0.09, seg=5)
    return {}

# ---------------- B9 Forno a legna ----------------
@model('B9')
def forno():
    base = add_bricks(mat('base', '#c9532b', rough=0.6, coat=0.2), '#d05a2e', '#b8462a', '#e8c9a8', 2.2, 0.3, 0.55, 0.4)
    dome = add_bricks(mat('cupola', '#e0794a', rough=0.55, coat=0.3), '#e88452', '#d0683c', '#f2d6b8', 2.6, 0.28, 0.5, 0.4)
    stone = add_bump(mat('pietra', '#f0d2ae', rough=0.5, coat=0.3), 12, 0.2)
    fire = mat('bocca', '#1a0603', rough=0.9, coat=0.0, emit='#c2300a', emit_str=0.9)
    flame = mat('fiamma', '#ffb000', rough=0.4, coat=0.0, emit='#ff9a00', emit_str=1.4)
    wood = add_bump(add_tint(mat('legno', '#9a5e2e', rough=0.6, coat=0.25), '#a86a36', '#7e4a22', 3), 16, 0.3)
    cut = mat('taglio', '#f1cf92', rough=0.6, coat=0.2)
    smoke = mat('fumo', '#f4f2ee', rough=0.6, coat=0.0)
    box('base', 2.4, 2.0, 0.45, base, (0, 0, 0.225), bev=0.07)
    dm = sphere('cupola', 1.0, dome, (0, 0.05, 0.45), (1.0, 0.92, 0.9))
    bm = bmesh.new(); bm.from_mesh(dm.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, -1), clear_outer=True)
    bm.to_mesh(dm.data); bm.free()
    # bocca del forno: arco piatto e incandescente sul davanti, con cornice in pietra chiara
    bmo = bmesh.new(); pts = []
    W, H = 0.42, 0.42
    pts += [(-W, 0), (W, 0)]
    for i in range(1, 16):
        a = math.pi * i / 16; pts.append((W * math.cos(a), H + W * math.sin(a)))
    pts = [pts[0], pts[1]] + pts[2:]
    vs = [bmo.verts.new((x, 0, z)) for x, z in [(-W, 0), (W, 0)] + [(W * math.cos(math.pi * i / 16), H + W * math.sin(math.pi * i / 16)) for i in range(0, 17)][1:]]
    bmo.faces.new(vs)
    mouth = obj_from_bm('bocca', bmo, fire, smooth=False); put(mouth, (0, -0.86, 0.46))
    arch = [(-0.5, 0, 0.0), (-0.5, 0, 0.42)] + [(0.5 * math.cos(math.pi - math.pi * i / 8), 0, 0.42 + 0.5 * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(0.5, 0, 0.42), (0.5, 0, 0.0)]
    cu = bpy.data.curves.new('cornice', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.085; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(arch) - 1)
    for p, c in zip(sp.points, arch): p.co = (*c, 1)
    co = bpy.data.objects.new('cornice', cu); bpy.context.collection.objects.link(co); cu.materials.append(stone); put(co, (0, -0.86, 0.46))
    # fiamme
    for i, (x, h, r) in enumerate([(-0.12, 0.42, 0.13), (0.1, 0.5, 0.15), (0.0, 0.3, 0.12)]):
        f = lathe('fiamma%d' % i, [(0, 0), (r, 0.05), (r * 0.9, h * 0.4), (r * 0.4, h * 0.8), (0, h)], flame, seg=24, sub=1)
        put(f, (x, -0.9, 0.48))
    # comignolo e fumo
    cyl('camino', 0.15, 0.6, base, (0.45, 0.3, 1.45), bev=0.03)
    cyl('cappello', 0.21, 0.1, stone, (0.45, 0.3, 1.78), bev=0.03)
    sphere('fumo1', 0.13, smoke, (0.55, 0.3, 2.0)); sphere('fumo2', 0.09, smoke, (0.72, 0.3, 2.18))
    # legna accatastata a destra
    for i, (x, z, y) in enumerate([(0.95, 0.58, -0.84), (0.95, 0.83, -0.84)]):
        cyl('ceppo%d' % i, 0.12, 0.56, wood, (x, y, z), (0, math.radians(90), 0), bev=0.02, verts=24)
        cyl('taglio%d' % i, 0.097, 0.02, cut, (x + 0.285, y, z), (0, math.radians(90), 0), bev=0.0, verts=24)
    return {}

# ---------------- C1 Goccia ----------------
@model('C1')
def goccia():
    blue = mat('acqua', '#1f8ff0', rough=0.12, coat=0.9, sss=0.05)
    H = 1.6
    t = [i * math.pi / 48 for i in range(1, 48)]
    prof = sorted([(0.64 * math.sin(a) * math.sin(a / 2) ** 1.1, H - 0.8 * (1 - math.cos(a))) for a in t], key=lambda p: p[1])
    lathe('goccia', [(0, 0)] + prof + [(0, H)], blue, seg=48, sub=2)
    return {}

# ---------------- C6 Annaffiatoio ----------------
@model('C6')
def annaffiatoio():
    paint = mat('latta', '#1c86e3', rough=0.22, coat=0.85, metal=0.25)
    band = mat('fascia', '#1466c2', rough=0.25, coat=0.8, metal=0.3)
    brass = mat('rosa', '#f2b11c', rough=0.25, coat=0.7, metal=0.5)
    water = mat('acqua', '#46b4ff', rough=0.1, coat=0.9)
    dark = mat('buio', '#0b2a55', rough=0.6, coat=0.0)
    body = lathe('corpo', [(0, 0), (0.6, 0), (0.66, 0.04), (0.66, 0.1), (0.6, 0.92), (0.55, 0.98), (0, 0.98)], paint, sub=1)
    body.scale = (1.05, 0.9, 1.0)
    for z, r in [(0.16, 0.655), (0.82, 0.615)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.035, location=(0, 0, z))
        t = bpy.context.active_object; t.scale = (1.05, 0.9, 1.0); bpy.ops.object.shade_smooth(); t.data.materials.append(band)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.045, location=(-0.22, 0, 1.0))
    t = bpy.context.active_object; bpy.ops.object.shade_smooth(); t.data.materials.append(band)
    cyl('foro', 0.18, 0.02, dark, (-0.22, 0, 0.995), bev=0)
    tube_curve('manico', [(0.25, 0, 0.95), (0.05, 0, 1.55), (-0.55, 0, 1.4), (-0.7, 0, 0.7)], 0.07, paint)
    tube_curve('beccuccio', [(0.5, 0, 0.22), (0.95, 0, 0.7), (1.3, 0, 1.18)], 0.1, paint, taper=[1.15, 0.85, 0.7])
    rose = lathe('rosa', [(0.06, 0), (0.09, 0.06), (0.2, 0.22), (0.22, 0.26), (0.0, 0.28)], brass, seg=40, sub=1)
    put(rose, (1.29, 0, 1.17), (0, 36, 0))
    for i, (x, z, s) in enumerate([(1.62, 1.08, 1.0), (1.72, 0.82, 0.85), (1.5, 0.72, 0.75)]):
        H = 0.22 * s; t = [k * math.pi / 24 for k in range(1, 24)]
        prof = sorted([(0.09 * s * math.sin(a) * math.sin(a / 2), H - H / 2 * (1 - math.cos(a))) for a in t], key=lambda p: p[1])
        put(lathe('goccia%d' % i, [(0, 0)] + prof + [(0, H)], water, seg=24, sub=1), (x, 0, z))
    return {}

if __name__ == '__main__':
    out = sys.argv[1]; keys = sys.argv[2:] or list(M)
    os.makedirs(out, exist_ok=True)
    import json
    for k in keys:
        s = reset(); s.render.resolution_x = s.render.resolution_y = int(os.environ.get('RES', '768'))
        opts = M[k]() or {}
        lo, hi = scene_bbox(); studio(tuple((lo + hi) / 2))
        frame()
        render(os.path.join(out, k + '.raw.png'), int(os.environ.get('SAMPLES', '64')))
        json.dump(opts, open(os.path.join(out, k + '.json'), 'w'))
        print('OK', k)
