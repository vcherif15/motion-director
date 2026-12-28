"""3D props with one light and one palette, rendered as cut-outs (alpha) or as full plates with real shadows.
Runs INSIDE Blender 4 or newer:
  blender -b -P tools/props.py -- <out dir> [names,comma,separated|all] [--pal desk.json] [--size 1100] [--samples 64] [--word "so"]
  [--screen s.png --sheet p.png --laptop l.png --sky sky.jpg] pictures on the phone, the paper, the laptop, behind the window (library/screens)   [--gpu OPTIX|CUDA|METAL]
Cut-outs: cursor pill folder_back folder_front umbrella headphones marker mug balloon   Plates: desk room   Sequence: cursor_seq
A palette is a json: {"main":"#8b5cf6","pink":"#ec6bd0","hot":"#f0197d","warm":"#ff8a5c","pale":"#f3e6ff","dark":"#3b1470"}
No Blender? Use the ready files in library/, or make each prop with your own image tool: references/assets.md says how."""
import bpy, sys, math, json, os, random
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(n, d): return A[A.index(n) + 1] if n in A else d
OUT = os.path.abspath(A[0]); NAMES = (A[1] if len(A) > 1 and not A[1].startswith('--') else 'all').split(',')
PAL = dict(main='#7d4df0', pink='#e765cf', hot='#ef1576', warm='#ff7f50', pale='#efe0ff', dark='#34106b', paper='#f4efe9')
if arg('--pal', None): PAL.update(json.load(open(arg('--pal', None))))
SIZE = int(arg('--size', 1100)); SMP = int(arg('--samples', 64)); WORD = arg('--word', 'so')
os.makedirs(OUT, exist_ok=True)
def lin(h):
    h = PAL.get(h, h).lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]
def reset(cut=True, w=SIZE, h=SIZE):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = SMP; s.cycles.use_denoising = True; s.cycles.max_bounces = 6
    if arg('--gpu', None):
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = arg('--gpu', 'OPTIX'); p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; s.cycles.device = 'GPU'
    s.render.film_transparent = cut; s.render.resolution_x = w; s.render.resolution_y = h; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA' if cut else 'RGB'
    wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; b = wd.node_tree.nodes['Background']; b.inputs[0].default_value = lin('pale'); b.inputs[1].default_value = .55; return s
def mat(c, rough=.35, coat=.3, trans=0, emit=0, metal=0, glitter=False, grad=None, img=None, sss=0, alpha=1):
    ax = c
    if grad: c = grad[0]
    m = bpy.data.materials.new('m'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; q = b.inputs; q['Base Color'].default_value = lin(c); q['Roughness'].default_value = rough; q['Coat Weight'].default_value = coat; q['Coat Roughness'].default_value = .12; q['Transmission Weight'].default_value = trans; q['Metallic'].default_value = metal
    if sss: q['Subsurface Weight'].default_value = sss; q['Subsurface Radius'].default_value = (.3, .15, .2); q['Subsurface Scale'].default_value = .2
    if emit: q['Emission Color'].default_value = lin(c); q['Emission Strength'].default_value = emit
    L = n.links
    if glitter:
        t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 60; r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .66; r.color_ramp.elements[1].position = .70; r.color_ramp.elements[0].color = lin(c); r.color_ramp.elements[1].color = lin('pale'); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], q['Base Color'])
    if grad:
        t = n.nodes.new('ShaderNodeTexCoord'); s = n.nodes.new('ShaderNodeSeparateXYZ'); r = n.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = lin(grad[0]); e[-1].color = lin(grad[-1])
        for i, g in enumerate(grad[1:-1]): x = e.new((i + 1) / (len(grad) - 1)); x.color = lin(g)
        L.new(t.outputs['Generated'], s.inputs[0]); L.new(s.outputs[2 if ax != 'x' else 0], r.inputs[0]); L.new(r.outputs[0], q['Base Color'])
    if img:
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(img)); L.new(t.outputs[0], q['Base Color'])
        if emit: L.new(t.outputs[0], q['Emission Color'])
    return m
