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
    add((0, .016, 1.42), (0, .014, 1.565), .052, .0440, .035)
    for s in (-1, 1):
        m = lambda n: mir(J[n], s)
        add((s * .045, .012, 1.485), mir((.150, .012, 1.462), s), .036, .037, .035)
        add(m('shoulder'), m('elbow'), .0385, .0300, .02)
        add(m('elbow'), m('wrist'), .0305, .0205, .015)
        add((s * .040, .018, 1.00), m('hip'), .088, .086, .03)
        add(m('hip'), m('knee'), .078, .0455, .03)
        add(m('knee'), (s * .083, .026, .42), .0440, .0480, .02)
        add((s * .083, .026, .42), m('ankle'), .0480, .0275, .02)
        X = lambda x, y, z: (s * x, y, z)                # her feet point straight down, big toe on the inside
        add(m('ankle'), X(.081, .050, .128), .0300, .0245, .015)
        add(m('ankle'), X(.068, -.022, .074), .0265, .0185, .02)
        add(m('ankle'), X(.098, -.012, .082), .0245, .0155, .02)
        add(X(.081, .050, .128), X(.100, .006, .086), .0220, .0150, .02)
        add(X(.068, -.022, .074), X(.100, -.013, .082), .0175, .0145, .012)
        for x, y, z, L, r0, r1 in ((.0655, -.026, .062, .050, .0118, .0098), (.0835, -.024, .064, .046, .0088, .0070), (.0955, -.021, .067, .041, .0082, .0066), (.1060, -.017, .071, .035, .0077, .0062), (.1150, -.012, .076, .029, .0072, .0060)):
            a, c = X(x, y, z), X(x + .001, y - L * .42, z - L * .62)
            add(a, c, r0, r1 + .0006, .0035); add(c, X(x + .001, y - L * .56, z - L), r1 + .0006, r1, .003)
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
        d = np.minimum(d, ell(Q, c + (.0325, -.0690, -.004), (.0130, .0130, .0130)))
        lid = ell(Q, c + (.0325, -.0690, -.004), (.0162, .0152, .0152))          # heavy upper lids, half down
        d = smin(d, np.maximum(lid, (c[2] + .0010 - (Q[..., 0] - .0325) * .12) - P[..., 2]), .003)
        d = smin(d, np.maximum(ell(Q, c + (.0325, -.0690, -.004), (.0158, .0146, .0150)), P[..., 2] - (c[2] - .0125)), .003)
        d = smin(d, cap(Q, c + (0, -.0835, -.0475), c + (.0165, -.0745, -.0560), .0050, .0035), .006)      # lips
        d = smin(d, cap(Q, c + (0, -.0790, -.0850), c + (.0155, -.0725, -.0740), .0054, .0035), .006)
        d = smax(d, -ell(P, c + (0, -.090, -.066), (.0135, .036, .0165)), .005)  # slack mouth
        d = smin(d, cap(P, (0, .014, 1.50), (0, .016, 1.64), .049, .046), .03)
        return d
    return fn


