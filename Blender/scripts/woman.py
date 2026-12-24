"""The hanging woman: SDF body, lofted dress, card hair, 47-bone rig.
Rest pose is the hanging pose (toes at z = 0, facing -Y), so limp motion deforms cleanly."""
import json, math, os
import numpy as np
import bpy
from mathutils import Vector
from common import *

J = {  # joint positions, left side is +X (her left when facing -Y)
    'hips': (0, .005, 1.02), 'spine': (0, .010, 1.16), 'chest': (0, .012, 1.32), 'neck': (0, .014, 1.515), 'head': (0, .006, 1.605), 'headtop': (0, .008, 1.825),
    'shoulder': (.155, .012, 1.460), 'elbow': (.212, .022, 1.195), 'wrist': (.243, -.008, .955), 'fingers': (.256, -.030, .790),
    'hip': (.082, .008, .985), 'knee': (.083, -.012, .575), 'ankle': (.080, .022, .165), 'toe': (.084, -.062, .004),
}


def mir(p, s):
    return (p[0] * s, p[1], p[2])


def body_sdf():
    parts = []
    def add(a, b, ra, rb, k=.03, side=0):
        parts.append((a, b, ra, rb, k))
    add((0, .01, 1.03), (0, .012, 1.20), .092, .078)
    add((0, .012, 1.20), (0, .010, 1.36), .080, .098)
    add((-.075, .012, 1.40), (.075, .012, 1.40), .070, .070)
    add((0, .016, 1.42), (0, .012, 1.60), .052, .0455, .035)
    for s in (-1, 1):
        m = lambda n: mir(J[n], s)
        add((s * .045, .012, 1.485), mir((.150, .012, 1.462), s), .036, .037, .035)
        add(m('shoulder'), m('elbow'), .0385, .0300, .02)
        add(m('elbow'), m('wrist'), .0305, .0205, .015)
        add((s * .040, .018, 1.00), m('hip'), .088, .086, .03)
        add(m('hip'), m('knee'), .078, .0455, .03)
        add(m('knee'), (s * .083, .026, .42), .0440, .0480, .02)
        add((s * .083, .026, .42), m('ankle'), .0480, .0275, .02)
        add(m('ankle'), (s * .080, .034, .125), .0300, .0270, .015)
        add(m('ankle'), (s * .083, -.030, .062), .0270, .0250, .02)
        add((s * .070, -.030, .058), (s * .098, -.028, .060), .0200, .0180, .015)
        for i in range(5):                               # toes
            x = .064 + i * .0095
            L = 1 - i * .10
            add((s * x, -.036, .046), (s * x, -.040 - .024 * L, .046 - .036 * L), .0095 - .0008 * i, .0075 - .0008 * i, .006)
        w = np.array(m('wrist'))
        d = np.array([s * .055, -.12, -1.]); d /= np.linalg.norm(d)
        across = np.array([s * .15, -.98, .10]); across /= np.linalg.norm(across)   # knuckle row runs front to back
        inward = np.cross(d, across) * -s
        if inward[0] * s > 0:
            inward = -inward
        for i, (o, L, r) in enumerate([(-.026, .066, .0080), (-.009, .073, .0082), (.008, .069, .0080), (.024, .054, .0070)]):
            k = w + d * .082 - across * o
            add(tuple(w), tuple(k), .0165, .0120, .012)
            p, q = k, 0
            for c, f in ((.12, .44), (.28, .32), (.24, .24)):
                q += c
                n = p + (d * math.cos(q) + inward * math.sin(q)) * L * f * 1.12
                add(tuple(p), tuple(n), r, r * .90, .004); r *= .90; p = n
        t0 = w + d * .022 + across * .020
        t1 = t0 + (d * .75 + across * .55 + inward * .25) / 1. * .045
        t2 = t1 + (d * .95 + across * .15 + inward * .25) * .034
        add(tuple(w), tuple(t0), .0165, .0140, .012); add(tuple(t0), tuple(t1), .0125, .0095, .008); add(tuple(t1), tuple(t2), .0092, .0075, .004)
    boxes = []
    for a, b, ra, rb, k in parts:
        r = max(ra, rb) + .05
        boxes.append((np.minimum(a, b) - r, np.maximum(a, b) + r))
    def fn(P):
        d = np.full(P.shape[:-1], .05)
        x = P[0, 0, 0]
        for (a, b, ra, rb, k), (lo, hi) in zip(parts, boxes):
            if lo[0] <= x <= hi[0]:
                d = smin(d, cap(P, a, b, ra, rb), k)
        return d
    return fn