def put(o, m=None, loc=None, rot=None, bev=0, sub=0, smooth=True, parent=None, solid=0):
    if m: o.data.materials.clear(); o.data.materials.append(m)
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = [math.radians(a) for a in rot]
    if solid: x = o.modifiers.new('s', 'SOLIDIFY'); x.thickness = solid
    if bev: x = o.modifiers.new('b', 'BEVEL'); x.width = bev; x.segments = 6; x.limit_method = 'ANGLE'
    if sub: x = o.modifiers.new('u', 'SUBSURF'); x.levels = sub; x.render_levels = sub
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o
def last(): return bpy.context.object
def box(w, d, h, **k): bpy.ops.mesh.primitive_cube_add(size=1); o = last(); o.scale = (w, d, h); bpy.ops.object.transform_apply(scale=True); return put(o, **k)
def cyl(r, h, r2=None, v=64, **k): bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=h); return put(last(), **k)
def tor(R, r, **k): bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=24); return put(last(), **k)
def ball(r, **k): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24); return put(last(), **k)
def empty(**k): bpy.ops.object.empty_add(); return put(last(), smooth=False, **k)
def flat(pts, ext, bev, m, res=8, **k):
    """a rounded solid from a 2D outline: pts = [(x, y, corner radius)]"""
    P = []; n = len(pts)
    for i, (x, y, r) in enumerate(pts):
        a, b = Vector(pts[i - 1][:2]), Vector(pts[(i + 1) % n][:2]); v = Vector((x, y)); u, w = (a - v), (b - v); r = min(r, u.length * .48, w.length * .48); p, q = v + u.normalized() * r, v + w.normalized() * r
        for j in range(res + 1): t = j / res; P.append((1 - t) ** 2 * p + 2 * t * (1 - t) * v + t * t * q)
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True
    for i, p in enumerate(P): s.points[i].co = (p.x, p.y, 0, 1)
    c.extrude = ext; c.bevel_depth = bev; c.bevel_resolution = 6; o = bpy.data.objects.new('f', c); bpy.context.collection.objects.link(o); return put(o, m, smooth=False, **k)
def rr(w, h, r, ext, bev, m, **k): w /= 2; h /= 2; return flat([(-w, -h, r), (w, -h, r), (w, h, r), (-w, h, r)], ext, bev, m, **k)
def tube(pts, r, m, **k):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 8; c.use_fill_caps = True; c.resolution_u = 24; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for i, p in enumerate(pts): s.points[i].co = (*p, 1)
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); return put(o, m, smooth=False, **k)
def text(s, m, ext, bev, font=None, size=1, **k):
    c = bpy.data.curves.new('x', 'FONT'); c.body = s; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = ext; c.bevel_depth = bev; c.bevel_resolution = 8; c.size = size
    if font: c.font = bpy.data.fonts.load(font)
    o = bpy.data.objects.new('x', c); bpy.context.collection.objects.link(o); return put(o, m, smooth=False, **k)
