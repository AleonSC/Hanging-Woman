"""Street, alley maze and courtyard. All geometry is modelled in world space (metres);
lights, colliders, triggers and prop placements are written to Assets/Data/layout.json in Unity axes."""
import json, math, os
import numpy as np
from mathutils import Matrix, Vector
from common import *
import shops

R = np.random.default_rng(12)
OBJ = {'Street': [], 'Alley': []}
L = dict(shops=[], lights=[], colliders=[], props=[], flickers=[], bulbs=[])

SIDEWALK_X = (0., 4.); ROAD_X = (-9., 0.); FAR_X = (-12.5, -9.)
ALLEY = (58., 61.4)


SOLID = {'Dumpster': (1.98, 1.12, 1.35), 'DumpsterBlue': (1.98, 1.12, 1.35), 'Crate': (.66, .66, .62), 'Pallet': (1.14, 1.0, .15), 'BagA': (.46, .46, .42), 'BagB': (.40, .40, .36),
         'StreetLamp': (.30, .30, 6.), 'Hydrant': (.32, .32, .7), 'Mailbox': (.54, .54, 1.15), 'CarA': (1.85, 4.5, 1.4), 'CarB': (1.85, 4.5, 1.4), 'CarC': (1.85, 4.5, 1.4)}


def U(x, y, z):
    return dict(x=round(float(x), 4), y=round(float(z), 4), z=round(float(y), 4))


def light(name, p, color, intensity, rng, kind='point', angle=0, group='', pitch=90, yaw=0, shadows=False):
    L['lights'].append(dict(name=name, pos=U(*p), color=dict(r=color[0], g=color[1], b=color[2]), intensity=intensity, range=rng, kind=kind,
                            angle=angle, group=group, pitch=pitch, yaw=yaw, shadows=shadows))


