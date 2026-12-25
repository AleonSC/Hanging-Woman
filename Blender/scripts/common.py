"""Shared helpers: mesh building, materials, SDF meshing, FBX export.

Axes: Blender (x, y, z) becomes Unity (x, z, y). Every FBX carries a tiny
"_AxisProbe" at Blender (3, 5, 1) so the Unity importer script can verify that."""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEX = os.path.join(ROOT, 'Assets', 'Art', 'Textures')
MODELS = os.path.join(ROOT, 'Assets', 'Art', 'Models')

# name -> tex, normal scale, colour tint, metallic, smoothness scale, tile (metres per repeat),
# emis (r,g,b,strength) / emis_tex, mode (opaque|clip|blend), two_sided, wet (rain ripples)
KNOT_LENGTH = .165                                       # how tall the noose knot is
ROPE_EXIT = .150                                         # where the standing rope leaves it; LimpWoman.RopeExit

MATS = {
    'BrickRed': dict(tex='T_BrickRed', tile=2.0), 'BrickDark': dict(tex='T_BrickDark', tile=2.0),
    'BrickTan': dict(tex='T_BrickTan', tile=2.0), 'Concrete': dict(tex='T_Concrete', tile=3.0),
    'Plaster': dict(tex='T_Plaster', tile=3.5), 'PlasterGreen': dict(tex='T_Plaster', tile=3.5, color=(.62, .80, .70)),
    'Sidewalk': dict(tex='T_Sidewalk', tile=2.4, wet=1.0), 'Asphalt': dict(tex='T_Asphalt', tile=5.0, wet=1.0),
    'AlleyGround': dict(tex='T_AlleyGround', tile=3.4, wet=1.0),
    'MetalGrey': dict(tex='T_MetalPaint', tile=1.6, metal=.35), 'MetalGreen': dict(tex='T_MetalPaint', tile=1.8, color=(.20, .36, .27), metal=.25),
    'MetalBlue': dict(tex='T_MetalPaint', tile=1.8, color=(.16, .26, .44), metal=.25), 'MetalRed': dict(tex='T_MetalPaint', tile=1.4, color=(.62, .10, .08), metal=.25),
    'MetalBlack': dict(tex='T_MetalPaint', tile=1.4, color=(.12, .12, .13), metal=.4), 'MetalRust': dict(tex='T_MetalRust', tile=1.6, metal=.3),
    'Galvanized': dict(tex='T_MetalPaint', tile=.8, color=(.72, .76, .80), metal=.75),
    'Wood': dict(tex='T_Wood', tile=1.4), 'Cardboard': dict(tex='T_Cardboard', tile=.7), 'Bag': dict(tex='T_Bag', tile=.6),
    'RoadPaint': dict(color=(.42, .41, .36), smooth=.6), 'Rubber': dict(color=(.012, .012, .013), smooth=.45),
    'CarPaint': dict(color=(.030, .036, .050), smooth=.93, metal=.35), 'CarPaint2': dict(color=(.10, .012, .012), smooth=.93, metal=.35),
    'CarPaint3': dict(color=(.13, .13, .135), smooth=.92, metal=.5), 'CarGlass': dict(color=(.008, .010, .014), smooth=.97),
    'Chrome': dict(color=(.55, .56, .58), smooth=.85, metal=1.), 'LampRed': dict(color=(.16, .008, .008), smooth=.9),
    'HeadLamp': dict(color=(.46, .48, .50), smooth=.94), 'Plate': dict(tex='T_Plate', smooth=.45),
    'LampAmber': dict(color=(.5, .20, .02), smooth=.9, emis=(1, .42, .05, 0.0)),
    'Glass': dict(color=(.03, .045, .055), alpha=.22, smooth=.97, mode='blend'),
    'LampLens': dict(color=(.9, .8, .6), emis=(1., .66, .32, 9.)), 'BulbCold': dict(color=(.8, .9, 1.), emis=(.70, .85, 1., 8.)),
    'TubeWhite': dict(color=(.9, .95, 1.), emis=(.86, .95, 1., 6.)),
    'WindowDark': dict(tex='T_Window_Dark', smooth=1.), 'WindowLit': dict(tex='T_Window_Lit', emis_tex='T_Window_Lit', emis=(1, 1, 1, 1.5)),
    'Poster': dict(tex='T_Poster', smooth=.4),
    'Floor': dict(tex='T_Lino', tile=1.8), 'Ceiling': dict(tex='T_CeilingTile', tile=1.2, smooth=.2), 'Counter': dict(tex='T_Wood', tile=1.2, color=(.8, .75, .7)),
    'Goods': dict(tex='T_Goods', emis_tex='T_Goods', emis=(1, 1, 1, .30), smooth=.52), 'Lantern': dict(color=(.75, .22, .10), emis=(1., .30, .10, 1.9), smooth=.3), 'ShopWhite': dict(color=(.52, .54, .53), smooth=.55),
    'Rope': dict(tex='T_Rope', normal=1.4), 'Dress': dict(tex='T_Dress', mode='clip', two_sided=True, smooth=.42),
    'Hair': dict(tex='T_Hair', mode='clip', two_sided=True, smooth=.62, cutoff=.35), 'Skin': dict(tex='T_Skin', tile=.6), 'Face': dict(tex='T_Face'),
    'Scalp': dict(color=(.011, .010, .011), smooth=.22),
    'Blood': dict(tex='T_Blood', mode='blend', smooth=.90),
    'Glove': dict(tex='T_Leather', color=(.17, .115, .09), tile=.075, normal=.6), 'Coat': dict(tex='T_Cloth', color=(.44, .47, .56), tile=.075, normal=.7),
    'UmbrellaCloth': dict(tex='T_Nylon', color=(.70, .75, .95), tile=.35, two_sided=True), 'UmbrellaMetal': dict(color=(.25, .25, .27), smooth=.75, metal=1.),
    'Handle': dict(tex='T_Wood', color=(.62, .40, .28), tile=.30, smooth=.78),
    'PhoneBody': dict(color=(.010, .010, .012), smooth=.88), 'PhoneScreen': dict(tex='T_Phone_Feed', unlit=True, bright=1.15),
    'PhoneOverlay': dict(tex='T_Phone_Torch', unlit=True, bright=1.15),
    'PhoneBar': dict(tex='T_Phone_Bar', unlit=True, bright=1.15),
}
for k in ('Laundry', 'Noodle', 'Repair', 'Books', 'Pharmacy', 'Pawn', 'Video', 'Cafe', 'Florist', 'Mart'):
    MATS['Sign' + k] = dict(tex='T_Sign_' + k, emis_tex='T_Sign_' + k, emis=(1, 1, 1, 2.2), smooth=.8)
    MATS['Interior' + k] = dict(tex='T_Interior_' + k, emis_tex='T_Interior_' + k, emis=(1, 1, 1, 1.25), smooth=.2)