def area(loc, size, power, c='#ffffff', at=(0, 0, 0)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = power; l.color = lin(c)[:3]; o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def cam(loc, at=(0, 0, 0), ortho=None, lens=60, dof=None, f=2.8, roll=0):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.rotation_euler.rotate_axis('Z', math.radians(roll)); c.lens = lens
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    if dof is not None: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = f
    bpy.context.scene.camera = o; return o
def studio(k=1.0):
    """one key from the upper left, a coloured rim from behind, a soft fill: every prop in a film shares it"""
    area((-4, -5, 6), 3, 420 * k, '#fff3e4'); area((5, 3, 4), 2.5, 380 * k, 'pink'); area((4, -5, -1), 5, 90 * k, 'pale'); area((0, 5, -3), 3, 120 * k, 'main')
def shoot(n): bpy.context.scene.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True); print('PROP', n, flush=True)
CUR = [(-1.0, .98, .22), (1.06, .28, .30), (.16, -.12, .12), (-.22, -1.05, .30)]
def cursor(): return flat(CUR, .13, .08, mat('main', .28, .5, glitter=True, sss=.05))
def handset(x=0, y=0, z=0, rot=0, screen=None):
    e = empty(); body = rr(1.5, 3.1, .3, .07, .05, mat('hot', .25, .6, metal=.3), parent=e); g = rr(1.44, 3.04, .27, .001, .0, mat('#17060f', .1, 1), loc=(0, 0, .125), parent=e)
    if screen: bpy.ops.mesh.primitive_plane_add(size=1); o = last(); o.scale = (1.34, 2.9, 1); put(o, mat('hot', .4, 0, img=screen, emit=.65), loc=(0, 0, .128), parent=e)
    e.location = (x, y, z); e.rotation_euler[2] = math.radians(rot); return e
def P_cursor(): reset(); studio(); cursor().rotation_euler = [math.radians(a) for a in (24, 26, 0)]; cam((0, 0, 9), ortho=2.9); shoot('cursor')
def P_cursor_seq():
    s = reset(w=520, h=520); studio(); o = cursor(); cam((0, 0, 9), ortho=3.0); s.cycles.samples = 32; os.makedirs(f'{OUT}/cursor_seq', exist_ok=True)
    for i in range(48): a = i / 48 * 2 * math.pi; o.rotation_euler = (.42 * math.cos(a) + .2, .75 * math.sin(a), .10 * math.sin(a + 1)); shoot(f'cursor_seq/cursor_{i:03d}')
def P_pill(): reset(w=1600, h=640); studio(); rr(4.6, 1.35, .6, .16, .12, mat('pink', .18, .8, sss=.15)); cam((0, 0, 9), ortho=5.4); shoot('pill')
def P_folder_back():
    reset(w=1200, h=1000); studio(); flat([(-2, -1.45, .22), (2, -1.45, .22), (2, 1.25, .22), (-.35, 1.25, .16), (-.65, 1.6, .16), (-2, 1.6, .22)], .04, .05, mat('#ff7a1c', .35, .3)); cam((0, 0, 9), ortho=4.6); shoot('folder_back')
def P_folder_front(): reset(w=1200, h=1000); studio(); flat([(-2, -1.3, .22), (2, -1.3, .22), (2, 1.2, .22), (-2, 1.2, .22)], .05, .06, mat('#ffc23a', .3, .4)); cam((0, 0, 9), ortho=4.6); shoot('folder_front')
def umbrella(m=None, m2=None):
    e = empty(); N = 8; seg = 14; rings = 18; V = []; F = []
    for i in range(N * seg):
        a = i / (N * seg) * 2 * math.pi; u = (i % seg) / seg; k = 4 * u * (1 - u)
        for j in range(rings + 1):
            v = j / rings; r = 1.95 * math.sin(v * 1.42) * (1 - .10 * k * v ** 2) / math.sin(1.42); z = 1.25 * math.cos(v * 1.42) - .10 * k * math.sin(v * 1.42) + .13 * k * v ** 5; V.append((r * math.cos(a), r * math.sin(a), z))
    n = N * seg
    for i in range(n):
        for j in range(rings): a, b = i * (rings + 1) + j, ((i + 1) % n) * (rings + 1) + j; F.append((a, a + 1, b + 1, b))
    me = bpy.data.meshes.new('u'); me.from_pydata(V, [], F); o = bpy.data.objects.new('u', me); bpy.context.collection.objects.link(o); mm = mat('pink', .45, .25, sss=.2); o.data.materials.append(mm)
    x = o.modifiers.new('s', 'SOLIDIFY'); x.thickness = .02; o.parent = e
    for p in me.polygons: p.use_smooth = True
    d = mat('main', .3, .5)
    for i in range(N): a = i / N * 2 * math.pi; tube([(math.sin(v * 1.42) * 1.95 / math.sin(1.42) * .99 * math.cos(a), math.sin(v * 1.42) * 1.95 / math.sin(1.42) * .99 * math.sin(a), 1.25 * math.cos(v * 1.42) - .03) for v in [q / 8 for q in range(9)]], .018, d, parent=e)
    tube([(0, 0, 1.45), (0, 0, .5), (0, 0, -.8), (0, 0, -1.7), (0, 0, -2.15), (.12, 0, -2.42), (.36, 0, -2.42), (.44, 0, -2.2), (.44, 0, -2.05)], .05, d, parent=e); return e