def collider(x0, x1, y0, y1, z0=0., z1=6., kind='wall'):
    L['colliders'].append(dict(kind=kind, center=U((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), size=U(x1 - x0, y1 - y0, z1 - z0)))


def prop(model, x, y, z=0., deg=0., dynamic=False, group=''):
    """deg: counter-clockwise from above in Blender, so Unity yaw is -deg."""
    if not dynamic and model in SOLID:
        sx, sy, sz = SOLID[model]
        if round(deg / 90) % 2:
            sx, sy = sy, sx
        collider(x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z, z + sz, 'prop')
    L['props'].append(dict(model=model, pos=U(x, y, z), yaw=round(-deg, 2), dynamic=dynamic, group=group))


def right_frame(y1, x=4.):
    """Facade frame: +x runs right as seen from outside, +y goes into the building. Front faces -X."""
    return Matrix.Translation((x, y1, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')


def left_frame(y0, x=-12.5):
    return Matrix.Translation((x, y0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')


def w(mtx, x, y, z):
    v = mtx @ Vector((x, y, z))
    return (v.x, v.y, v.z)


# ------------------------------------------------------------------ things on walls
def steel_door(b, x, w=.98, h=2.08, mat='MetalRust'):
    """Service door: concrete surround, pressed panels, hinges, lever and lock, kick plate, step."""
    y = -.09
    for s in (-1, 1):
        b.cbox((x + s * (w / 2 + .06), -.05, h / 2 + .03), (.12, .14, h + .06), 'MetalBlack')
    b.cbox((x, -.05, h + .10), (w + .24, .14, .12), 'MetalBlack')
    b.cbox((x, -.17, .03), (w + .30, .30, .06), 'Concrete')
    b.cbox((x, y + .03, h / 2 + .05), (w, .06, h - .02), mat)
    for z0, z1 in ((.42, .98), (1.18, h - .14)):         # raised rails round two sunk panels
        for z in (z0, z1):
            b.cbox((x, y - .006, z), (w - .20, .014, .035), mat)
        for s in (-1, 1):
            b.cbox((x + s * (w / 2 - .115), y - .006, (z0 + z1) / 2), (.035, .014, z1 - z0), mat)
    b.cbox((x, y - .004, .22), (w - .06, .010, .24), 'Galvanized')
    for z in (.35, 1.1, h - .22):
        b.tube([(x - w / 2 + .005, y - .008, z - .06), (x - w / 2 + .005, y - .008, z + .06)], .013, 'Galvanized', 8)
    b.cbox((x + w / 2 - .085, y - .006, 1.06), (.065, .012, .22), 'Chrome')
    b.tube([(x + w / 2 - .085, y - .01, 1.08), (x + w / 2 - .085, y - .055, 1.08), (x + w / 2 - .10, y - .062, 1.08), (x + w / 2 - .21, y - .060, 1.078)], .010, 'Chrome', 8)
    b.tube([(x + w / 2 - .085, y - .01, 1.00), (x + w / 2 - .085, y - .020, 1.00)], .014, 'Chrome', 10)
    b.cbox((x - .02, y - .004, 1.62), (.30, .008, .16), 'MetalBlack')
    b.cbox((x, -.17, h + .30), (w + .34, .34, .035), 'MetalBlack')                                                    # little rain hood
    for s in (-1, 1):
        b.tube([(x + s * (w / 2 + .10), -.01, h + .16), (x + s * (w / 2 + .10), -.30, h + .29)], .010, 'MetalBlack', 5)


def condenser(b, x, z, w=.92, d=.36, h=.62):
    """Air conditioner on brackets: louvres round a fan, pipes going back into the wall."""
    y = -.10 - d
    b.box((x - w / 2, y, z), (x + w / 2, -.10, z + h), 'MetalGrey')
    b.cbox((x, y + .01, z + h + .008), (w + .03, .05, .016), 'MetalGrey')
    cx, cz, r = x - w * .16, z + h / 2, h * .40
    keep = b.mtx
    b.mtx = keep @ Matrix.Translation((cx, y - .001, cz)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    b.lathe([(r, 0), (r, .022), (r - .018, .022), (r - .024, .002)], 'MetalBlack', 26); b.lathe([(r - .02, .003), (0, .004)], 'PhoneBody', 26)
    for k in range(5):
        a = 2 * math.pi * k / 5 + .3
        p = [(math.cos(a) * .04, math.sin(a) * .04, .007), (math.cos(a) * (r - .04), math.sin(a) * (r - .04), .007), (math.cos(a + .55) * (r - .04), math.sin(a + .55) * (r - .04), .012), (math.cos(a + .9) * .05, math.sin(a + .9) * .05, .010)]
        b.poly(p, 'MetalGrey')
    b.lathe([(.045, .006), (.040, .020), (0, .022)], 'MetalBlack', 12)
    for q in range(1, 5):
        rr = r * q / 5
        b.tube([(rr * math.cos(a), rr * math.sin(a), .024) for a in (2 * math.pi * k / 20 for k in range(21))], .0032, 'MetalBlack', 4)
    for k in range(4):
        a = math.pi * k / 4
        b.tube([(r * math.cos(a), r * math.sin(a), .024), (-r * math.cos(a), -r * math.sin(a), .024)], .0035, 'MetalBlack', 4)
    b.mtx = keep
    for k in range(9):
        b.cbox((x + w * .36, y - .006, z + .09 + k * (h - .18) / 8), (w * .20, .014, .016), 'MetalBlack')
    for s in (-1, 1):
        b.cbox((x + s * w * .36, -.05 - d / 2, z - .02), (.04, d + .12, .035), 'MetalBlack'); b.tube([(x + s * w * .36, -.01, z - .30), (x + s * w * .36, y + .06, z - .03)], .012, 'MetalBlack', 5)
    b.tube([(x + w / 2 - .01, -.22, z + .12), (x + w / 2 + .07, -.21, z + .11), (x + w / 2 + .09, -.10, z + .20), (x + w / 2 + .09, .02, z + .26)], .018, 'Rubber', 7)


def window_unit(b, x, z, w=.66):
    """The sort that hangs out of a window: grille, side vents, a drip stain's worth of pipe."""
    b.box((x - w / 2, -.44, z), (x + w / 2, .02, z + .44), 'MetalGrey')
    for k in range(8):
        b.cbox((x, -.446, z + .055 + k * .047), (w - .10, .014, .016), 'MetalBlack')
    for s in (-1, 1):
        for k in range(5):
            b.cbox((x + s * (w / 2 + .003), -.24, z + .10 + k * .055), (.008, .22, .014), 'MetalBlack')
        b.tube([(x + s * (w / 2 - .06), .0, z - .22), (x + s * (w / 2 - .06), -.36, z - .005)], .010, 'MetalBlack', 5)


def meter(b, x, z, top):
    """Fuse box with a lipped door, latch and a warning plate, conduit up the wall."""
    b.box((x - .21, -.15, z - .30), (x + .21, .0, z + .30), 'MetalGrey')
    b.cbox((x, -.158, z), (.40, .020, .58), 'MetalGrey'); b.cbox((x, -.172, z), (.34, .010, .52), 'MetalGrey')
    b.cbox((x + .13, -.185, z), (.035, .022, .09), 'Chrome')
    for q in (-.18, .18):
        b.tube([(x - .20, -.165, z + q - .035), (x - .20, -.165, z + q + .035)], .010, 'Galvanized', 7)
    b.cbox((x - .03, -.179, z + .14), (.13, .004, .10), 'LampAmber')
    b.tube([(x + .08, -.07, z + .28), (x + .08, -.07, z + .5), (x + .08, -.03, z + .62), (x + .08, -.03, top)], .020, 'Galvanized', 8)
    b.tube([(x - .06, -.07, z - .28), (x - .06, -.07, .30), (x - .06, .02, .22)], .026, 'Galvanized', 8)


# ------------------------------------------------------------------ facades
def upper(b, lit, W, z0, floors, wall, seed, z_floor=3.3):
    r = np.random.default_rng(seed)
    top = z0 + floors * z_floor
    n = max(1, int(W // 2.5))
    ww, wh = 1.15, 1.7
    pitch = W / n
    for f in range(floors):
        zb = z0 + f * z_floor
        zs, zt = zb + .95, zb + .95 + wh
        b.rect(0, W, zb, zs, 0, wall); b.rect(0, W, zt, zb + z_floor, 0, wall)
        xs = [pitch * (i + .5) for i in range(n)]
        edges = [0] + [e for x in xs for e in (x - ww / 2, x + ww / 2)] + [W]
        for i in range(0, len(edges), 2):
            b.rect(edges[i], edges[i + 1], zs, zt, 0, wall)
        for x in xs:
            x0, x1, d = x - ww / 2, x + ww / 2, .16
            b.poly([(x0, 0, zs), (x0, d, zs), (x0, d, zt), (x0, 0, zt)][::-1], wall); b.poly([(x1, 0, zs), (x1, d, zs), (x1, d, zt), (x1, 0, zt)], wall)
            b.poly([(x0, 0, zt), (x1, 0, zt), (x1, d, zt), (x0, d, zt)][::-1], wall)
            on = lit is not None and r.random() < .24
            (lit if on else b).rect(x0, x1, zs, zt, d, 'WindowLit' if on else 'WindowDark', 'fit')
            b.cbox((x, -.03, zs - .05), (ww + .24, .22, .10), 'Concrete')
            b.cbox((x, -.005, zt + .09), (ww + .16, .06, .18), 'Concrete')
            if r.random() < .16:
                window_unit(b, x, zs)
    b.cbox((W / 2, -.10, top + .12), (W, .42, .30), 'Concrete')
    b.cbox((W / 2, -.04, top + .45), (W, .20, .40), wall)
    return top + .65


def shop(key, mtx, W, wall, floors, seed, close_z, color, side, neon='Open', shutter=True, awning=None, closed=False, depth=3.0):
    """One storefront. Parts are split so the game can switch lights and drop the shutter."""
    pre = 'Shop' + key
    b, lit = MB(pre + '_Body', mtx), MB(pre + '_Upper', mtx)
    H = 3.95
    dx0, dx1 = W - 2.05, W - 1.0                          # door opening
    wx0, wx1 = .55, dx0 - .35
    zb, zt = .55, 2.72
    b.rect(0, wx0, 0, H, 0, wall); b.rect(wx1, dx0, 0, H, 0, wall); b.rect(dx1, W, 0, H, 0, wall)
    b.rect(wx0, wx1, zt, H, 0, wall); b.rect(dx0, dx1, zt, H, 0, wall)
    b.rect(wx0, wx1, .0, zb, -.05, 'MetalBlack'); b.poly([(wx0, -.05, zb), (wx1, -.05, zb), (wx1, .14, zb), (wx0, .14, zb)], 'MetalBlack')
    for x in (wx0, (wx0 + wx1) / 2, wx1):
        b.cbox((x, .05, (zb + zt) / 2), (.07, .10, zt - zb), 'MetalBlack')
    for z in (zb, zt):
        b.cbox(((wx0 + wx1) / 2, .05, z), (wx1 - wx0, .10, .07), 'MetalBlack')
    for x in (dx0 + .04, dx1 - .04):
        b.cbox((x, .25, zt / 2), (.08, .50, zt), 'MetalBlack')
    b.cbox(((dx0 + dx1) / 2, .25, zt), (dx1 - dx0, .50, .08), 'MetalBlack')
    b.cbox(((dx0 + dx1) / 2, .46, .16), (dx1 - dx0 - .1, .05, .30), 'MetalBlack')
    b.tube([(dx0 + .16, .41, .9), (dx0 + .16, .37, .95), (dx0 + .16, .37, 1.25), (dx0 + .16, .41, 1.3)], .012, 'Chrome', 6)
    # room
    m = 'Interior' + key
    room = MB(pre + '_Interior', mtx)
    room.rect(0.05, W - .05, 0, 3.0, depth, m, 'fit')
    b.poly([(.05, .02, 0), (W - .05, .02, 0), (W - .05, depth, 0), (.05, depth, 0)], 'Floor')
    b.poly([(.05, .02, 3.), (W - .05, .02, 3.), (W - .05, depth, 3.), (.05, depth, 3.)][::-1], 'Ceiling')
    b.poly([(.05, .02, 0), (.05, depth, 0), (.05, depth, 3.), (.05, .02, 3.)], 'Plaster'); b.poly([(W - .05, .02, 0), (W - .05, depth, 0), (W - .05, depth, 3.), (W - .05, .02, 3.)][::-1], 'Plaster')
    shops.furnish(key, room, W, depth, seed)
    for x in (W * .28, W * .66):
        b.cbox((x, 1.7, 2.975), (1.36, .24, .05), 'ShopWhite'); room.cbox((x, 1.7, 2.945), (1.3, .16, .05), 'TubeWhite')
    b.cbox((W / 2, depth - .012, .05), (W - .1, .02, .10), 'MetalBlack')
    glass = MB(pre + '_Glass', mtx)
    glass.rect(wx0, wx1, zb, zt, .06, 'Glass'); glass.rect(dx0 + .08, dx1 - .08, .30, zt - .04, .44, 'Glass')
    # sign box hides the shutter roll
    b.cbox((W / 2, -.17, 3.20), (W - .5, .36, .74), 'MetalBlack')
    sg = MB(pre + '_Sign', mtx)
    sw = min(W - 1., 6.4); sh = .64
    sg.rect(W / 2 - sw / 2, W / 2 + sw / 2, 3.2 - sh / 2, 3.2 + sh / 2, -.355, 'Sign' + key, 'fit')
    objs = [b, room, glass, sg]
    if neon:
        nm = MB(pre + '_Neon', mtx)
        cx = wx0 + .95
        nm.rect(cx - .52, cx + .52, 1.95, 2.47, .045, 'Neon' + neon, 'fit')
        objs.append(nm)
    if awning:
        n = 12
        x0, x1 = wx0 - .2, dx1 + .2
        for i in range(n):
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            mt = awning if i % 2 else 'Concrete'
            b.poly([(a, -1.15, 2.42), (c, -1.15, 2.42), (c, -.30, 2.86), (a, -.30, 2.86)], mt)
            b.poly([(a, -1.15, 2.41), (c, -1.15, 2.41), (c, -.30, 2.85), (a, -.30, 2.85)][::-1], mt)
            b.poly([(a, -1.15, 2.20), (c, -1.15, 2.20), (c, -1.15, 2.42), (a, -1.15, 2.42)], mt); b.poly([(a, -1.145, 2.20), (c, -1.145, 2.20), (c, -1.145, 2.42), (a, -1.145, 2.42)][::-1], mt)
    if shutter:
        N, zc = 10, 2.80
        h = zc / N
        x0, x1, y = wx0 - .10, dx1 + .10, -.115
        for x in (x0 - .03, x1 + .03):
            b.cbox((x, -.10, 1.42), (.07, .10, 2.84), 'MetalGrey')
        for i in range(N):
            s = MB(f'{pre}_Shutter_{i}', mtx)
            sl = 3
            for j in range(sl):
                z0 = h * i + h * j / sl; dz = h / sl
                q = [(z0, 0), (z0 + dz * .22, -.022), (z0 + dz * .78, -.022), (z0 + dz, 0)]
                for (za, ya), (zz, yy) in zip(q, q[1:]):
                    s.poly([(x0, y + ya, za), (x1, y + ya, za), (x1, y + yy, zz), (x0, y + yy, zz)], 'MetalGrey')
                    s.poly([(x0, y + ya + .012, za), (x1, y + ya + .012, za), (x1, y + yy + .012, zz), (x0, y + yy + .012, zz)][::-1], 'MetalGrey')
            objs.append(s)
    upper(b, lit, W, H, floors, wall, seed)
    if lit.f:
        objs.append(lit)
    OBJ['Street'] += objs
    c = w(mtx, W * .42, 1.35, 2.62); f = w(mtx, W * .48, -1.6, 2.5); s_ = w(mtx, W / 2, -1.0, 3.25)
    g = pre
    if not closed:
        light(g + '_Inside', c, color, 14, 6.5, group=g)
        light(g + '_Spill', f, color, 16, 8., group=g)
        light(g + '_SignGlow', s_, tuple(.35 + .65 * v for v in color), 5, 5., group=g)
    L['shops'].append(dict(name=pre, closeAt=close_z, side=side, shutter=bool(shutter), closed=closed, pos=U(*w(mtx, W / 2, -.2, 1.8))))


def plain(name, mtx, W, H0, floors, wall, seed, lit=True, area='Street', door=None):
    b, l = MB(name, mtx), MB(name + '_Lit', mtx)
    b.rect(0, W, 0, H0, 0, wall)
    if door is not None:
        steel_door(b, door)
    if floors:
        upper(b, l if lit else None, W, H0, floors, wall, seed)
    OBJ[area] += [o for o in (b, l) if o.f]


# ------------------------------------------------------------------ street
def street():
    g = MB('Ground')
    y0, y1 = -14., 114.
    g.poly([(0, y0, 0), (4, y0, 0), (4, y1, 0), (0, y1, 0)], 'Sidewalk')
    g.poly([(-12.5, y0, 0), (-9, y0, 0), (-9, y1, 0), (-12.5, y1, 0)], 'Sidewalk')
    g.poly([(-9, y0, -.15), (0, y0, -.15), (0, y1, -.15), (-9, y1, -.15)], 'Asphalt')
    for x, s in ((0., -1), (-9., 1)):
        n = 32
        for i in range(n):
            a, c = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n - .015
            b0, b1 = (x - .02, x + .16) if s < 0 else (x - .16, x + .02)
            g.box((b0, a, -.15), (b1, c, .012), 'Concrete', skip='-z')
    for i in range(26):
        y = y0 + 1 + i * 5.
        g.poly([(-4.57, y, -.146), (-4.43, y, -.146), (-4.43, y + 2.4, -.146), (-4.57, y + 2.4, -.146)], 'RoadPaint')
    for i in range(9):                                   # crossing just past the alley
        x = -8.7 + i * 1.
        g.poly([(x, 66, -.146), (x + .5, 66, -.146), (x + .5, 69.2, -.146), (x, 69.2, -.146)], 'RoadPaint')
    for x, y in ((-3.2, 21), (-6.4, 47), (-2.8, 73)):
        g.at(Matrix.Translation((x, y, -.148))).lathe([(.36, 0), (.34, .006), (0, .006)], 'MetalRust', 22, smooth=False)
        g.at(Matrix.Identity(4))
    for y in (12., 37., 64., 88.):                       # gutter drains
        g.cbox((-.32, y, -.146), (.42, .85, .012), 'MetalBlack')
    OBJ['Street'].append(g)

    W = 9.5
    A = lambda i: -3 + W * i
    warm, cool, amber = (1., .72, .42), (.62, .88, 1.), (1., .55, .22)
    shop('Books', right_frame(A(1)), W, 'BrickDark', 3, 1, -99, warm, 1, None, closed=True)
    shop('Laundry', right_frame(A(2)), W, 'BrickTan', 3, 2, 5.0, cool, 1, awning=None)
    shop('Noodle', right_frame(A(3)), W, 'BrickRed', 4, 3, 14.5, amber, 1, awning='MetalRed')
    shop('Repair', right_frame(A(4)), W, 'PlasterGreen', 3, 4, 24.0, (.42, 1., .78), 1)
    shop('Cafe', right_frame(A(5)), W, 'BrickDark', 3, 5, 33.5, warm, 1, awning='MetalGreen')
    shop('Pharmacy', right_frame(A(6)), W, 'BrickTan', 4, 6, 43.0, (.72, 1., .84), 1)
    plain('CornerBlock', right_frame(58.), 4., 3.95, 4, 'BrickDark', 7, door=2.)
    plain('NorthA', right_frame(ALLEY[1] + 9.6), 9.6, 3.95, 4, 'BrickRed', 8, door=2.2)
    plain('NorthB', right_frame(ALLEY[1] + 19.2), 9.6, 3.95, 3, 'Plaster', 9, door=6.)
    plain('NorthC', right_frame(114.), 114 - ALLEY[1] - 19.2, 3.95, 4, 'BrickDark', 10, door=12.)
    plain('SouthR', right_frame(-3.), 11., 3.95, 4, 'BrickRed', 11)

    F = lambda i: -14 + 10.5 * i
    plain('FarA', left_frame(F(0)), 10.5, 3.95, 3, 'BrickRed', 21)
    shop('Video', left_frame(F(1)), 10.5, 'BrickDark', 3, 22, 9.5, (1., .45, .92), -1, 'Open', shutter=False)
    plain('FarB', left_frame(F(2)), 10.5, 3.95, 4, 'BrickTan', 23, door=4.)
    shop('Pawn', left_frame(F(3)), 10.5, 'BrickRed', 3, 24, 19.5, (1., .52, .32), -1, 'Bar')
    shop('Florist', left_frame(F(4)), 10.5, 'PlasterGreen', 4, 25, 29.0, (1., .78, .84), -1)
    plain('FarC', left_frame(F(5)), 10.5, 3.95, 5, 'BrickDark', 26, door=6.)
    plain('FarD', left_frame(F(6)), 10.5, 3.95, 3, 'BrickRed', 27, door=3.)
    plain('FarE', left_frame(F(7)), 10.5, 3.95, 4, 'BrickTan', 28)
    plain('FarF', left_frame(F(8)), 10.5, 3.95, 3, 'Plaster', 29)
    plain('FarG', left_frame(F(9)), 33.5, 3.95, 4, 'BrickDark', 30)
    ends = Matrix.Translation((-13., 114, 0))
    plain('EndNorth', ends, 18., 3.95, 5, 'BrickRed', 31)
    plain('EndSouth', Matrix.Translation((5., -14, 0)) @ Matrix.Rotation(math.pi, 4, 'Z'), 18., 3.95, 5, 'BrickTan', 32)

    hotel = MB('HotelNeon', right_frame(58.))
    hotel.cbox((3.2, -.55, 7.3), (.20, .95, 4.1), 'MetalBlack')
    for s, x in ((-1, 3.095), (1, 3.305)):
        p = [(x, -.08, 5.35), (x, -1.0, 5.35), (x, -1.0, 9.25), (x, -.08, 9.25)] if s < 0 else [(x, -1.0, 5.35), (x, -.08, 5.35), (x, -.08, 9.25), (x, -1.0, 9.25)]
        hotel.poly(p, 'NeonHotel', [(0, 0), (1, 0), (1, 1), (0, 1)])
    OBJ['Street'].append(hotel)
    light('HotelNeon', (2.6, 54.8, 6.6), (1., .16, .12), 22, 13, group='HotelNeon')
    for i, y in enumerate((4., 21., 38., 54.5, 74., 92.)):
        prop('StreetLamp', .42, y, group=f'Lamp{i}')
        light(f'Lamp{i}', (-.95, y, 6.1), (1., .66, .34), 150, 17, 'spot', 128, group=f'Lamp{i}')
    for i, y in enumerate((12.5, 30., 47., 64., 84.)):
        prop('StreetLamp', -9.42, y, deg=180, group=f'LampF{i}')
        light(f'LampF{i}', (-8.05, y, 6.1), (1., .66, .34), 130, 17, 'spot', 128, group=f'LampF{i}')
    prop('CarA', -7.75, 8., -.15); prop('CarB', -1.25, 28.5, -.15, 180); prop('CarC', -7.75, 36., -.15); prop('CarA', -1.25, 47.5, -.15, 180, group='Hazard')
    prop('CarC', -1.25, 79., -.15, 180); prop('CarB', -7.75, 60., -.15)
    light('Hazard', (-1.25, 45.0, .7), (1., .45, .08), 6, 6, group='Hazard')
    prop('Hydrant', .55, 15.5); prop('Mailbox', .55, 33.2, deg=90); prop('Hydrant', .55, 63.5)
    for x, y, d, m in ((3.55, 7.0, 10, 'BagA'), (3.45, 7.7, 80, 'BagB'), (.62, 24.3, 30, 'BagA'), (.70, 25.0, 200, 'BagB'), (.95, 24.6, 100, 'BagB'), (3.5, 44.2, 10, 'BagA'), (3.5, 63.5, 40, 'BagA'), (3.45, 64.2, 0, 'BagB')):
        prop(m, x, y, deg=d)
    for x, y in ((.62, 9.6), (3.45, 35.6), (.62, 44.4), (3.5, 56.6)):
        prop('TrashCan', x, y, deg=float(R.uniform(0, 360)), dynamic=True)
    prop('Carton', 3.4, 16.4, deg=12, dynamic=True); prop('Carton', .8, 23.6, deg=70, dynamic=True)

    cab = MB('StreetCables')
    for y, z, sag in ((10., 8.6, .7), (26.5, 9.6, .9), (43., 8.2, .6), (56., 9.4, .8), (77., 8.8, .8)):
        cab.tube([(-12.5 + 16.5 * t / 12, y + 1.2 * t / 12, z - sag * 4 * (t / 12) * (1 - t / 12)) for t in range(13)], .018, 'Rubber', 5)
    OBJ['Street'].append(cab)
    post = MB('Posters')
    for y, z, tilt in ((57.45, 1.62, .03), (54.72, 1.58, -.04), (44.75, 1.6, .02)):
        m = right_frame(y) @ Matrix.Translation((0, -.012, z)) @ Matrix.Rotation(tilt, 4, 'Y')
        post.at(m).rect(-.21, .21, -.31, .31, 0, 'Poster', 'fit')
    OBJ['Street'].append(post)
    collider(4., 4.4, -14, ALLEY[0]); collider(4., 4.4, ALLEY[1], 114)
    collider(-.3, 0., -14, 114, kind='curb', z1=2.5)       # keeps the player on the pavement
    collider(-13, -12.5, -14, 114); collider(-13, 5, -14.4, -14); collider(-13, 5, 114, 114.4)
    collider(-13, 4.4, -14, 114, -.65, -.15, 'road'); collider(0, 4.4, -14, 114, -.5, 0., 'floor')


# ------------------------------------------------------------------ alley maze
def wall_run(name, p, q, H, mat, seed, features=True, lamps=()):
    """Wall from p to q; the walkable side is on the right-hand side of travel... seen from outside, x runs p to q."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    d = (q - p); W = d.length; a = math.atan2(d.y, d.x)
    m = Matrix.Translation(p) @ Matrix.Rotation(a, 4, 'Z')
    b = MB(name, m)
    r = np.random.default_rng(seed)
    b.rect(0, W, 0, H, 0, mat)
    b.cbox((W / 2, .08, H + .1), (W, .5, .22), 'Concrete')
    b.poly([(0, -.02, 0), (W, -.02, 0), (W, -.02, .34), (0, -.02, .34)], 'Concrete'); b.poly([(0, -.02, .34), (W, -.02, .34), (W, 0, .34), (0, 0, .34)], 'Concrete')
    if features:
        x = 1.2
        while x < W - 1.2:
            k = r.random()
            if k < .34:
                z = 3.4 + r.uniform(0, .8)
                for f in range(int((H - z) // 3.1)):
                    zz = z + f * 3.1
                    b.cbox((x, -.02, zz + .65), (1.16, .08, 1.48), 'Concrete'); b.rect(x - .5, x + .5, zz, zz + 1.3, -.065, 'WindowDark', 'fit')
                    if r.random() < .3:
                        window_unit(b, x, zz - .02, .70); b.tube([(x + .3, -.1, zz), (x + .3, -.1, max(.4, zz - 2.6))], .02, 'Rubber', 5)
            elif k < .60:
                rad = r.uniform(.045, .075)
                b.tube([(x, -.12, .0), (x, -.12, H + .3)], rad, 'MetalRust' if r.random() < .6 else 'MetalGrey', 8)
                for z in np.arange(1., H, 2.4):
                    b.cbox((x, -.06, z), (rad * 3.2, .12, .05), 'MetalBlack')
            elif k < .74 and x < W - 2:
                steel_door(b, x, .96)
            elif k < .88:
                z = r.uniform(2.35, 2.75); condenser(b, x, z)
                b.tube([(x + .3, -.26, z + .60), (x + .3, -.26, z + .95), (x + .3, -.15, z + 1.15), (x + .3, -.13, H * .7), (x + .3, .02, H * .7 + .2)], .075, 'Galvanized', 12)
            else:
                meter(b, x, 1.55, H * .8)
            x += r.uniform(2.1, 3.4)
    OBJ['Alley'].append(b)
    return m


def fire_escape(m, x, floors=3):
    b = MB('FireEscape', m)
    for f in range(floors):
        z = 3.6 + f * 3.1
        W, D = 3.0, 1.0
        for i in range(9):
            b.cbox((x, -.06 - D * (i + .5) / 9, z), (W, .045, .03), 'MetalBlack')
        b.cbox((x, -D - .04, z), (W, .05, .09), 'MetalBlack')
        for s in (-1, 1):
            b.cbox((x + s * W / 2, -D / 2, z), (.05, D, .09), 'MetalBlack'); b.cbox((x + s * W / 2, -D / 2, z + .95), (.035, D, .035), 'MetalBlack')
            b.tube([(x + s * (W / 2 - .1), -.02, z - .85), (x + s * (W / 2 - .1), -D, z)], .018, 'MetalBlack', 5)
        b.cbox((x, -D - .03, z + .95), (W, .035, .035), 'MetalBlack')
        for i in range(13):
            b.cbox((x - W / 2 + W * i / 12, -D - .03, z + .48), (.018, .018, .95), 'MetalBlack')
        if f < floors - 1:
            for sx in (-.22, .22):
                b.tube([(x - 1. + sx * 0, -.35 + sx, z), (x + 1., -.35 + sx, z + 3.1)], .02, 'MetalBlack', 5)
            for i in range(11):
                t = (i + .5) / 11
                b.cbox((x - 1. + 2 * t, -.35, z + 3.1 * t), (.17, .46, .025), 'MetalBlack')
    for sx in (-.2, .2):
        b.tube([(x + 1.2 + sx, -.85, 2.25), (x + 1.2 + sx, -.85, 4.5)], .016, 'MetalBlack', 5)
    for i in range(7):
        b.cbox((x + 1.2, -.85, 2.35 + i * .32), (.4, .022, .022), 'MetalBlack')
    OBJ['Alley'].append(b)


PATH = [(21., 59.7), (11.5, 59.7), (11.5, 85.6), (38.5, 85.6), (38.5, 64.4), (60.5, 64.4), (60.5, 99.), (60.5, 109.5)]


def lamp_at(name, m, x, z, color, intensity, rng, group='', bulb=True):
    p = w(m, x, 0, z)
    ang = math.degrees(math.atan2(m[1][0], m[0][0]))
    prop('WallLamp', *p[:2], z, deg=ang, group=group or name)
    light(name, w(m, x, -.42, z - .16), color, intensity, rng, group=group or name)


def alley():
    a0, a1 = ALLEY
    H = 12.
    g = MB('AlleyGround')
    def floor(x0, x1, y0, y1):
        g.poly([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], 'AlleyGround')
        collider(x0 - .3, x1 + .3, y0 - .3, y1 + .3, -.5, 0., 'floor')
    floor(4, 30, a0, a1); floor(10, 13, a1, 84); floor(10, 40, 84, 87.2); floor(37, 40, 62.8, 84); floor(40, 62, 62.8, 66); floor(59, 62, 66, 96); floor(53, 68, 96, 108)
    OBJ['Alley'].append(g)
    T = .5
    def wall(n, p, q, mat, seed, **k):
        (x0, y0), (x1, y1) = p, q
        if x0 == x1:
            s = 1 if y1 < y0 else -1                      # building lies to the left of travel
            collider(min(x0, x0 + s * T), max(x0, x0 + s * T), min(y0, y1), max(y0, y1), 0, 8)
        else:
            s = 1 if x1 > x0 else -1
            collider(min(x0, x1), max(x0, x1), min(y0, y0 + s * T), max(y0, y0 + s * T), 0, 8)
        return wall_run(n, p, q, H, mat, seed, **k)
    # A: the alley she hangs in
    mA1 = wall('A_North1', (4, a1), (10, a1), 'BrickRed', 40)
    mA2 = wall('A_North2', (13, a1), (30, a1), 'BrickRed', 44)
    mA3 = wall('A_South', (30, a0), (4, a0), 'BrickDark', 42)
    mA4 = wall('A_End', (30, a1), (30, a0), 'BrickTan', 43, features=False)
    # B
    mB1 = wall('B_West', (10, a1), (10, 87.2), 'BrickDark', 45)
    mB2 = wall('B_East', (13, 84), (13, a1), 'BrickRed', 46)
    # C
    mC1 = wall('C_North', (10, 87.2), (40, 87.2), 'BrickTan', 47)
    mC2 = wall('C_South', (37, 84), (13, 84), 'BrickDark', 48)
    # D
    mD1 = wall('D_West', (37, 62.8), (37, 84), 'BrickRed', 49)
    mD2 = wall('D_East', (40, 87.2), (40, 66), 'BrickDark', 50)
    # E
    mE1 = wall('E_North', (40, 66), (59, 66), 'BrickDark', 51)
    mE2 = wall('E_South', (62, 62.8), (37, 62.8), 'BrickRed', 52)
    # F
    mF1 = wall('F_West', (59, 66), (59, 96), 'BrickTan', 53)
    mF2 = wall('F_East', (62, 96), (62, 62.8), 'BrickDark', 54)
    # court
    mG1 = wall('G_West', (53, 96), (53, 108), 'BrickRed', 55)
    mG2 = wall('G_SouthW', (59, 96), (53, 96), 'BrickDark', 56, features=False)
    mG3 = wall('G_SouthE', (68, 96), (62, 96), 'BrickDark', 57, features=False)
    mG4 = wall('G_East', (68, 108), (68, 96), 'BrickTan', 58)
    fire_escape(mA3, 9.4); fire_escape(mB1, 13.); fire_escape(mC1, 17.); fire_escape(mF2, 14.)
    b = MB('A_BackDoor', mA4)
    steel_door(b, 1.7, 1.06, 2.1)
    OBJ['Alley'].append(b)

    warm, cold, sick, red = (1., .70, .40), (.60, .78, 1.), (.72, 1., .66), (1., .14, .10)
    lamp_at('AlleyMouth', mA3, 23.6, 3.1, warm, 7, 8)
    lamp_at('AlleyBack', mA4, 1.7, 2.9, cold, 7, 11)
    lamp_at('GateLamp', mB1, 1.7, 3.2, red, 0, 9, group='SideGate')
    lamp_at('B1', mB1, 13.5, 3.2, sick, 9, 10); lamp_at('B2', mC1, 1.6, 3.2, warm, 10, 10)
    lamp_at('C1', mC1, 14., 3.3, cold, 7, 9); lamp_at('C2', mD2, 1.6, 3.2, warm, 11, 10)
    lamp_at('D1', mD1, 9.5, 3.2, sick, 7, 9); lamp_at('E1', mE2, 23.4, 3.2, warm, 10, 10)
    lamp_at('E2', mE1, 10.5, 3.3, cold, 7, 9); lamp_at('F1', mF2, 32.2, 3.2, warm, 10, 10)
    lamp_at('F2', mF1, 15., 3.3, sick, 7, 9)
    L['flickers'] += ['AlleyMouth', 'B1', 'C1', 'D1', 'F2', 'HotelNeon']

    prop('Gate', 5.6, 59.7, deg=90, group='StreetGate'); prop('Gate', 11.5, a1 + .10, deg=0, group='SideGate')
    # clutter: x, y, yaw, model, dynamic
    C = [('Dumpster', 7.6, 60.75, 0, 0), ('BagA', 6.1, 60.9, 20, 0), ('BagB', 9.1, 60.95, 70, 0), ('TrashCan', 8.7, 58.42, 0, 1),
         ('TrashCan', 14.6, 58.42, 0, 1), ('TrashCan', 15.25, 58.5, 40, 1), ('TrashCan', 16.7, 60.98, 80, 1), ('TrashCan', 18.3, 58.45, 30, 1), ('TrashCan', 18.0, 60.95, 10, 1),
         ('BagA', 15.9, 58.45, 10, 0), ('BagB', 17.4, 61.0, 0, 0), ('Carton', 19.4, 60.9, 24, 1), ('Crate', 25.5, 58.45, 8, 0), ('Pallet', 27.2, 60.7, 0, 0), ('BagA', 28.9, 58.6, 0, 0),
         ('TrashCan', 12.6, 66.4, 0, 1), ('Dumpster', 12.35, 70.2, -90, 0), ('BagB', 12.5, 68.6, 0, 0), ('TrashCan', 10.4, 74.0, 0, 1), ('Crate', 10.42, 77.6, 5, 0), ('Crate', 10.42, 78.3, -6, 0), ('Carton', 10.5, 76.6, 40, 1), ('TrashCan', 12.6, 81., 0, 1),
         ('DumpsterBlue', 18.2, 84.65, 180, 0), ('BagA', 19.7, 84.45, 0, 0), ('TrashCan', 23.5, 86.8, 0, 1), ('TrashCan', 24.2, 86.75, 0, 1), ('Pallet', 27.5, 84.62, 0, 0), ('Crate', 27.5, 84.5, 14, 0), ('Dumpster', 32.2, 86.6, 0, 0), ('BagB', 30.6, 86.8, 0, 0), ('TrashCan', 35.6, 84.4, 0, 1),
         ('TrashCan', 37.4, 80.2, 0, 1), ('DumpsterBlue', 39.4, 76.4, -90, 0), ('BagA', 39.5, 74.8, 0, 0), ('Crate', 37.42, 70.8, 4, 0), ('Carton', 37.5, 71.7, 60, 1), ('TrashCan', 39.6, 68.4, 0, 1),
         ('Dumpster', 45.6, 65.4, 0, 0), ('BagA', 47.2, 65.6, 0, 0), ('TrashCan', 50.4, 63.2, 0, 1), ('TrashCan', 51.0, 63.3, 0, 1), ('Crate', 54.8, 65.6, 6, 0), ('Carton', 55.7, 65.6, 20, 1), ('BagB', 58., 63.2, 0, 0),
         ('TrashCan', 59.4, 70.2, 0, 1), ('DumpsterBlue', 61.4, 75.4, -90, 0), ('BagB', 61.5, 77., 0, 0), ('TrashCan', 59.4, 82.0, 0, 1), ('TrashCan', 59.45, 82.7, 0, 1), ('Crate', 61.6, 87.4, 0, 0), ('Pallet', 61.4, 88.6, 90, 0), ('TrashCan', 59.4, 92.5, 0, 1),
         ('Dumpster', 54.2, 100.5, 90, 0), ('BagA', 54., 102.4, 0, 0), ('TrashCan', 67.4, 100., 0, 1), ('TrashCan', 67.4, 104.8, 0, 1), ('Pallet', 66.6, 97.3, 0, 0)]
    for m, x, y, d, dyn in C:
        prop(m, x, y, deg=d if d else (float(R.uniform(0, 360)) if m in ('TrashCan', 'BagA', 'BagB') else 0), dynamic=bool(dyn))
    cab = MB('AlleyCables')
    def span(p, q, z, sag):
        cab.tube([(p[0] + (q[0] - p[0]) * t / 8, p[1] + (q[1] - p[1]) * t / 8, z - sag * 4 * (t / 8) * (1 - t / 8)) for t in range(9)], .014, 'Rubber', 5)
    for x, z in ((8, 6.2), (16, 7.4), (24.5, 5.8)):
        span((x, a0), (x + .8, a1), z, .3)
    for y, z in ((66, 6.), (74, 7.2), (80, 5.5)):
        span((10, y), (13, y + 1), z, .3)
    for x, z in ((20, 6.), (29, 5.4)):
        span((x, 84), (x - 1, 87.2), z, .35)
    for y, z in ((72, 6.), (78, 5.2), (88, 6.6)):
        span((59, y), (62, y + 1.4), z, .3)
    OBJ['Alley'].append(cab)
    mart()


def mart():
    """The last open store: a real room the player can run into. Door x 59.6..61.4 at y = 108."""
    m = Matrix.Translation((53., 108., 0))
    W, D, H = 15., 7., 3.1
    X = lambda x: x - 53.
    d0, d1 = X(59.5), X(61.5)
    b = MB('Mart_Body', m)
    wall = 'Plaster'
    b.rect(0, .8, 0, 4.2, 0, wall); b.rect(W - .8, W, 0, 4.2, 0, wall); b.rect(.8, W - .8, 2.75, 4.2, 0, wall)
    for x0, x1 in ((.8, d0), (d1, W - .8)):
        b.box((x0, -.04, 0), (x1, .16, .45), 'MetalBlack')
        n = max(2, int((x1 - x0) / 1.7))
        for i in range(n + 1):
            b.cbox((x0 + (x1 - x0) * i / n, .06, 1.6), (.07, .12, 2.3), 'MetalBlack')
        b.cbox(((x0 + x1) / 2, .06, 2.72), (x1 - x0, .12, .08), 'MetalBlack')
    upper(b, None, W, 4.2, 2, 'BrickTan', 60)
    b.cbox((W / 2, -.22, 3.32), (8.6, .46, 1.0), 'MetalBlack')
    b.poly([(.0, .0, .005), (W, .0, .005), (W, D, .005), (0, D, .005)], 'Floor'); b.poly([(0, .16, H), (W, .16, H), (W, D, H), (0, D, H)][::-1], 'Ceiling')
    b.poly([(0, .16, 0), (0, D, 0), (0, D, H), (0, .16, H)][::-1][::-1], 'Plaster'); b.poly([(W, .16, 0), (W, D, 0), (W, D, H), (W, .16, H)][::-1], 'Plaster')
    b.rect(0, W, 0, H, D, 'InteriorMart', [(0, 0), (2, 0), (2, 1), (0, 1)])
    b.rect(.8, W - .8, 2.75, H, .17, 'Plaster', back=True)
    shops.furnish_mart(b, W, D)
    OBJ['Alley'].append(b)
    s = MB('Mart_Sign', m); s.rect(W / 2 - 4., W / 2 + 4., 2.88, 3.76, -.455, 'SignMart', 'fit')
    t = MB('Mart_Tubes', m)
    for x in (2.6, 7.5, 12.2):
        for y in (2.2, 4.8):
            t.cbox((x, y, H - .03), (1.5, .20, .05), 'TubeWhite')
    gl = MB('Mart_Glass', m); gl.rect(.8, d0, .45, 2.72, .06, 'Glass'); gl.rect(d1, W - .8, .45, 2.72, .06, 'Glass')
    OBJ['Alley'] += [s, t, gl]
    N, zc = 10, 2.80
    h = zc / N
    for i in range(N):
        p = MB(f'Mart_Shutter_{i}', m)
        for j in range(3):
            z0 = h * i + h * j / 3; dz = h / 3
            q = [(z0, 0), (z0 + dz * .22, -.022), (z0 + dz * .78, -.022), (z0 + dz, 0)]
            for (za, ya), (zz, yy) in zip(q, q[1:]):
                p.poly([(.75, -.10 + ya, za), (W - .75, -.10 + ya, za), (W - .75, -.10 + yy, zz), (.75, -.10 + yy, zz)], 'MetalGrey')
                p.poly([(.75, -.088 + ya, za), (W - .75, -.088 + ya, za), (W - .75, -.088 + yy, zz), (.75, -.088 + yy, zz)][::-1], 'MetalGrey')
        OBJ['Alley'].append(p)
    for i, x in enumerate((56., 60.5, 65.)):
        light(f'Mart{i}', (x, 111.4, 2.85), (.86, .95, 1.), 11, 9, group='Mart')
    light('MartSpill', (60.5, 106.4, 2.9), (.80, .92, 1.), 30, 13, group='Mart')
    collider(53, 59.5, 108, 108.25, 0, 5); collider(61.5, 68, 108, 108.25, 0, 5)
    collider(52.5, 53, 108, 115.5, 0, 5); collider(68, 68.5, 108, 115.5, 0, 5); collider(53, 68, 115, 115.5, 0, 5)
    collider(52.7, 68.3, 107.7, 115.3, -.5, 0., 'floor')
    for x in (1.6, 3.6, 10.6, 12.8):
        collider(53 + x - .3, 53 + x + .3, 109.6, 113.2, 0, 1.9)
    collider(58.9, 62.1, 113.3, 114.1, 0, 1.1)


# ------------------------------------------------------------------ blood
def trail_path():
    """Centre line of the drag marks: off the road, along the pavement, into the alley, under her feet."""
    P = [(-.6, 38.6), (.5, 40.0), (1.7, 42.2), (2.25, 45.), (2.1, 48.5), (2.35, 52.), (2.2, 55.3), (2.45, 57.6), (3.3, 59.1), (4.9, 59.75), (7.5, 59.45), (10.5, 59.8), (14., 59.55), (17.5, 59.75), (20.9, 59.7)]
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = (np.array(P[max(0, min(len(P) - 1, k))]) for k in (i - 1, i, i + 1, i + 2))
        n = max(4, int(np.linalg.norm(p2 - p1) / .22))
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [np.array(P[-1])]


def blood():
    """Two parallel streaks cut into ~2 m pieces so the rain can wash them away one at a time."""
    C = trail_path()
    s = [0.]
    for a, c in zip(C, C[1:]):
        s.append(s[-1] + float(np.linalg.norm(c - a)))
    total, n = s[-1], int(round(s[-1] / 2.0))
    segs = []
    for i in range(n):
        lo, hi = total * i / n, total * (i + 1) / n
        ks = [k for k in range(len(C)) if lo - .30 <= s[k] <= hi + .30]
        b = MB(f'Blood_{i:02d}')
        for side in (-1, 1):
            prev = None
            for k in ks:
                t = C[min(k + 1, len(C) - 1)] - C[max(k - 1, 0)]; t = t / np.linalg.norm(t)
                nrm = np.array([t[1], -t[0]])
                wob = .012 * math.sin(s[k] * 2.1 + side) + .008 * math.sin(s[k] * 5.3 + side * 2)
                c = C[k] + nrm * (side * .115 + wob)
                hw = .080 + .014 * math.sin(s[k] * 1.7 + side * 3)
                x = c[0]
                z = .004 if x > .02 else -.142
                z += .0006 * (i % 2)
                p = ((c[0] - nrm[0] * hw, c[1] - nrm[1] * hw, z), (c[0] + nrm[0] * hw, c[1] + nrm[1] * hw, z), s[k] / 1.9 + (.37 if side > 0 else 0))
                if prev:
                    b.poly([prev[0], prev[1], p[1], p[0]], 'Blood', [(0, prev[2]), (1, prev[2]), (1, p[2]), (0, p[2])])
                prev = p
        segs.append(b)
    L['bloodCount'] = n
    return segs


def build():
    street(); alley()
    out = {k: [b.build() for b in v] for k, v in OBJ.items()}
    out['Blood'] = [b.build() for b in blood()]
    L['playerStart'] = U(2., 0., 0.)
    L['womanPos'] = U(21., 59.7, 0.)
    L['womanYaw'] = 90.                                   # her face (+Z in Unity after conversion is -Y) points down the alley
    L['chasePath'] = [U(x, y, 0) for x, y in PATH]
    L['trail'] = [U(p[0], p[1], 0) for p in trail_path()[::4]]
    L['pointsOfInterest'] = []
    with open(os.path.join(ROOT, 'Assets', 'Data', 'layout.json'), 'w') as f:
        json.dump(L, f, indent=1)
    return out