def dress():
    secs = [  # z, half-width x, half-depth y, centre y, fold amplitude
        (1.380, .170, .124, .006, .004), (1.320, .160, .130, .004, .005), (1.240, .146, .118, .006, .006), (1.160, .140, .110, .008, .008), (1.080, .162, .124, .010, .010), (1.000, .186, .138, .012, .013),
        (.900, .200, .152, .012, .018), (.800, .212, .166, .012, .023), (.700, .224, .180, .010, .028), (.600, .237, .194, .008, .032), (.500, .250, .207, .006, .036),
        (.410, .261, .218, .004, .040), (.330, .270, .226, .002, .043)]
    b = MB('Dress')
    seg = 72
    z0, z1 = secs[-1][0], 1.53
    ang = [2 * math.pi * k / seg - math.pi / 2 for k in range(seg)]          # u = 0 at her front
    R, V = [], []
    for z, rx, ry, cy, amp in secs:
        ring = []
        for a in ang:
            f = amp * (math.sin(9 * a + 1.3 + (1.5 - z) * 1.1) * .65 + math.sin(14 * a + .4) * .35 + .25 * math.sin(5 * a + 2 + z * 3))
            ring.append(Vector((math.cos(a) * (rx + f), cy + math.sin(a) * (ry + f), z + .012 * math.sin(3 * a + 1) * (z < .5))))
        R.append(ring); V.append((z - z0) / (z1 - z0))
    mix = lambda p, q, t: p + (q - p) * t
    base, top = list(R[0]), 7                            # yoke: up the chest, over the shoulders, in to a wide torn neckline
    for i in range(1, top + 1):
        t = i / top
        ring = []
        for k, a in enumerate(ang):
            ca, sa = math.cos(a), math.sin(a)
            c = abs(ca) ** 1.4
            P = [base[k],
                 Vector((ca * mix(.172, .212, c), .008 + sa * mix(.119, .080, c), mix(1.432, 1.486, c))),
                 Vector((ca * mix(.150, .158, c), .012 + sa * mix(.100, .070, c), mix(1.478, 1.540, c))),
                 Vector((ca * mix(.098, .076, c), .013 + sa * mix(.072, .058, c), mix(1.484 if sa < 0 else 1.500, 1.533, c) + .004 * math.sin(7 * a + 1)))]
            u = 1 - t
            ring.append(P[0] * u ** 3 + P[1] * 3 * u * u * t + P[2] * 3 * u * t * t + P[3] * t ** 3)
        R.insert(0, ring); V.insert(0, mix((1.38 - z0) / (z1 - z0), .995, t))
    for i in range(len(R) - 1):
        v0, v1 = V[i], V[i + 1]
        for k in range(seg):
            j = (k + 1) % seg
            b.poly([R[i + 1][k], R[i + 1][j], R[i][j], R[i][k]], 'Dress', [(k / seg, v1), ((k + 1) / seg, v1), ((k + 1) / seg, v0), (k / seg, v0)], True)
    for s in (-1, 1):                                    # torn cap sleeves, set into the yoke
        a, c = Vector(mir(J['shoulder'], s)), Vector(mir(J['elbow'], s))
        d = (c - a).normalized(); u = d.cross(Vector((0, 1, 0))).normalized(); w = d.cross(u)
        rows = []
        for at, r in ((-.066, .001), (-.060, .022), (-.046, .040), (-.026, .052), (-.004, .0585), (.018, .0605), (.044, .0600), (.076, .0605), (.108, .062), (.140, .064), (.168, .068)):
            rows.append([a + d * at + (u * math.cos(q) + w * math.sin(q)) * (r + .0045 * math.sin(4 * q + at * 26) * min(1, max(0, at) / .08)) for q in (2 * math.pi * k / 28 for k in range(28))])
        for i in range(len(rows) - 1):
            for k in range(28):
                j = (k + 1) % 28
                uv = lambda kk, ii: ((.25 if s > 0 else .75) + (kk / 28 - .5) * .34, .87 - ii / (len(rows) - 1) * .82)
                b.poly([rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k]], 'Dress', [uv(k, i), uv(k + 1, i), uv(k + 1, i + 1), uv(k, i + 1)], True)
    return b.build(weld=True)


HAIR_AZ = [-60, -120, 180, 0, 60, 120]                   # chain azimuths, degrees; -90 is her face
SKIRT_AZ = [-60, -120, 180, 0, 60, 120]
HEAD_C, HEAD_R = np.array([0, .018, 1.724]), np.array([.080, .101, .106])
ARC = .165


def hair_normal(az, u):
    """Direction from the middle of the skull: u = 0 on the parting, 1 where the hair leaves the head."""
    a = math.radians(az)
    d = abs((az + 90 + 180) % 360 - 180)                  # angle away from the face
    y = math.radians(-44 + 66 * min(1, d / 118) ** .8)    # the parting runs from the hairline back to the crown
    n0 = np.array([-.10, math.sin(y), math.cos(y)]); n0 /= np.linalg.norm(n0)
    th = math.radians(100)
    n1 = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)])
    w = math.acos(np.clip(n0 @ n1, -1, 1))
    return (n0 * math.sin((1 - u) * w) + n1 * math.sin(u * w)) / math.sin(w)


def hair_point(az, s, off):
    """s in metres from the parting: over the skull first, then straight down over the shoulders."""
    a = math.radians(az)
    if s < ARC:
        return HEAD_C + hair_normal(az, s / ARC) * (HEAD_R + off)
    p = HEAD_C + hair_normal(az, 1.) * (HEAD_R + off)
    d = s - ARC
    front = math.sin(a) < 0
    ty = (-.158 if front else .158) + math.copysign(off, -1 if front else 1)
    tx = max(-.135, min(.135, p[0] * 1.15))
    k = min(1, d / .26); k = k * k * (3 - 2 * k)
    return np.array([p[0] + (tx - p[0]) * k, p[1] + (ty - p[1]) * k, p[2] - d])