def P_umbrella(): reset(w=1100, h=1200); studio(1.25); e = umbrella(); e.rotation_euler = [math.radians(a) for a in (0, 7, 22)]; area((0, -3, -4), 4, 160, 'pale'); cam((0, -9, -1.9), at=(.05, 0, -.5), ortho=4.7); shoot('umbrella')
def cans(m='warm'):
    e = empty(); M = mat(m, .35, .3); D = mat('hot', .5, .1); tube([(math.cos(a) * 1.15, 0, math.sin(a) * 1.35) for a in [math.pi * q / 14 for q in range(15)]], .11, M, parent=e)
    for s in (-1, 1): cyl(.62, .34, loc=(s * 1.12, 0, -.18), rot=(0, 90, 0), bev=.12, m=M, parent=e); cyl(.55, .26, loc=(s * .88, 0, -.18), rot=(0, 90, 0), bev=.12, m=D, parent=e); cyl(.34, .06, loc=(s * 1.31, 0, -.18), rot=(0, 90, 0), bev=.02, m=mat('pale', .3, .4), parent=e)
    return e
def P_headphones(): reset(); studio(); e = cans(); e.rotation_euler = [math.radians(a) for a in (8, 10, 38)]; cam((0, -9, 1.6), at=(0, 0, .25), ortho=3.6); shoot('headphones')
def pen():
    e = empty(); cyl(.27, 2.5, m=mat('z', .25, .6, grad=['hot', 'pink', '#5db8ff', '#5db8ff']), loc=(0, 0, .9), bev=.05, parent=e); cyl(.18, .55, .27, m=mat('hot', .3, .4), loc=(0, 0, -.62), parent=e); cyl(.12, .25, .16, m=mat('hot', .3, .4), loc=(0, 0, -.98), parent=e); cyl(.05, .22, .10, m=mat('dark', .7, 0), loc=(0, 0, -1.2), parent=e); return e
def P_marker(): reset(w=900, h=1300); studio(); e = pen(); e.rotation_euler = [math.radians(a) for a in (0, 24, 0)]; cam((0, -9, .4), at=(.25, 0, .4), ortho=3.9); shoot('marker')
def cup(c='pale'):
    e = empty(); o = cyl(.55, 1.0, .62, m=mat(c, .3, .5), parent=e); o.data.polygons  # body
    bpy.context.view_layer.objects.active = o; tor(.30, .07, m=mat(c, .3, .5), loc=(.72, 0, 0), rot=(90, 0, 0), parent=e); cyl(.52, .02, m=mat('#5b2a1a', .15, .8), loc=(0, 0, .5), parent=e); tor(.59, .04, m=mat(c, .3, .5), loc=(0, 0, .5), parent=e); return e