def head_sdf():
    c = np.array([0, .010, 1.715])
    def fn(P):
        Q = P.copy()
        Q[..., 0] = np.abs(Q[..., 0])
        d = ell(P, c + (0, .008, .012), (.0735, .094, .098))
        d = smin(d, ell(P, c + (0, -.030, -.058), (.050, .052, .058)), .03)      # jaw, hanging
        d = smin(d, ell(P, c + (0, -.058, -.103), (.024, .020, .016)), .02)      # chin
        d = smin(d, cap(P, c + (0, -.082, -.004), c + (0, -.099, -.036), .0085, .0110), .012)
        d = smin(d, ell(Q, c + (.043, -.052, -.030), (.022, .024, .014)), .018)  # cheekbones
        d = smin(d, cap(Q, c + (.008, -.080, .018), c + (.048, -.064, .020), .0095, .0075), .014)
        d = smax(d, -ell(Q, c + (.0325, -.092, -.004), (.0195, .022, .0140)), .010)
        d = np.minimum(d, ell(Q, c + (.0325, -.068, -.004), (.0130, .0130, .0130)))
        d = smax(d, -ell(P, c + (0, -.090, -.066), (.0150, .036, .0215)), .008)  # slack mouth
        d = smin(d, cap(P, (0, .014, 1.50), (0, .016, 1.64), .049, .046), .03)
        return d
    return fn


def dress():
    secs = [  # z, half-width x, half-depth y, centre y, fold amplitude
        (1.500, .078, .064, .014, 0), (1.492, .112, .076, .014, 0), (1.470, .172, .092, .012, .002), (1.435, .188, .108, .010, .003), (1.380, .172, .124, .006, .004),
        (1.320, .160, .130, .004, .005), (1.240, .146, .118, .006, .006), (1.160, .140, .110, .008, .008), (1.080, .162, .124, .010, .010), (1.000, .186, .138, .012, .013),
        (.900, .200, .152, .012, .018), (.800, .212, .166, .012, .023), (.700, .224, .180, .010, .028), (.600, .237, .194, .008, .032), (.500, .250, .207, .006, .036),
        (.410, .261, .218, .004, .040), (.330, .270, .226, .002, .043)]
    b = MB('Dress')
    seg = 72
    z0, z1 = secs[-1][0], secs[0][0]
    R = []
    for z, rx, ry, cy, amp in secs:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg - math.pi / 2          # u = 0 at her front
            f = amp * (math.sin(9 * a + 1.3 + (1.5 - z) * 1.1) * .65 + math.sin(14 * a + .4) * .35 + .25 * math.sin(5 * a + 2 + z * 3))
            ring.append((math.cos(a) * (rx + f), cy + math.sin(a) * (ry + f), z + .012 * math.sin(3 * a + 1) * (z < .5)))
        R.append(ring)
    for i in range(len(R) - 1):
        v0, v1 = (secs[i][0] - z0) / (z1 - z0), (secs[i + 1][0] - z0) / (z1 - z0)
        for k in range(seg):
            j = (k + 1) % seg
            b.poly([R[i + 1][k], R[i + 1][j], R[i][j], R[i][k]], 'Dress', [(k / seg, v1), ((k + 1) / seg, v1), ((k + 1) / seg, v0), (k / seg, v0)], True)
    for s in (-1, 1):                                    # torn cap sleeves
        a, c = Vector(mir(J['shoulder'], s)), Vector(mir(J['elbow'], s))
        d = (c - a).normalized(); u = d.cross(Vector((0, 1, 0))).normalized(); w = d.cross(u)
        rows = []
        for i in range(7):
            t = i / 6
            rows.append([a + d * (-.045 + t * .20) + (u * math.cos(q) + w * math.sin(q)) * ((.046 + .012 * t) * (.55 + .45 * min(1, t * 4)) + .004 * math.sin(4 * q + t * 5) * t)
                         for q in (2 * math.pi * k / 24 for k in range(24))])
        for i in range(6):
            for k in range(24):
                j = (k + 1) % 24
                uv = lambda kk, ii: (.1 + kk / 24 * .4 + (.4 if s > 0 else 0), .62 - ii / 6 * .56)
                b.poly([rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k]], 'Dress', [uv(k, i), uv(k + 1, i), uv(k + 1, i + 1), uv(k, i + 1)], True)
    return b.build(weld=True)