for k in ('Open', 'Hotel', 'Bar'):
    MATS['Neon' + k] = dict(tex='T_Neon_' + k, emis_tex='T_Neon_' + k, emis=(1, 1, 1, 4.), smooth=.8)

_img = {}


def image(name, data=False):
    key = (name, data)
    if key not in _img:
        im = bpy.data.images.load(os.path.join(TEX, name + '.png'), check_existing=False)
        im.name = name
        if data:
            im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        _img[key] = im
    return _img[key]


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    link = nt.links.new
    col = d.get('color', (1, 1, 1))
    mode = d.get('mode', 'opaque')
    b.inputs['Metallic'].default_value = d.get('metal', 0)
    b.inputs['Roughness'].default_value = 1 - d.get('smooth', .5)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Alpha'].default_value = d.get('alpha', 1)
    if 'tex' in d:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = image(d['tex'])
        t.interpolation = 'Linear'
        out = t.outputs['Color']
        if 'color' in d:
            mx = nt.nodes.new('ShaderNodeMix')
            mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1
            link(out, mx.inputs[6]); mx.inputs[7].default_value = (*col, 1)
            out = mx.outputs[2]
        link(out, b.inputs['Base Color'])
        if mode != 'opaque':
            a = t.outputs['Alpha']
            if mode == 'clip':
                g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'
                g.inputs[1].default_value = d.get('cutoff', .5)
                link(a, g.inputs[0]); a = g.outputs[0]
            link(a, b.inputs['Alpha'])
        elif 'smooth' not in d:
            inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1
            link(t.outputs['Alpha'], inv.inputs[1]); link(inv.outputs[0], b.inputs['Roughness'])
        if os.path.exists(os.path.join(TEX, d['tex'] + '_N.png')):
            tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = image(d['tex'] + '_N', True)
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = d.get('normal', 1.)
            link(tn.outputs['Color'], nm.inputs['Color']); link(nm.outputs['Normal'], b.inputs['Normal'])
        if d.get('unlit'):
            link(t.outputs['Color'], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = d.get('bright', 1)
            b.inputs['Base Color'].default_value = (0, 0, 0, 1)
            for l in list(b.inputs['Base Color'].links):
                nt.links.remove(l)
    if 'emis' in d:
        e = d['emis']
        b.inputs['Emission Color'].default_value = (*e[:3], 1)
        b.inputs['Emission Strength'].default_value = e[3]
        if 'emis_tex' in d:
            link(nt.nodes['Image Texture'].outputs['Color'], b.inputs['Emission Color'])
    m.use_backface_culling = not d.get('two_sided', False)
    if not d.get('two_sided'):                           # preview culls back faces exactly like Unity will
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        cull = nt.nodes.new('ShaderNodeMath'); cull.operation = 'SUBTRACT'
        cull.inputs[0].default_value = d.get('alpha', 1)
        link(geo.outputs['Backfacing'], cull.inputs[1]); cull.use_clamp = True
        out = cull.outputs[0]
        if b.inputs['Alpha'].links:
            mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
            link(b.inputs['Alpha'].links[0].from_socket, mul.inputs[0]); link(out, mul.inputs[1]); out = mul.outputs[0]
        link(out, b.inputs['Alpha'])
    return m


class MB:
    """Mesh builder. Faces are counter-clockwise seen from outside; UVs are world-scaled."""

    def __init__(self, name, mtx=None):
        self.name, self.v, self.f, self.uv, self.m, self.s = name, [], [], [], [], []
        self.mtx = mtx or Matrix.Identity(4)

    def at(self, mtx):
        self.mtx = mtx
        return self

    def at_(self, x, y, z):                              # nested move, undone by back_()
        self._keep, self.mtx = self.mtx, self.mtx @ Matrix.Translation((x, y, z))
        return self

    def back_(self):
        self.mtx = self._keep

    def poly(self, pts, mat, uv=None, smooth=False):
        pts = [Vector(p) for p in pts]
        if uv is None:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            a = max(range(3), key=lambda i: abs(n[i]))
            tile = MATS[mat].get('tile', 1.)
            if a == 2:
                uv = [(p.x / tile, p.y / tile) for p in pts]
            elif a == 1:
                uv = [(p.x / tile * (1 if n.y < 0 else -1), p.z / tile) for p in pts]
            else:
                uv = [(p.y / tile * (1 if n.x > 0 else -1), p.z / tile) for p in pts]
        i = len(self.v)
        self.v += [tuple(self.mtx @ p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.uv.append(uv); self.m.append(mat); self.s.append(smooth)

    def rect(self, x0, x1, z0, z1, y, mat, uv=None, back=False):
        """Upright rectangle facing -Y (or +Y when back)."""
        p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        u = [(0, 0), (1, 0), (1, 1), (0, 1)] if uv == 'fit' else uv
        if back:
            p = [p[1], p[0], p[3], p[2]]
        self.poly(p, mat, u)

    def box(self, a, b, mat, skip='', faces=None):
        (x0, y0, z0), (x1, y1, z1) = a, b
        q = {'-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], '+y': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
             '-x': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
             '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], '-z': [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]}
        for k, p in q.items():
            if k not in skip.split():
                self.poly(p, (faces or {}).get(k, mat))

    def cbox(self, c, s, mat, skip='', rot=0):
        keep = self.mtx
        self.mtx = keep @ Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z')
        self.box((-s[0] / 2, -s[1] / 2, -s[2] / 2), (s[0] / 2, s[1] / 2, s[2] / 2), mat, skip)
        self.mtx = keep

    def lathe(self, prof, mat, seg=20, smooth=True, squash=None, vscale=1.):
        """prof: [(radius, z), ...] revolved round Z, outside faces out when z rises."""
        tile = MATS[mat].get('tile', 1.)
        for i in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            for k in range(seg):
                a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
                R = max(r0, r1)
                pts = [(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0),
                       (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r1 * math.cos(a0), r1 * math.sin(a0), z1)]
                uv = [(a0 * R / tile, z0 / tile * vscale), (a1 * R / tile, z0 / tile * vscale), (a1 * R / tile, z1 / tile * vscale), (a0 * R / tile, z1 / tile * vscale)]
                if r0 < 1e-6:
                    pts, uv = pts[1:], uv[1:]
                elif r1 < 1e-6:
                    pts, uv = pts[:3], uv[:3]
                self.poly(pts, mat, uv, smooth)

    def tube(self, pts, r, mat, seg=8, caps=True, smooth=True, uvscale=None):
        pts = [Vector(p) for p in pts]
        rs = r if hasattr(r, '__len__') else [r] * len(pts)
        tile = uvscale or MATS[mat].get('tile', 1.)
        up = Vector((0, 0, 1)) if abs((pts[1] - pts[0]).normalized().z) < .9 else Vector((1, 0, 0))
        rings, L = [], 0
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(up).normalized(); b = a.cross(t).normalized(); up = b
            if i:
                L += (p - pts[i - 1]).length
            rings.append(([p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * rs[i] for k in range(seg)], L))
        for i in range(len(rings) - 1):
            (A, la), (B, lb) = rings[i], rings[i + 1]
            for k in range(seg):
                j = (k + 1) % seg
                c = 2 * math.pi * max(rs[i], .001)
                uv = [(k / seg * c / tile, la / tile), ((k + 1) / seg * c / tile, la / tile), ((k + 1) / seg * c / tile, lb / tile), (k / seg * c / tile, lb / tile)]
                self.poly([A[j], A[k], B[k], B[j]], mat, [uv[1], uv[0], uv[3], uv[2]], smooth)
        if caps:
            self.poly(rings[0][0], mat); self.poly(rings[-1][0][::-1], mat)

    def build(self, coll=None, weld=None):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        names = list(dict.fromkeys(self.m))
        for n in names:
            me.materials.append(material(n))
        idx = {n: i for i, n in enumerate(names)}
        me.polygons.foreach_set('material_index', [idx[n] for n in self.m])
        me.polygons.foreach_set('use_smooth', self.s)
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', [c for f in self.uv for p in f for c in p])
        me.validate(); me.update()
        if weld is not False and (weld or any(self.s)):       # curved surfaces must share vertices to shade smoothly; flat ones may be two-sided
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if weld or all(f.smooth for f in v.link_faces)], dist=1e-5)
            bm.to_mesh(me); bm.free()
            me.set_sharp_from_angle(angle=math.radians(62))
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        return ob


# ------------------------------------------------------------------ SDF meshing
def seg_dist(P, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1), t


def cap(P, a, b, ra, rb=None):
    d, t = seg_dist(P, a, b)
    rb = ra if rb is None else rb
    return d - (ra + (rb - ra) * t)


def ell(P, c, r):
    r = np.asarray(r, float)
    p = P - np.asarray(c)
    k0, k1 = np.linalg.norm(p / r, axis=-1), np.linalg.norm(p / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sdf_mesh(fn, lo, hi, step):
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    ax = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    vol = np.empty(n, np.float32)
    for i, x in enumerate(ax[0]):                        # slice by slice keeps memory low
        Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij')
        vol[i] = fn(np.stack([np.full_like(Y, x), Y, Z], -1))
    v, f, _, _ = marching_cubes(vol, 0., spacing=(step,) * 3)
    return v + lo, f[:, ::-1]


def sdf_object(name, fn, lo, hi, step, mat, ratio=.35, tile=.3, smooth=2):
    v, f = sdf_mesh(fn, lo, hi, step)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.validate(); me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        m = ob.modifiers.new('s', 'SMOOTH'); m.iterations = smooth; m.factor = .5
    if ratio < 1:
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    bake_modifiers(ob)
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    box_uv(ob, tile)
    me.materials.append(material(mat))
    return ob


def bake_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data
    ob.modifiers.clear(); ob.data = me
    me.name = ob.name
    bpy.data.meshes.remove(old)


def box_uv(ob, tile):
    me = ob.data
    uv = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
    for p in me.polygons:
        a = max(range(3), key=lambda i: abs(p.normal[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][0] / tile, ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][1] / tile


def join(obs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name; obs[0].data.name = name
    return obs[0]


# ------------------------------------------------------------------ export
def export(objs, fname):
    p = MB('_AxisProbe')
    p.cbox((3, 5, 1), (.02, .02, .02), 'Rubber')
    probe = p.build()
    bpy.ops.object.select_all(action='DESELECT')
    for o in list(objs) + [probe]:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    os.makedirs(MODELS, exist_ok=True)
    rig = any(o.type == 'ARMATURE' for o in objs)
    bpy.ops.export_scene.fbx(filepath=os.path.join(MODELS, fname + '.fbx'), use_selection=True, object_types={'MESH', 'EMPTY', 'ARMATURE'},
                             axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=not rig,
                             mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, path_mode='STRIP', use_armature_deform_only=False)
    bpy.data.objects.remove(probe)
    n = sum(len(pl.vertices) - 2 for o in objs if o.type == 'MESH' for pl in o.data.polygons)
    print(f'EXPORT {fname}: {len(objs)} objects, {n} tris')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _img.clear()
    bpy.context.scene.unit_settings.system = 'METRIC'
    import addon_utils
    addon_utils.enable('io_scene_fbx')


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def move_to(obs, coll):
    for o in obs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