def P_mug(): reset(); studio(); cup(); cam((1.5, -7, 4.2), at=(.12, 0, 0), ortho=2.1); shoot('mug')
def pencils(x, y):
    e = empty(); cyl(.62, 1.5, m=mat('pale', .4, .3), loc=(0, 0, .75), parent=e); cyl(.56, .02, m=mat('dark', .8, 0), loc=(0, 0, 1.5), parent=e); tor(.6, .035, m=mat('main', .3, .4), loc=(0, 0, 1.5), parent=e); random.seed(3)
    for i, c in enumerate(['hot', 'warm', 'main', '#35b6d6', '#57c26b', 'pink', 'dark']): a = i * .9; t = random.uniform(8, 17); r = .3; p = empty(loc=(math.cos(a) * r, math.sin(a) * r, 1.5), rot=(math.sin(-a) * t, math.cos(a) * t, 0), parent=e); cyl(.07, 1.5, m=mat(c, .4, .3), loc=(0, 0, .45), v=8, smooth=False, parent=p); cyl(.07, .2, .012, m=mat('#f2c79b', .7, 0), loc=(0, 0, 1.3), parent=p)
    e.location = (x, y, 0); return e
def P_balloon(): reset(w=1500, h=1100); studio(1.2); f = arg('--font', None); text(WORD, mat('hot', .12, 1, sss=.1), .10, .17, font=f, size=2.4, rot=(0, 0, 0)); cam((0, -2.2, 9), ortho=5.2); shoot('balloon')
def curl(w, h, m, lift=.9, start=.45, n=60):
    """a sheet whose lower right corner rolls up"""
    V = []; F = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - .5) * w, (j / n - .5) * h; d = ((i / n) + (1 - j / n)) / 2; k = max(0, d - start) / (1 - start); a = k * 2.3; R = lift; z = R * (1 - math.cos(a)) * .7; s = -(k * .9 - math.sin(a) * .42) * R; V.append((x + s, y - s, z + .015))
    for j in range(n):
        for i in range(n): q = j * (n + 1) + i; F.append((q, q + 1, q + n + 2, q + n + 1))
    me = bpy.data.meshes.new('p'); me.from_pydata(V, [], F); uv = me.uv_layers.new()
    for l in me.loops: v = l.vertex_index; uv.data[l.index].uv = ((v % (n + 1)) / n, (v // (n + 1)) / n)
    o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o); return put(o, m, solid=.006)
def P_desk():
    """top view of a desk with real shadows. Room on every side so the camera can pull back"""
    s = reset(False, int(SIZE * 2.62), int(SIZE * 1.475)); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .42
    bpy.ops.mesh.primitive_plane_add(size=60); m = mat('#8e62ff', .55, .1); n = m.node_tree; w = n.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = .10; w.inputs['Distortion'].default_value = 5; w.wave_type = 'RINGS'; r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = lin('#8453fa'); r.color_ramp.elements[1].color = lin('#a57dff'); n.links.new(w.outputs[0], r.inputs[0]); n.links.new(r.outputs[0], n.nodes['Principled BSDF'].inputs['Base Color']); put(last(), m)
    handset(0, 0, .12, 0, arg('--screen', None)); curl(3.4, 4.2, mat('paper', .8, 0, img=arg('--sheet', None)) if arg('--sheet', None) else mat('paper', .8, 0)).location = (2.75, .1, 0); bpy.context.object
    pencils(-3.1, 3.0); c = cup('hot'); c.location = (-3.0, -1.0, .5); c.rotation_euler[2] = 2.4; h = cans(); h.location = (-3.6, -4.1, .62); h.rotation_euler = (math.radians(-86), 0, .5); k = cup('warm'); k.location = (6.3, 3.5, .5); p = pen(); p.location = (5.7, -2.7, .27); p.rotation_euler = (math.radians(90), 0, 1.05)
    rr(3.4, 2.4, .12, .06, .04, mat('paper', .5, .1), loc=(-6.9, 1.2, .1)).rotation_euler[2] = .3; rr(2.0, 2.0, .05, .004, 0, mat('#ff9fc4', .8, 0), loc=(6.0, .3, .01)).rotation_euler[2] = -.2
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.4; l.angle = .035; l.color = lin('#ffe9f4')[:3]; o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_euler = (math.radians(38), math.radians(-34), 0); area((-7, 6, 8), 5, 500, 'pink'); area((8, -7, 7), 5, 260, 'main')
    for x in (-3.4, 1.4, 6.2): box(1.1, 26, .1, m=mat('dark'), loc=(x - 9, 4, 13), rot=(0, 0, 24)).visible_camera = False
    cam((0, -.9, 17), at=(0, 0, 0), lens=48, dof=17, f=.35); shoot('desk')
def P_room():
    """the same objects seen from the front: window behind, laptop in the middle. Everything is one light"""
    s = reset(False, int(SIZE * 2.62), int(SIZE * 1.475)); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .6
    W = mat('#f08be0', .8, 0); box(30, .2, 5.0, m=W, loc=(0, 6, -2.2), smooth=False); box(9, .2, 12, m=W, loc=(-10.4, 6.12, 4), smooth=False); box(9, .2, 12, m=W, loc=(9.8, 6.12, 4), smooth=False); bpy.ops.mesh.primitive_plane_add(size=40); k = last(); k.scale = (1, .57, 1); put(k, mat('#fff7f2', 1, 0, img=arg('--sky', None), emit=1.15) if arg('--sky', None) else mat('#fff7f2', 1, 0, emit=1.5), loc=(0, 14, 7), rot=(90, 0, 0))
    for x in (-5.8, 0, 5.2): box(.22, .3, 9, m=mat('#fff3fb', .5, .2), loc=(x, 5.8, 4.4), bev=.04)
    box(11.4, .5, .25, m=mat('#fff3fb', .5, .2), loc=(-.3, 5.7, .35), bev=.04)
    box(22, 7, .28, m=mat('#a273ff', .35, .4), loc=(0, 1.2, -.14), bev=.08)
    L = empty(loc=(0, .8, .06)); al = mat('hot', .25, .5, metal=.35); rr(5.2, 3.4, .22, .05, .04, al, parent=L); 
    for r in range(5):
        for c in range(13): rr(.29, .29, .05, .012, .012, mat('#fbe2f3', .5, .2), loc=(-2.1 + c * .35, 1.15 - r * .36, .1), parent=L)
    rr(1.7, .85, .1, .002, .0, mat('#ff8fc4', .3, .3), loc=(0, -1.12, .092), parent=L); sc = empty(loc=(0, 1.72, .1), rot=(76, 0, 0), parent=L); rr(5.2, 3.3, .2, .03, .03, al, loc=(0, 1.65, -.04), parent=sc); bpy.ops.mesh.primitive_plane_add(size=1); q = last(); q.scale = (4.9, 3.0, 1); put(q, mat('paper', .5, 0, img=arg('--laptop', None), emit=.75) if arg('--laptop', None) else mat('paper', .5, 0, emit=.6), loc=(0, 1.65, .031), parent=sc)
    pencils(5.0, 2.4); h = cans(); h.location = (4.5, -.2, .5); h.rotation_euler = (math.radians(-68), 0, -.5); c = cup('pale'); c.location = (-4.5, .3, .5); c.rotation_euler[2] = 2.6
    for i, x in enumerate(('main', 'warm', 'hot')): box(1.9 - i * .1, 2.4, .26, m=mat(x, .5, .2), loc=(-6.6 + i * .06, 2.4, .14 + i * .27), rot=(0, 0, 8 - i * 9), bev=.03)
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.2; l.angle = .05; l.color = lin('#fff0e0')[:3]; o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_euler = (math.radians(-52), math.radians(16), 0); area((-7, -7, 7), 5, 700, 'pink'); area((8, -7, 5), 5, 500, '#ffd9ff')
    cam((-1.0, -11.5, 3.4), at=(.1, 2, 1.45), lens=40, dof=12.6, f=.6); shoot('room')
ALL = [k[2:] for k in list(globals()) if k.startswith('P_')]
for n in (ALL if NAMES == ['all'] else NAMES):
    if 'P_' + n not in globals(): sys.exit(f'unknown prop {n}. Known: {ALL}')
    globals()['P_' + n]()