HAIR_AZ = [-60, -120, 180, 0, 60, 120]                   # chain azimuths, degrees; -90 is her face
SKIRT_AZ = [-60, -120, 180, 0, 60, 120]
HEAD_C, HEAD_R = np.array([0, .018, 1.724]), np.array([.080, .101, .106])


def hair_point(az, s, off):
    """s in metres from the parting: over the skull first, then straight down over the shoulders."""
    a = math.radians(az)
    arc = 0.165
    if s < arc:
        th = math.radians(8 + 92 * s / arc)
        n = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)])
        return HEAD_C + n * (HEAD_R + off)
    p = HEAD_C + np.array([math.cos(a), math.sin(a), 0]) * (HEAD_R + off)
    d = s - arc
    front = math.sin(a) < 0
    ty = (-.150 if front else .150) + math.copysign(off, -1 if front else 1)
    tx = max(-.135, min(.135, p[0] * 1.15))
    k = min(1, d / .26); k = k * k * (3 - 2 * k)
    return np.array([p[0] + (tx - p[0]) * k, p[1] + (ty - p[1]) * k, p[2] - .018 - d])


def hair():
    r = np.random.default_rng(4)
    b = MB('Hair')
    strips = []
    for layer, (off, n, w) in enumerate([(.004, 22, .050), (.011, 20, .046), (.018, 15, .040)]):
        for i in range(n):
            az = -90 + 360 * (i + .5) / n + r.uniform(-5, 5)
            d = (az + 90 + 180) % 360 - 180                 # angle away from the middle of the face
            if -46 < d < 23:
                continue                                   # an off-centre slit: one eye and the mouth
            strips.append((az, off + r.uniform(0, .004), w * r.uniform(.85, 1.2), r.uniform(.52, .88) * (.92 if abs(d) < 60 else 1)))
    for az, off, w, L in strips:
        n = 18
        L += .165
        prev = None
        wob = r.uniform(0, 6)
        for i in range(n + 1):
            t = i / n
            s = t * L
            p = hair_point(az, s, off)
            q = hair_point(az + 2, s, off)
            tan = q - p; tan[2] = 0
            tan /= max(np.linalg.norm(tan), 1e-6)
            ww = w * (.35 + .65 * min(1, s / .09)) * (1 - .45 * max(0, t - .45) / .55)
            p = p + tan * (.016 * math.sin(t * 8 + wob) * t + .006 * math.sin(t * 19 + wob * 2) * t)
            c = (p - tan * ww / 2, p + tan * ww / 2, 1 - t)
            if prev:
                b.poly([c[0], c[1], prev[1], prev[0]], 'Hair', [(0, c[2]), (1, c[2]), (1, prev[2]), (0, prev[2])], True)
            prev = c
    cards = b.build(weld=False)
    me = cards.data                                      # weld strips only along their own length
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    capb = MB('Scalp')
    seg, rows = 28, 14
    def sp(i, k):
        a = 2 * math.pi * k / seg
        front = max(0, -math.sin(a)) ** 1.5
        th = math.pi * (.70 - .40 * front) * i / rows
        n = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)])
        return HEAD_C + n * HEAD_R
    for i in range(rows):
        for k in range(seg):
            q = [sp(i, k), sp(i + 1, k), sp(i + 1, k + 1), sp(i, k + 1)]
            capb.poly(q if i else q[:3], 'Scalp', [(0, 0)] * (4 if i else 3), True)
    return cards, capb.build(weld=True)