def hair():
    r = np.random.default_rng(4)
    b = MB('Hair')
    N = []                                               # soft normals: hair is lit as a mass, not as flat cards
    strips = []
    for off, n, w in ((.002, 44, .032), (.006, 42, .030), (.011, 38, .028), (.016, 32, .025), (.021, 22, .020)):
        for i in range(n):
            az = -90 + 360 * (i + .5) / n + r.uniform(-4, 4)
            d = (az + 90 + 180) % 360 - 180                 # angle away from the middle of the face
            if -44 < d < 24:
                continue                                   # an off-centre slit: one eye and the mouth
            L = r.uniform(.50, .84) if abs(d) < 80 else r.uniform(.34, .80)
            strips.append((az, off + r.uniform(0, .003), w * r.uniform(.8, 1.25), L, 1.))
    for d, w, L in ((-37, .016, .50), (-25, .011, .36), (-14, .008, .30), (16, .013, .55), (20, .010, .30)):
        strips.append((-90 + d, .031, w, L, .6))          # wet strands stuck across the face
    down = 20
    for az, off, w, L, amp in strips:
        ss_ = [ARC * i / 9 for i in range(9)] + [ARC + L * (i / down) ** 1.45 for i in range(down + 1)]
        prev, wob, roll = None, r.uniform(0, 6), r.uniform(-.25, .25)
        span = min(1., w / .024); u0 = r.uniform(0, 1 - span); u1 = u0 + span          # thin wisps take a slice of the card, not all of it squeezed
        for i, s in enumerate(ss_):
            t = max(0., s - ARC) / L
            grow = min(1, s / .07)
            p = hair_point(az, s, off * (.35 + .65 * grow))
            q = hair_point(az + 2, s, off * (.35 + .65 * grow))
            tan = q - p
            if s >= ARC: tan[2] = 0
            tan /= max(np.linalg.norm(tan), 1e-6)
            if s < ARC:
                out = hair_normal(az, s / ARC) / HEAD_R
            else:
                out = np.array([p[0] * 1.1, (p[1] - .014) * .9, .004])
            out = out / np.linalg.norm(out)
            ww = w * (.45 + .55 * grow) * (1 - .62 * max(0, t - .35) / .65)
            p = p + tan * (.017 * amp * math.sin(t * 7 + wob) * t + .006 * math.sin(t * 17 + wob * 2) * t) + out * (.006 * math.sin(t * 5 + wob * 3) * t)
            side = tan * math.cos(roll * t) + out * math.sin(roll * t)
            c = (p - side * ww / 2, p + side * ww / 2, 1 - s / ss_[-1], out - tan * .45, out + tan * .45)
            if prev:
                b.poly([c[0], c[1], prev[1], prev[0]], 'Hair', [(u0, c[2]), (u1, c[2]), (u1, prev[2]), (u0, prev[2])], True)
                N += [c[3], c[4], prev[4], prev[3]]
            prev = c
    cards = b.build(weld=False)
    me = cards.data
    N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True)
    me.normals_split_custom_set_from_vertices([tuple(n) for n in N])
    capb = MB('Scalp')
    seg, rows = 28, 14
    def sp(i, k):
        a = 2 * math.pi * k / seg
        front = min(1, max(0, -math.sin(a)) / math.cos(math.radians(46)))          # never shows in the parting
        th = math.pi * (.70 - .485 * front) * i / rows
        n = np.array([math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)])
        return HEAD_C + n * HEAD_R
    for i in range(rows):
        for k in range(seg):
            q = [sp(i, k), sp(i + 1, k), sp(i + 1, k + 1), sp(i, k + 1)]
            capb.poly(q if i else q[:3], 'Scalp', [(0, 0)] * (4 if i else 3), True)
    return cards, capb.build(weld=True)


# ------------------------------------------------------------------ noose
KNOT = (0., .108, 1.634)                                 # where both sides of the loop run into the knot, behind her neck
ROPE_R = .0135