# ------------------------------------------------------------------ rig
def bone_table():
    B = [('Hips', None, J['hips'], J['spine']), ('Spine', 'Hips', J['spine'], J['chest']), ('Chest', 'Spine', J['chest'], J['neck']),
         ('Neck', 'Chest', J['neck'], J['head']), ('Head', 'Neck', J['head'], J['headtop'])]
    for s, n in ((1, 'L'), (-1, 'R')):
        m = lambda k: mir(J[k], s)
        B += [('UpperArm_' + n, 'Chest', m('shoulder'), m('elbow')), ('Forearm_' + n, 'UpperArm_' + n, m('elbow'), m('wrist')), ('Hand_' + n, 'Forearm_' + n, m('wrist'), m('fingers')),
              ('Thigh_' + n, 'Hips', m('hip'), m('knee')), ('Shin_' + n, 'Thigh_' + n, m('knee'), m('ankle')), ('Foot_' + n, 'Shin_' + n, m('ankle'), m('toe'))]
    for i, az in enumerate(HAIR_AZ):
        pts = [tuple(hair_point(az, s, .010)) for s in (.13, .34, .60, .90)]
        for k in range(3):
            B.append((f'Hair{i}_{k}', f'Hair{i}_{k - 1}' if k else 'Head', pts[k], pts[k + 1]))
    for i, az in enumerate(SKIRT_AZ):
        a = math.radians(az)
        pts = [(math.cos(a) * rx, .008 + math.sin(a) * ry, z) for z, rx, ry in ((.98, .180, .135), (.66, .225, .182), (.35, .262, .218))]
        for k in range(2):
            B.append((f'Skirt{i}_{k}', f'Skirt{i}_{k - 1}' if k else 'Hips', pts[k], pts[k + 1]))
    return B


def weights(V, table, names, power=4, top=4, mask=None):
    D = np.stack([seg_dist(V, table[n][2], table[n][3])[0] for n in names], 1) + 1e-3
    W = D ** -power
    if mask is not None:
        W *= mask(V, names)
    idx = np.argsort(-W, 1)[:, top:]
    np.put_along_axis(W, idx, 0, 1)
    return W / W.sum(1, keepdims=True)


def chain_weights(V, table, prefix, azs, nb, centre, root, zroot, blend):
    names = [root] + [f'{prefix}{i}_{k}' for i in range(len(azs)) for k in range(nb)]
    W = np.zeros((len(V), len(names)))
    az = np.degrees(np.arctan2((V[:, 1] - centre[1]) / centre[3], (V[:, 0] - centre[0]) / centre[2]))
    d = np.stack([np.abs((az - a + 180) % 360 - 180) for a in azs], 1)
    wa = np.clip(1 - d / 62, 0, 1) ** 1.3 + 1e-6
    wa /= wa.sum(1, keepdims=True)
    for i in range(len(azs)):
        zs = np.array([table[f'{prefix}{i}_{k}'][2][2] for k in range(nb)])
        mids = [zroot] + [(zs[k] + (zs[k + 1] if k + 1 < nb else table[f'{prefix}{i}_{nb - 1}'][3][2])) / 2 for k in range(nb)]
        prev = np.ones(len(V))
        for k in range(nb):
            joint = zs[k]
            t = np.clip((joint + blend - V[:, 2]) / (2 * blend), 0, 1)
            t = t * t * (3 - 2 * t)
            if k:
                W[:, 1 + i * nb + k - 1] -= wa[:, i] * np.minimum(prev, t)
            else:
                W[:, 0] += wa[:, i] * (1 - t)
            W[:, 1 + i * nb + k] += wa[:, i] * t
            prev = t
    W = np.clip(W, 0, None)
    idx = np.argsort(-W, 1)[:, 4:]
    np.put_along_axis(W, idx, 0, 1)
    return names, W / W.sum(1, keepdims=True)


def build():
    body = sdf_object('Body', body_sdf(), (-.32, -.14, -.01), (.32, .16, 1.62), .0042, 'Skin', ratio=.16, tile=.6, smooth=1)
    head = sdf_object('HeadMesh', head_sdf(), (-.10, -.115, 1.53), (.10, .13, 1.85), .0032, 'Face', ratio=.30, smooth=1)
    uv = head.data.uv_layers[0].data
    for l in head.data.loops:
        c = head.data.vertices[l.vertex_index].co
        uv[l.index].uv = (c.x / .26 + .5, (c.z - 1.711) / .26 + .5)
    gown = dress()
    cards, scalp = hair()
    B = bone_table()
    table = {b[0]: b for b in B}
    arm = bpy.data.armatures.new('Rig')
    rig = bpy.data.objects.new('Woman', arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for n, parent, h, t in B:
        e = arm.edit_bones.new(n); e.head, e.tail = h, t
        if parent:
            e.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')

    def skin(ob, names, W):
        for i, n in enumerate(names):
            g = ob.vertex_groups.new(name=n)
            for v in np.nonzero(W[:, i] > .004)[0]:
                g.add([int(v)], float(W[v, i]), 'REPLACE')
        ob.parent = rig
        m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = rig

    P = lambda ob: np.array([v.co for v in ob.data.vertices])
    core = [b[0] for b in B if not b[0].startswith(('Hair', 'Skirt'))]

    def sides(V, names):
        M = np.ones((len(V), len(names)))
        for i, n in enumerate(names):
            if n.endswith(('_L', '_R')):
                s = 1 if n.endswith('_L') else -1
                M[:, i] = np.where(V[:, 0] * s > -.004, 1, 0)
                if n[:3] in ('Upp', 'For', 'Han'):       # arms never grab hips or thighs, and vice versa
                    M[:, i] *= np.abs(V[:, 0]) > (.118 if n[:3] == 'Upp' else .165)
                else:
                    M[:, i] *= (np.abs(V[:, 0]) < .172) & (V[:, 2] < 1.08)
            elif n in ('Hips', 'Spine', 'Chest'):
                M[:, i] = np.where(np.abs(V[:, 0]) > .185, 0, 1)
            elif n in ('Neck', 'Head'):
                M[:, i] = np.abs(V[:, 0]) < .12
        return M + 1e-9
    V = P(body); skin(body, core, weights(V, table, core, mask=sides))
    V = P(head)
    t = np.clip((V[:, 2] - 1.545) / .055, 0, 1)
    skin(head, ['Neck', 'Head'], np.stack([1 - t, t], 1))
    V = P(scalp); skin(scalp, ['Head'], np.ones((len(V), 1)))
    V = P(cards)
    n, W = chain_weights(V, table, 'Hair', HAIR_AZ, 3, (0, .010, 1, 1), 'Head', 1.80, .085)
    skin(cards, n, W)
    V = P(gown)
    n, W = chain_weights(V, table, 'Skirt', SKIRT_AZ, 2, (0, .008, .2, .17), 'Hips', 1.0, .10)
    up = [k for k in ('Hips', 'Spine', 'Chest', 'UpperArm_L', 'UpperArm_R')]
    def dm(V, names):
        M = np.ones((len(V), len(names)))
        for i, nm in enumerate(names):
            if nm.startswith('Upper'):
                s = 1 if nm.endswith('_L') else -1
                M[:, i] = (V[:, 0] * s > .13) * (V[:, 2] > 1.22) * np.clip((V[:, 0] * s - .13) / .04, .02, 1)
        return M + 1e-9
    Wu = weights(V, table, up, mask=dm)
    mix = np.clip((V[:, 2] - .98) / .14, 0, 1); mix = (mix * mix * (3 - 2 * mix))[:, None]
    alln = up + [k for k in n if k != 'Hips']
    WW = np.zeros((len(V), len(alln)))
    WW[:, :5] = Wu * mix
    WW[:, 0] += (W[:, :1] * (1 - mix))[:, 0]
    WW[:, 5:] = W[:, 1:] * (1 - mix)
    idx = np.argsort(-WW, 1)[:, 4:]; np.put_along_axis(WW, idx, 0, 1); WW /= WW.sum(1, keepdims=True)
    skin(gown, alln, WW)
    data = dict(bones=[dict(name=n, parent=p or '', head=dict(x=h[0], y=h[2], z=h[1]), tail=dict(x=t[0], y=t[2], z=t[1])) for n, p, h, t in B])
    data = json.loads(json.dumps(data, default=float))
    for bone in data['bones']:
        for k in ('head', 'tail'):
            bone[k] = {a: round(v, 5) for a, v in bone[k].items()}
    with open(os.path.join(ROOT, 'Assets', 'Data', 'woman_rig.json'), 'w') as f:
        json.dump(data, f, indent=1)
    return [rig, body, head, gown, cards, scalp]