def noose_loop():
    """The part of the noose round her neck, cinched under the jaw and climbing to the knot. It is skinned to the neck, so it can never slip off."""
    pts = []
    zy = lambda y: 1.531 + (y + .044) * (KNOT[2] - 1.531) / (KNOT[1] + .044)
    half = []
    for i in range(15):
        q = math.radians(128) * i / 14
        x, y = .0575 * math.sin(q), .014 - .0575 * math.cos(q)
        half.append((x, y, zy(y)))
    x0, y0, z0 = half[-1]
    for t in (.25, .5, .75, 1., 1.25):                   # the straight pull back to the knot
        k = min(1, t)
        half.append((x0 + (.0115 - x0) * (k * k * (3 - 2 * k)), y0 + (KNOT[1] - y0) * k, z0 + (KNOT[2] - z0) * t))
    pts = [(-x, y, z) for x, y, z in half[:0:-1]] + half
    b = MB('NooseLoop')
    b.tube(pts, ROPE_R, 'Rope', 12, uvscale=2 * math.pi * ROPE_R)
    return b.build()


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


def limb_uv(ob):
    """Wrap the skin texture round each limb (whole repeats), so no seams show."""
    me = ob.data
    uv = me.uv_layers[0].data
    arm = [J[k] for k in ('fingers', 'wrist', 'elbow', 'shoulder')]; leg = [J[k] for k in ('toe', 'ankle', 'knee', 'hip')]
    line = lambda P, z: tuple(np.interp(z, [p[2] for p in P], [p[i] for p in P]) for i in (0, 1))
    for f in me.polygons:
        c = f.center
        if abs(c.x) > .125 and c.z < 1.50 and not (c.z < 1.10 and abs(c.x) < .165): P, n, tile = arm, 1, .24
        elif c.z < .96: P, n, tile = leg, 1, .32
        else: P, n, tile = [(0, .01, 0), (0, .01, 2)], 2, .32
        s = 1 if c.x > 0 or n == 2 else -1
        def ang(p):
            cx, cy = line(P, p.z)
            return math.atan2(p.y - cy, p.x * s - cx)
        a0 = ang(c)
        for li in f.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            a = a0 + (ang(p) - a0 + math.pi) % (2 * math.pi) - math.pi
            uv[li].uv = (a / (2 * math.pi) * n + (.37 if s < 0 else 0), p.z / tile)


def build():
    body = sdf_object('Body', body_sdf(), (-.32, -.14, -.01), (.32, .16, 1.62), .0036, 'Skin', ratio=.17, tile=.6, smooth=1)
    limb_uv(body)
    head = sdf_object('HeadMesh', head_sdf(), (-.10, -.115, 1.49), (.10, .13, 1.85), .0026, 'Face', ratio=.30, smooth=1)
    uv = head.data.uv_layers[0].data
    for l in head.data.loops:
        c = head.data.vertices[l.vertex_index].co
        v = (c.z - 1.711) / .26 + .5
        uv[l.index].uv = (c.x / .26 + .5, v if v > .12 else .12 + (v - .12) * .25)          # throat: stretched, never wrapped
    gown = dress()
    cards, scalp = hair()
    loop = noose_loop()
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
    V = P(body); W = weights(V, table, core, mask=sides)
    t = (np.clip((V[:, 2] - 1.488) / .034, 0, 1) * (np.abs(V[:, 0]) < .075))[:, None]          # the neck column follows the neck, and so does the noose
    one = np.zeros_like(W); one[:, core.index('Neck')] = 1
    skin(body, core, W * (1 - t) + one * t)
    V = P(loop); skin(loop, ['Neck'], np.ones((len(V), 1)))
    V = P(head)
    t = np.clip((V[:, 2] - .5 * (V[:, 1] - .014) - 1.585) / .05, 0, 1)                         # jaw with the head, throat with the neck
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
    data['knot'] = dict(x=KNOT[0], y=KNOT[2], z=KNOT[1])
    data = json.loads(json.dumps(data, default=float))
    for bone in data['bones']:
        for k in ('head', 'tail'):
            bone[k] = {a: round(v, 5) for a, v in bone[k].items()}
    with open(os.path.join(ROOT, 'Assets', 'Data', 'woman_rig.json'), 'w') as f:
        json.dump(data, f, indent=1)
    return [rig, body, head, gown, cards, scalp, loop]
