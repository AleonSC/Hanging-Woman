"""Street clutter plus everything the player holds."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from common import *


def rot(z=0, x=0, y=0):
    return Matrix.Rotation(z, 4, 'Z') @ Matrix.Rotation(y, 4, 'Y') @ Matrix.Rotation(x, 4, 'X')


# ------------------------------------------------------------------ clutter
def trash_can():
    b = MB('TrashCan')
    ribs = [(.0, .02), (.225, .02)]
    for i in range(9):
        z = .02 + i * .075
        r = .225 + i * .005
        ribs += [(r, z + .01), (r + .008, z + .03), (r + .008, z + .045), (r, z + .065)]
    b.lathe(ribs + [(.272, .70), (.282, .705), (.282, .725), (.262, .725), (.258, .70), (.215, .05), (0, .05)], 'Galvanized', 24)
    for s in (-1, 1):
        b.tube([(s * .268, -.07, .56), (s * .315, -.06, .55), (s * .315, .06, .55), (s * .268, .07, .56)], .008, 'Galvanized', 6)
    lid = MB('TrashCanLid')
    lid.lathe([(.0, -.004), (.286, -.004)][::-1] and [(0, 0), (.27, 0), (.288, -.035), (.294, -.035), (.294, .01), (.24, .05), (.14, .085), (0, .095)], 'Galvanized', 24)
    lid.tube([(-.07, 0, .085), (-.06, 0, .125), (.06, 0, .125), (.07, 0, .085)], .009, 'Galvanized', 6)
    return b.build(), lid.build()


def dumpster(name='Dumpster', mat='MetalGreen'):
    b = MB(name)
    W, D, H = 1.9, 1.05, 1.15
    fy = lambda z: -D / 2 + .16 * (1 - (z - .14) / (H - .14))        # the front leans out towards the top
    top = lambda y: H + .18 * (y + D / 2) / D
    b.poly([(-W / 2, fy(.14), .14), (W / 2, fy(.14), .14), (W / 2, -D / 2, H), (-W / 2, -D / 2, H)], mat)
    b.poly([(W / 2, D / 2, .14), (-W / 2, D / 2, .14), (-W / 2, D / 2, H + .18), (W / 2, D / 2, H + .18)], mat)
    def strip(x, z0, z1, w, d, m=mat):                   # a pressed rib that follows the lean, with chamfered sides
        o = lambda xx, z, k: (xx, fy(z) - k, z)
        a, c, e, f = x - w / 2, x - w / 2 + .02, x + w / 2 - .02, x + w / 2
        for p, q, dp, dq in ((a, c, 0, d), (c, e, d, d), (e, f, d, 0)):
            b.poly([o(p, z0 + (.02 if dp else 0), dp), o(q, z0 + (.02 if dq else 0), dq), o(q, z1 - (.02 if dq else 0), dq), o(p, z1 - (.02 if dp else 0), dp)], m)
        b.poly([o(a, z0, 0), o(f, z0, 0), o(e, z0 + .02, d), o(c, z0 + .02, d)], m); b.poly([o(c, z1 - .02, d), o(e, z1 - .02, d), o(f, z1, 0), o(a, z1, 0)], m)
    for i in range(7):
        strip(-W / 2 + .13 + i * .273, .20, H - .10, .13, .042)
    for s in (-1, 1):
        p = [(s * W / 2, fy(.14), .14), (s * W / 2, D / 2, .14), (s * W / 2, D / 2, H + .18), (s * W / 2, -D / 2, H)]
        b.poly(p if s > 0 else p[::-1], mat)
        x = s * W / 2
        b.cbox((x + s * .05, .02, .80), (.10, .74, .15), mat, skip='+y-y')               # fork pocket: a square tube, open at both ends
        for ya, yb in ((-.35, 1), (.39, -1)):
            q = [(x + s * .008, ya + yb * .012, .735), (x + s * .092, ya + yb * .012, .735), (x + s * .092, ya + yb * .012, .865), (x + s * .008, ya + yb * .012, .865)]
            b.poly(q, 'PhoneBody'); b.poly(q[::-1], 'PhoneBody')
        for y in (-.22, .10, .40):
            b.cbox((x + s * .016, y, .42), (.032, .06, .46), mat)
        b.cbox((x, 0, .16), (.05, D - .24, .05), mat)
        for y in (-.27, .38):                            # castors
            b.cbox((s * .78, y, .150), (.10, .13, .012), 'Galvanized')
            for xx in (-.032, .032):
                b.cbox((s * .78 + xx, y, .105), (.006, .07, .09), 'Galvanized')
            b.at(Matrix.Translation((s * .78 - .022, y + .015, .062)) @ rot(y=math.pi / 2)).lathe([(0, 0), (.050, 0), (.062, .008), (.062, .036), (.050, .044), (0, .044)], 'Rubber', 16)
            b.at(Matrix.Identity(4))
    b.cbox((0, -D / 2 - .015, H - .03), (W + .08, .08, .08), mat)
    b.cbox((0, D / 2 + .015, H + .15), (W + .08, .08, .08), mat)
    for s in (-1, 1):                                    # sloping side rims
        a, c = (s * W / 2, -D / 2, H - .03), (s * W / 2, D / 2, H + .15)
        for dx0, dx1, zz in ((-.04, .04, .04),):
            q = [(a[0] + dx0, a[1], a[2] + zz), (a[0] + dx1, a[1], a[2] + zz), (c[0] + dx1, c[1], c[2] + zz), (c[0] + dx0, c[1], c[2] + zz)]
            b.poly(q, mat)
            o = [(a[0] + s * .04, a[1], a[2] - .04), (c[0] + s * .04, c[1], c[2] - .04), (c[0] + s * .04, c[1], c[2] + .04), (a[0] + s * .04, a[1], a[2] + .04)]
            b.poly(o if s > 0 else o[::-1], mat)
    b.poly([(W / 2, fy(.14), .14), (-W / 2, fy(.14), .14), (-W / 2, D / 2, .14), (W / 2, D / 2, .14)], mat)
    b.poly([(-W / 2 + .02, -D / 2 + .02, H - .25), (W / 2 - .02, -D / 2 + .02, H - .25), (W / 2 - .02, D / 2 - .02, H - .12), (-W / 2 + .02, D / 2 - .02, H - .12)], 'Bag')
    b.tube([(-W / 2 - .03, D / 2 + .045, H + .215), (W / 2 + .03, D / 2 + .045, H + .215)], .014, 'Galvanized', 8)          # hinge rod
    for s, lift in ((-1, .0), (1, .20)):                 # ribbed plastic lids, one propped by bags
        x0, x1 = (-W / 2 - .03, -.008) if s < 0 else (.008, W / 2 + .03)
        def lid(t, k):                                    # t from hinge to lip; the propped one sags in the middle
            y = D / 2 + .045 + (-D / 2 - .07 - D / 2 - .045) * t
            z = H + .215 + (.035 + lift - .185) * t + (.035 * math.sin(math.pi * t) if lift else -.012 * math.sin(math.pi * t))
            return y, z + k
        n = 8
        xs = [x0, x0 + .03]
        while xs[-1] + .17 < x1:
            xs += [xs[-1] + .05, xs[-1] + .07, xs[-1] + .12, xs[-1] + .14]
        xs = [x for x in xs if x < x1 - .02] + [x1]
        hh = [0, 0] + [.0, .016, .016, .0] * 12
        for i in range(n):
            (ya, za), (yb, zb) = lid(i / n, 0), lid((i + 1) / n, 0)
            for k in range(len(xs) - 1):
                h0, h1 = hh[k], (hh[k + 1] if k + 2 < len(xs) else 0)
                b.poly([(xs[k], yb, zb + h0), (xs[k + 1], yb, zb + h1), (xs[k + 1], ya, za + h1), (xs[k], ya, za + h0)], 'Rubber')
            b.poly([(x1, yb, zb - .02), (x0, yb, zb - .02), (x0, ya, za - .02), (x1, ya, za - .02)], 'Rubber')
            for x, f in ((x0, -1), (x1, 1)):
                q = [(x, yb, zb - .02), (x, ya, za - .02), (x, ya, za), (x, yb, zb)]
                b.poly(q if f > 0 else q[::-1], 'Rubber')
        y, z = lid(1, 0)
        b.poly([(x0, y, z - .05), (x1, y, z - .05), (x1, y, z), (x0, y, z)], 'Rubber'); b.poly([(x0, y + .012, z - .05), (x1, y + .012, z - .05), (x1, y + .012, z), (x0, y + .012, z)][::-1], 'Rubber')
    for i, (x, y, z, r) in enumerate(((.30, -.28, 1.13, .20), (.68, -.25, 1.13, .19))):                       # what is propping it
        b.at(Matrix.Translation((x, y, z - r * .62)))
        rows, seg = 7, 14
        P = [[Vector((math.cos(2 * math.pi * k / seg) * r * math.sin(math.pi * j / rows) * (1 + .10 * math.sin(5 * k + j * 2 + i)), math.sin(2 * math.pi * k / seg) * r * .9 * math.sin(math.pi * j / rows) * (1 + .10 * math.sin(4 * k + j + i)), r * .62 * (1 - math.cos(math.pi * j / rows)))) for k in range(seg)] for j in range(rows + 1)]
        for j in range(rows):
            for k in range(seg):
                kk = (k + 1) % seg
                q = [P[j][k], P[j][kk], P[j + 1][kk], P[j + 1][k]]
                uv = [(k / 6, j / 4), ((k + 1) / 6, j / 4), ((k + 1) / 6, (j + 1) / 4), (k / 6, (j + 1) / 4)]
                if j == 0: q, uv = [q[0], q[2], q[3]], [uv[0], uv[2], uv[3]]
                elif j == rows - 1: q, uv = q[:3], uv[:3]
                b.poly(q, 'Bag', uv, True)
        b.at(Matrix.Identity(4))
    return b.build()


def bag(name, seed, s=1.0):
    """A full bin bag, slumped on the ground, gathered and knotted at the top."""
    r = np.random.default_rng(seed)
    b = MB(name)
    seg = 40
    ph = r.uniform(0, 6.28, 9)
    lean = r.uniform(-.05, .05, 2)
    prof = [(0, .0), (.17, .0), (.245, .018), (.285, .07), (.292, .14), (.272, .22), (.232, .29), (.178, .345), (.120, .385), (.070, .415), (.036, .440), (.025, .455),
            (.030, .468), (.052, .492), (.070, .520), (.074, .545)]
    P = []
    for i, (rad, z) in enumerate(prof):
        t = z / .455
        fold = max(0., min(1., (z - .14) / .24)) if z < .455 else 1.
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            lump = .085 * math.sin(2 * a + ph[0]) + .060 * math.sin(3 * a + ph[1] + t * 2.4) + .035 * math.sin(5 * a + ph[2] + 4 * t)
            pleat = (.10 * math.sin(11 * a + ph[3] + .5 * math.sin(3 * a)) + .06 * math.sin(17 * a + ph[4])) * fold
            crease = .022 * math.sin(9 * a + ph[5] + z * 60) * (1 - fold)
            q = rad * (1 + (lump * (1 if z < .43 else .2) + pleat + crease if rad else 0))
            up = .035 * math.sin(4 * a + ph[6]) * (z > .5) + .012 * math.sin(3 * a + ph[7]) * (.05 < z < .43)
            ring.append(((q * math.cos(a) + lean[0] * t * t) * s, (q * math.sin(a) + lean[1] * t * t) * s, max(0, z + up) * s))
        P.append(ring)
    for i in range(len(prof) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            q = [P[i][k], P[i][j], P[i + 1][j], P[i + 1][k]]
            uv = [(k / 16, prof[i][1] * 2.2), ((k + 1) / 16, prof[i][1] * 2.2), ((k + 1) / 16, prof[i + 1][1] * 2.2), (k / 16, prof[i + 1][1] * 2.2)]
            if i == 0: q, uv = [q[0], q[2], q[3]], [uv[0], uv[2], uv[3]]
            b.poly(q, 'Bag', uv, True)
            if i >= 12:                                  # the frill above the knot is seen from both sides
                b.poly([(x, y, z + .001) for x, y, z in (q[3], q[2], q[1], q[0])], 'Bag', uv[::-1], True)
    c = Vector((lean[0], lean[1], .455)) * s
    b.at(Matrix.Translation(c)).tube([(math.cos(a) * .030 * s, math.sin(a) * .030 * s, .004 * math.sin(a * 2)) for a in (2 * math.pi * i / 10 for i in range(11))], .008 * s, 'Bag', 6)
    return b.build()


def crate():
    b = MB('Crate')
    s = .62
    b.cbox((0, 0, s / 2), (s - .05, s - .05, s - .05), 'Wood')
    for a in (0, 1, 2, 3):
        b.at(rot(a * math.pi / 2))
        for z in (.05, s - .05):
            b.cbox((0, -s / 2 + .015, z), (s, .03, .1), 'Wood')
        for x in (-s / 2 + .05, s / 2 - .05):
            b.cbox((x, -s / 2 + .012, s / 2), (.1, .024, s - .2), 'Wood')
    return b.build()


def carton():
    b = MB('Carton')
    b.cbox((0, 0, .17), (.5, .38, .34), 'Cardboard', skip='+z')
    b.poly([(-.25, -.19, .34), (.25, -.19, .34), (.25, -.31, .40), (-.25, -.31, .40)][::-1], 'Cardboard')
    b.poly([(-.25, -.19, .34), (.25, -.19, .34), (.25, -.31, .40), (-.25, -.31, .40)], 'Cardboard')
    b.poly([(-.25, .19, .335), (.25, .19, .335), (.25, -.02, .345), (-.25, -.02, .345)][::-1], 'Cardboard')
    b.poly([(-.22, -.16, .06), (.22, -.16, .06), (.22, .16, .06), (-.22, .16, .06)], 'Cardboard')
    return b.build()


def pallet():
    b = MB('Pallet')
    for i in range(7):
        b.cbox((-.51 + i * .17, 0, .132), (.12, 1., .022), 'Wood')
    for y in (-.45, 0, .45):
        b.cbox((0, y, .06), (1.14, .09, .1), 'Wood')
    return b.build()


def lamp():
    b = MB('StreetLamp')
    b.lathe([(0, 0), (.17, 0), (.17, .06), (.12, .10), (.11, .55), (.075, .62), (.062, 3.0), (.048, 5.6), (0, 5.6)], 'MetalBlack', 14)
    b.tube([(0, 0, 5.5), (0, 0, 5.85), (-.18, 0, 6.12), (-.55, 0, 6.22), (-1.15, 0, 6.24)], [.045, .042, .038, .035, .034], 'MetalBlack', 8)
    b.cbox((-1.42, 0, 6.24), (.66, .26, .10), 'MetalBlack', skip='-z')
    b.cbox((-1.42, 0, 6.31), (.5, .18, .05), 'MetalBlack')
    lens = MB('StreetLampLens')
    lens.cbox((-1.42, 0, 6.19), (.60, .22, .03), 'LampLens')
    return b.build(), lens.build()


def hydrant():
    b = MB('Hydrant')
    m = 'MetalRed'
    b.lathe([(0, 0), (.158, 0), (.158, .035), (.150, .042), (.112, .048), (.102, .075), (.098, .44), (.104, .455), (.138, .462), (.138, .482), (.134, .488), (.138, .492), (.138, .512), (.112, .520),
             (.106, .555), (.090, .592), (.062, .620), (.034, .634), (.034, .650), (0, .650)], m, 28)
    b.at(Matrix.Translation((0, 0, .648))).lathe([(0, 0), (.021, 0), (.018, .040), (0, .040)], m, 5, smooth=False)                 # five-sided operating nut
    for i in range(8):
        a = 2 * math.pi * (i + .5) / 8
        b.at(Matrix.Translation((math.cos(a) * .124, math.sin(a) * .124, .505))).lathe([(0, 0), (.010, 0), (.010, .016), (0, .016)], 'Galvanized', 6, smooth=False)
        b.at(Matrix.Translation((math.cos(a) * .134, math.sin(a) * .134, .038))).lathe([(0, 0), (.011, 0), (.011, .014), (0, .014)], 'Galvanized', 6, smooth=False)
    def cap_(at, r, L):
        b.at(at).lathe([(0, 0), (r, 0), (r, L), (r * 1.28, L + .004), (r * 1.30, L + .034), (r * 1.12, L + .044), (r * .4, L + .050), (0, .050 + L)], m, 20)
        b.at(at @ Matrix.Translation((0, 0, L + .048))).lathe([(0, 0), (.015, 0), (.013, .024), (0, .024)], m, 5, smooth=False)
        for i in range(6):
            a = 2 * math.pi * i / 6
            b.at(at @ Matrix.Translation((math.cos(a) * r * 1.30, math.sin(a) * r * 1.30, L + .019)) @ rot(a)).cbox((0, 0, 0), (.012, .014, .028), m)
    for s in (-1, 1):
        cap_(Matrix.Translation((s * .085, 0, .36)) @ rot(y=s * math.pi / 2), .044, .050)
    cap_(Matrix.Translation((0, -.085, .335)) @ rot(x=math.pi / 2), .060, .055)
    b.at(Matrix.Identity(4))
    for s in (-1, 1):                                    # cap chains
        b.tube([(s * .150, -.012, .318), (s * .128, -.030, .262), (s * .104, -.034, .272)], .0045, 'Galvanized', 5)
    return b.build()


def mailbox():
    b = MB('Mailbox')
    m = 'MetalBlue'
    for x in (-.215, .215):
        for y in (-.195, .195):
            b.cbox((x, y, .105), (.05, .05, .21), m); b.cbox((x, y, .006), (.08, .08, .012), m)
    W, D, z0, z1, n = .52, .48, .20, .90, 14
    R = D / 2
    prof = [(-R, z0), (-R, z1)] + [(-R * math.cos(math.pi * i / n), z1 + R * math.sin(math.pi * i / n)) for i in range(1, n)] + [(R, z1), (R, z0)]
    for (ya, za), (yb, zb) in zip(prof, prof[1:]):
        b.poly([(-W / 2, ya, za), (W / 2, ya, za), (W / 2, yb, zb), (-W / 2, yb, zb)], m, None, za >= z1 or zb > z1)
    b.poly([(-W / 2, R, z0), (W / 2, R, z0), (W / 2, -R, z0), (-W / 2, -R, z0)], m)
    for s in (-1, 1):
        p = [(s * W / 2, y, z) for y, z in prof]
        b.poly(p[::-1] if s > 0 else p, m)
        o = 1.035                                        # raised rim round each end
        rim = [(y * o, z1 + (z - z1) * o if z > z1 else z) for y, z in prof]
        for (a, c), (e, f) in zip(zip(rim, rim[1:]), zip(prof, prof[1:])):
            x0, x1 = s * (W / 2 - .022), s * (W / 2 + .008)
            q = [(x0, a[0], a[1]), (x1, a[0], a[1]), (x1, c[0], c[1]), (x0, c[0], c[1])]
            b.poly(q if s > 0 else q[::-1], m, None, True)
            q = [(x1, e[0] * .95, z1 + (e[1] - z1) * .95 if e[1] > z1 else e[1]), (x1, f[0] * .95, z1 + (f[1] - z1) * .95 if f[1] > z1 else f[1]), (x1, c[0], c[1]), (x1, a[0], a[1])]
            b.poly(q if s > 0 else q[::-1], m)
    b.cbox((0, 0, z0 + .012), (W + .022, D + .022, .024), m)
    ang = math.radians(38)                               # the pull-down chute, set into the curve of the hood
    at = Matrix.Translation((0, -R * math.cos(ang), z1 + R * math.sin(ang))) @ rot(x=-(math.pi / 2 - ang) + math.pi / 2)
    b.at(at).cbox((0, .0, 0), (.40, .022, .185), m)
    b.cbox((0, -.030, -.055), (.30, .014, .020), 'Chrome')
    for s in (-1, 1):
        b.cbox((s * .13, -.018, -.055), (.016, .024, .020), 'Chrome')
    b.at(Matrix.Identity(4))
    b.cbox((0, -R - .006, .50), (.36, .012, .42), m)     # collection door, lock, notice
    b.at(Matrix.Translation((.12, -R - .010, .52)) @ rot(x=math.pi / 2)).lathe([(0, 0), (.018, 0), (.016, .010), (0, .010)], 'Chrome', 14)
    b.at(Matrix.Identity(4)).rect(-.13, .03, .52, .66, -R - .0135, 'Poster', [(.1, .22), (.9, .22), (.9, .36), (.1, .36)])
    return b.build()


def car(name, paint, plate='7KR 419'):
    """Boxy sedan along +Y, skinned from cross-sections on a grid fine enough to cut real wheel arches,
    with the doors, windows, lamps and trim laid on the skin."""
    b = MB(name)
    #       y     half-w  sill   belt   roof   roof half-w
    S = np.array([(-2.27, .795, .43, .74, .74, .70), (-2.24, .845, .36, .83, .835, .74), (-2.12, .872, .30, .885, .905, .755), (-1.80, .885, .26, .905, .945, .76), (-1.42, .895, .24, .912, .965, .75), (-1.30, .897, .24, .915, .99, .735),
         (-.72, .90, .23, .920, 1.375, .590), (-.55, .90, .23, .920, 1.405, .592), (.0, .90, .23, .918, 1.425, .600), (.42, .90, .23, .915, 1.400, .596), (.56, .90, .23, .912, 1.372, .590), (1.22, .895, .23, .895, .955, .735),
         (1.34, .893, .24, .888, .925, .745), (1.70, .885, .26, .862, .893, .75), (2.05, .872, .30, .825, .848, .75), (2.20, .848, .36, .775, .785, .74), (2.27, .800, .43, .70, .70, .70)])
    AX, AR = (-1.38, 1.42), .375                         # axles and wheel arch radius
    ys = sorted(set([float(y) for y in S[:, 0]] + [a + AR * math.sin(math.radians(q)) for a in AX for q in range(-90, 91, 15)] + [-1.06 + .0, -.98, .10, 1.02]))
    ys = [y for k, y in enumerate(ys) if k == 0 or y - ys[k - 1] > .012]
    prof = lambda y: [float(np.interp(y, S[:, 0], S[:, k])) for k in range(1, 6)]
    def half(y):
        w, sill, belt, roof, rw = prof(y)
        cut = 0
        for a in AX:
            if abs(y - a) <= AR + 1e-6:
                cut = max(cut, .315 + math.sqrt(max(0, AR ** 2 - (y - a) ** 2)))
        lo = max(sill, cut)
        side = [(w * k, sill + (belt - sill) * t) for k, t in ((.955, 0), (.985, .07), (1., .24), (1.004, .46), (1., .81), (.985, .95), (.955, 1.))]
        def at(z):
            zs = [q[1] for q in side]
            return float(np.interp(z, zs, [q[0] for q in side]))
        zz = [lo + (belt - lo) * t for t in (0, .12, .30, .52, .74, .92, 1.)]
        if cut <= sill:
            zz = [q[1] for q in side]
        out = [(at(z), z) for z in zz]
        g0, g1 = (out[-1][0] - .015, belt + .012), (rw + .012, max(belt + .02, roof - .055))
        out += [g0, g1, (rw * .93, max(belt + .024, roof - .014)), (rw * .60, max(belt + .028, roof + .004)), (0, max(belt + .030, roof + .012))]
        return out
    H = [half(y) for y in ys]
    n = len(H[0])
    smooth = True
    up = lambda y: prof(y)[3] > prof(y)[2] + .10          # is there a cabin above the belt here?
    for i in range(len(ys) - 1):
        y0, y1 = ys[i], ys[i + 1]; ym = (y0 + y1) / 2
        slope = -1.30 <= ym <= -.72 or .56 <= ym <= 1.22
        for k in range(n - 1):
            m = paint
            if slope and k >= 8 and prof(ym)[3] > prof(ym)[2] + .02: m = 'CarGlass'
            for s in (1, -1):
                q = [(s * H[i][k][0], y0, H[i][k][1]), (s * H[i + 1][k][0], y1, H[i + 1][k][1]), (s * H[i + 1][k + 1][0], y1, H[i + 1][k + 1][1]), (s * H[i][k + 1][0], y0, H[i][k + 1][1])]
                b.poly(q if s > 0 else q[::-1], m, None, smooth)
    for i, f in ((0, 1), (len(ys) - 1, -1)):
        ring = [(x, ys[i], z) for x, z in H[i]] + [(-x, ys[i], z) for x, z in H[i][-2::-1]]
        b.poly(ring if f > 0 else ring[::-1], paint)
    def skin(y, z, out=0.):                              # a point on the car's side at (y, z)
        h = half(y)
        zs, xs = [q[1] for q in h[:9]], [q[0] for q in h[:9]]
        return float(np.interp(z, zs, xs)) + out
    def panel(poly_yz, m, out, s, rows=6):               # lay a four-cornered patch on the side: corners a b (bottom) c d (top), front to back
        (ya, za), (yb, zb), (yc, zc), (yd, zd) = poly_yz
        cols = 8
        P = lambda u, v: ((ya + (yb - ya) * u) * (1 - v) + (yd + (yc - yd) * u) * v, (za + (zb - za) * u) * (1 - v) + (zd + (zc - zd) * u) * v)
        for a in range(cols):
            for c in range(rows):
                q = [P(a / cols, c / rows), P((a + 1) / cols, c / rows), P((a + 1) / cols, (c + 1) / rows), P(a / cols, (c + 1) / rows)]
                pts = [(s * skin(y, z, out), y, z) for y, z in q]
                b.poly(pts if s > 0 else pts[::-1], m, None, True)
    def line(pts, r, m, s, out=.0):
        b.tube([(s * skin(y, z, out), y, z) for y, z in pts], r, m, 5)
    roofz = lambda y: prof(y)[3] - .055
    belt = lambda y: prof(y)[2]
    for s in (1, -1):
        # door glass: black rubber, then the pane, so the painted pillars stay
        for y0, y1, t0, t1 in ((-1.00, -.08, -.66, -.08), (.0, 1.00, .0, .50)):
            z = lambda y: belt(y) + .030
            panel([(y0, z(y0)), (y1, z(y1)), (t1, roofz(t1) + .012), (t0, roofz(t0) + .012)], 'Rubber', .003, s)
            panel([(y0 + .035, z(y0) + .014), (y1 - .035, z(y1) + .014), (t1 - .022, roofz(t1) - .010), (t0 + .022, roofz(t0) - .010)], 'CarGlass', .006, s)
        for pts in ([(-1.03, .90), (-1.05, .80), (-.96, .62), (-.92, .30)], [(-.04, .92), (-.04, .30)], [(1.03, .89), (1.04, .60), (1.02, .30)], [(-.92, .285), (1.02, .285)]):       # door gaps
            fine = []
            for (a0, c0), (a1, c1) in zip(pts, pts[1:]):
                fine += [(a0 + (a1 - a0) * t / 5, c0 + (c1 - c0) * t / 5) for t in range(5)]
            line(fine + [pts[-1]], .0045, 'Rubber', s, .0005)
        line([(y, .56) for y in np.linspace(-.98, 1.02, 14)], .011, 'Rubber', s, .004)                               # rubbing strip
        line([(y, belt(y) + .016) for y in np.linspace(-1.08, 1.10, 16)], .008, 'Chrome', s, .004)                    # window sill trim
        for y in (-.20, .86):
            b.cbox((s * (skin(y, .77) + .016), y, .775), (.018, .15, .022), 'Chrome'); b.cbox((s * (skin(y, .77) + .004), y + .055, .775), (.024, .02, .026), 'Chrome')
        for a in AX:                                      # arch lip and liner
            arc = [(a + AR * math.cos(math.radians(q)), .315 + AR * math.sin(math.radians(q))) for q in range(-8, 189, 14)]
            line([(y, max(z, .262)) for y, z in arc], .012, paint, s, .002)
            for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
                q = [(s * .90, y0, z0), (s * .55, y0, z0), (s * .55, y1, z1), (s * .90, y1, z1)]
                xo = [skin(y0, max(z0, .27)), skin(y1, max(z1, .27))]
                q[0] = (s * xo[0], y0, z0); q[3] = (s * xo[1], y1, z1)
                b.poly(q[::-1] if s > 0 else q, 'Rubber', None, True)
            hub = [(s * .55, a, .315)] + [(s * .55, y, z) for y, z in arc]
            for k in range(1, len(hub) - 1):
                b.poly([hub[0], hub[k], hub[k + 1]] if s > 0 else [hub[0], hub[k + 1], hub[k]], 'Rubber')
            m = Matrix.Translation((s * .700, a, .315)) @ rot(y=s * math.pi / 2)
            b.at(m).lathe([(0, 0), (.27, 0), (.312, .012), (.322, .035), (.324, .10), (.322, .150), (.306, .178), (.262, .186), (.222, .184), (.214, .172), (.212, .140)], 'Rubber', 36)
            b.lathe([(.214, .172), (.206, .176), (.200, .160), (.196, .120)], 'Chrome', 36)
            b.lathe([(.196, .120), (.165, .150), (.110, .168), (.060, .172), (.050, .184), (.030, .190), (0, .190)], 'Chrome', 36)
            for k in range(14):                           # hubcap slots
                q = 2 * math.pi * k / 14
                b.at(m @ Matrix.Translation((math.cos(q) * .150, math.sin(q) * .150, .1585)) @ rot(q)).cbox((0, 0, 0), (.050, .018, .006), 'Rubber')
            for k in range(5):
                q = 2 * math.pi * k / 5
                b.at(m @ Matrix.Translation((math.cos(q) * .082, math.sin(q) * .082, .170))).lathe([(0, 0), (.010, 0), (.009, .012), (0, .012)], 'Chrome', 6, smooth=False)
            b.at(Matrix.Identity(4))
        # door mirror
        x = skin(.98, .93)
        b.tube([(s * (x - .02), .95, .945), (s * (x + .07), .94, .965)], .014, 'Rubber', 6)
        b.at(Matrix.Translation((s * (x + .115), .935, .985))).lathe([(0, -.055), (.050, -.050), (.072, -.02), (.074, .02), (.055, .050), (0, .058)], paint, 14)
        b.at(Matrix.Identity(4)); b.cbox((s * (x + .115), .880, .985), (.115, .045, .078), 'Rubber'); b.cbox((s * (x + .115), .856, .985), (.100, .006, .064), 'Chrome')
    # floor
    b.poly([(-.80, -2.2, .25), (-.80, 2.2, .25), (.80, 2.2, .25), (.80, -2.2, .25)], 'Rubber')
    zf = lambda x, y: float(np.interp(abs(x), [q[0] for q in half(y)[:5:-1]], [q[1] for q in half(y)[:5:-1]]))        # height of the top skin
    for y0, y1, xs in ((-2.13, -1.34, .70), (1.27, 2.10, .70)):                                                      # boot and bonnet shut lines
        for s in (1, -1):
            b.tube([(s * xs, y, zf(xs, y) + .001) for y in np.linspace(y0, y1, 12)], .0045, 'Rubber', 5)
        for y in (y0, y1):
            b.tube([(x, y, zf(x, y) + .001) for x in np.linspace(-xs, xs, 14)], .0045, 'Rubber', 5)
    for x, tip in ((-.42, .02), (.18, .58)):              # wipers
        b.tube([(x, 1.205, zf(x, 1.205) + .010), (x + .10, 1.10, zf(x + .10, 1.10) + .014), (tip + .22, .90, zf(tip + .22, .90) + .014)], .007, 'Rubber', 5)
    b.tube([(.62, 1.42, .93), (.66, 1.40, 1.72)], [.005, .002], 'Chrome', 5)                                          # aerial
    # bumpers wrap the corners
    for f, y in ((-1, -2.27), (1, 2.27)):
        path = [(-.912, y - f * .40), (-.912, y - f * .16), (-.898, y - f * .06), (-.850, y + f * .012), (-.74, y + f * .042), (-.38, y + f * .053), (0, y + f * .057), (.38, y + f * .053), (.74, y + f * .042), (.850, y + f * .012), (.898, y - f * .06), (.912, y - f * .16), (.912, y - f * .40)]
        for (x0, a0), (x1, a1) in zip(path, path[1:]):
            for z0, z1, o0, o1, m in ((.335, .375, -.03, 0, 'Chrome'), (.375, .425, 0, .006, 'Chrome'), (.425, .465, .012, .012, 'Rubber'), (.465, .505, .006, 0, 'Chrome'), (.505, .520, 0, -.05, 'Chrome')):
                def o(x, a, d):
                    v = Vector((x * .55, (a - (y - f * .5)) * 1.0)); v.normalize(); return (x + v.x * d, a + v.y * d)
                q = [(*o(x0, a0, o0), z0), (*o(x1, a1, o0), z0), (*o(x1, a1, o1), z1), (*o(x0, a0, o1), z1)]
                b.poly(q if f < 0 else q[::-1], m, None, True)
    F = -2.27 - .004                                     # tail: full-width lamp band, number plate
    b.cbox((0, F - .001, .625), (1.40, .012, .165), 'Rubber')
    for s in (-1, 1):
        for k in range(3):
            b.cbox((s * (.60 - k * .125), F - .010, .625), (.112, .012, .135), 'LampRed' if k != 1 else 'Chrome')
    b.cbox((0, F - .010, .600), (.34, .010, .115), 'Rubber')
    b.rect(-.16, .16, .548, .652, F - .0165, 'Plate', 'fit')
    b.tube([(.52, -1.95, .275), (.52, -2.27, .268)], .022, 'MetalRust', 12, caps=False); b.at(Matrix.Translation((.52, -2.268, .268)) @ rot(x=math.pi / 2)).lathe([(.021, 0), (0, 0)][::-1], 'PhoneBody', 12); b.at(Matrix.Identity(4))
    F = 2.27 + .004                                      # nose: grille between four round lamps
    b.cbox((0, F + .001, .595), (1.40, .012, .160), 'Rubber')
    for k in range(6):
        b.cbox((0, F + .010, .535 + k * .024), (.74, .014, .007), 'Chrome')
    for x in (-.37, 0, .37):
        b.cbox((x, F + .010, .595), (.010, .016, .15), 'Chrome')
    for s in (-1, 1):
        for x in (.455, .605):
            m = Matrix.Translation((s * x, F, .595)) @ rot(x=-math.pi / 2)
            b.at(m).lathe([(.070, 0), (.072, .018), (.062, .024), (.058, .012)], 'Chrome', 22)
            b.lathe([(.060, .012), (.045, .020), (.022, .025), (0, .026)], 'HeadLamp', 22)
        b.at(Matrix.Identity(4))
    b.cbox((0, F + .062, .43), (.34, .010, .115), 'Rubber')
    b.at(Matrix.Translation((0, F + .0685, .378)) @ rot(math.pi)).rect(-.16, .16, 0, .104, 0, 'Plate', 'fit')
    b.at(Matrix.Identity(4))
    amber = MB(name + '_Hazard')
    for s in (-1, 1):
        amber.cbox((s * .745, -2.268, .625), (.088, .024, .125), 'LampAmber')
        amber.cbox((s * .740, 2.268, .595), (.092, .024, .120), 'LampAmber')
        amber.cbox((s * (skin(1.90, .60) + .004), 1.90, .62), (.014, .085, .040), 'LampAmber')
    return b.build(), amber.build()


def bulkhead_light():
    b = MB('WallLamp')
    b.at(rot(x=math.pi / 2)).lathe([(0, 0), (.10, 0), (.10, .035), (.055, .05), (0, .05)], 'MetalBlack', 12)
    b.at(Matrix.Identity(4)).tube([(0, -.04, 0), (0, -.16, .05), (0, -.26, .02)], .012, 'MetalBlack', 6)
    b.at(Matrix.Translation((0, -.27, -.07))).lathe([(.15, -.03), (.06, .06), (.03, .10), (0, .10)], 'MetalGreen', 14)
    b.lathe([(0, .055), (.055, .055), (.143, -.028)][::-1] and [(.143, -.03), (.055, .05), (0, .05)][::-1], 'MetalBlack', 14)
    bulb = MB('WallLampBulb')
    bulb.at(Matrix.Translation((0, -.27, -.10))).lathe([(0, -.045), (.03, -.032), (.042, 0), (.03, .035), (0, .06)], 'BulbCold', 10)
    return b.build(), bulb.build()


def gate():
    """Sliding bar gate, 3.5 m wide, pivot at floor centre, thin along Y."""
    b = MB('Gate')
    W, H = 3.5, 3.3
    for x in (-W / 2 + .03, W / 2 - .03):
        b.cbox((x, 0, H / 2), (.06, .06, H), 'MetalBlack')
    for z in (.10, 1.25, H - .1):
        b.cbox((0, 0, z), (W, .05, .06), 'MetalBlack')
    n = 27
    for i in range(1, n):
        b.at(Matrix.Translation((-W / 2 + W * i / n, 0, .05))).lathe([(0, 0), (.0105, 0), (.0105, H - .1), (.0105, H + .02), (0, H + .14)], 'MetalBlack', 6)
    b.at(Matrix.Identity(4)).cbox((-W / 2 + .22, 0, 1.12), (.3, .09, .34), 'MetalRust')
    return b.build()


# ------------------------------------------------------------------ hands
def finger(P, pts, r):
    d = None
    for i in range(len(pts) - 1):
        c = cap(P, pts[i], pts[i + 1], r * (1 - .09 * i), r * (1 - .09 * (i + 1)))
        d = c if d is None else smin(d, c, .003)
    return d


def hand_object(name, palm, fingers, wrist, elbow, palm_r=.0135, step=.0027, k=.012):
    """palm: [(a, b, r)], fingers: [([joints], r)]"""
    def fn(P):
        d = None
        for a, b, r in palm:
            c = cap(P, a, b, r)
            d = c if d is None else smin(d, c, k)
        d = smin(d, cap(P, wrist, np.array(wrist) + (np.array(elbow) - wrist) * .35, .026, .031), .02)
        f = None
        for pts, r in fingers:
            c = finger(P, pts, r)
            f = c if f is None else np.minimum(f, c)
        return smin(d, f, .007)
    allp = np.array([p for a, b, r in palm for p in (a, b)] + [p for pts, r in fingers for p in pts] + [wrist, tuple(np.array(wrist) + (np.array(elbow) - wrist) * .35)])
    return sdf_object(name, fn, allp.min(0) - .045, allp.max(0) + .045, step, 'Glove', ratio=.22, tile=.075)


def sleeve(name, wrist, elbow, r0=.043, r1=.068):
    w, e = Vector(wrist), Vector(elbow)
    d = (e - w).normalized()
    b = MB(name)
    n, seg = 40, 36
    a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); c = a.cross(d)
    L = (e - w).length
    R = []
    for i in range(n + 1):
        t = i / n
        base = r0 + (r1 - r0) * t
        ring = []
        for k in range(seg):
            q = 2 * math.pi * k / seg
            fold = math.sin(t * 27 + 2.3 * math.sin(q + 5 * t) + 1.1 * math.sin(2 * q - t * 9 + 1))
            f = .0052 * (max(fold, -.35) + .1) * (.45 + .55 * math.sin(q * 1.0 + 7 * t + .8) ** 2) + .0014 * math.sin(3 * q + t * 33) + .0008 * math.sin(7 * q - t * 70)
            hem = .0022 * (1 - abs(max(0, min(1, t * L / .028)) * 2 - 1) ** 6) * (t * L < .028)          # stitched band at the cuff
            ring.append(w + d * (t * L - .015) + (a * math.cos(q) + c * math.sin(q)) * (base + f * min(1, .25 + t * L / .05) + hem))
        R.append(ring)
    lip = [w - d * .019 + (p - w + d * .015) * .955 for p in R[0]]                     # rolled edge, then the lining running back up the arm
    R = [[w + d * (.075) + (p - w + d * .015) * .72 for p in R[0]], [w - d * .010 + (p - w + d * .015) * .86 for p in R[0]], lip] + R
    for i in range(len(R) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            b.poly([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], 'Coat', [(u * 4 / seg, v * L / n / .075) for u, v in ((k + 1, i), (k, i), (k, i + 1), (k + 1, i + 1))], True)
    return b.build(weld=True)


def phone_rig():
    """Left hand and phone. Origin = phone centre, screen faces -Y (the camera)."""
    w, h, t = .076, .160, .0085
    n, r = 5, .011
    def outline(ins):
        o = []
        for cx, cz, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n)
                o.append((cx + (r - ins) * math.cos(a), cz + (r - ins) * math.sin(a)))
        return o
    b = MB('PhoneBody')
    prof = [(.0012, -t / 2), (0, -t / 2 + .0016), (0, t / 2 - .0016), (.0016, t / 2)]
    rings = [[(x, y, z) for x, z in outline(ins)] for ins, y in prof]
    b.poly(rings[0], 'PhoneBody'); b.poly(rings[-1][::-1], 'PhoneBody')
    for i in range(3):
        for k in range(len(rings[0])):
            j = (k + 1) % len(rings[0])
            b.poly([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]], 'PhoneBody', None, True)
    b.cbox((.020, t / 2 + .001, .058), (.024, .003, .030), 'PhoneBody')
    body = b.build(weld=True)
    sw, sh, bar = .0692, .1500, .0130
    s = MB('PhoneScreen')
    v0 = 1 - (sh - bar) / sw * 512 / 4096                # one screenful of the 4096 px feed; the game scrolls the offset
    s.rect(-sw / 2, sw / 2, -sh / 2, sh / 2 - bar, -t / 2 - .0004, 'PhoneScreen', [(0, v0), (1, v0), (1, 1), (0, 1)])
    ov = MB('PhoneOverlay')
    ov.rect(-sw / 2, sw / 2, -sh / 2, sh / 2, -t / 2 - .0008, 'PhoneOverlay', 'fit')
    hb = MB('PhoneBar')
    hb.rect(-sw / 2, sw / 2, sh / 2 - bar, sh / 2, -t / 2 - .0004, 'PhoneBar', 'fit')
    wrist, elbow = (-.062, .060, -.128), (-.165, .015, -.42)
    palm = [(wrist, (-.034, .036, -.028), .0145), (wrist, (-.020, .035, -.044), .0145), (wrist, (-.010, .033, -.062), .0145), (wrist, (-.008, .032, -.080), .0135),
            (wrist, (-.047, .024, -.070), .0155)]
    f = []
    for i, (z, rad) in enumerate([(-.020, .0094), (-.040, .0096), (-.060, .0092), (-.077, .0082)]):
        f.append(([(-.030 + .008 * i, .036, z - .008), (.012, .0205, z), (.0445, .0125, z + .003), (.0505, -.002, z + .005), (.0385, -.0135, z + .007)], rad))
    f.append(([(-.047, .024, -.070), (-.0545, .008, -.046), (-.0470, -.0120, -.022), (-.0300, -.0175, -.002)], .0112))
    hand = hand_object('PhoneHand', palm, f, wrist, elbow)
    return [body, s.build(), hb.build(), ov.build(), hand, sleeve('PhoneSleeve', wrist, elbow)]


def umbrella_rig():
    """Right hand round an umbrella shaft. Origin = grip, shaft +Z."""
    b = MB('Umbrella')
    b.tube([(0, 0, .062), (0, 0, .058), (0, 0, .02), (0, 0, -.04), (0, 0, -.100), (0, .003, -.120), (0, .011, -.138), (0, .025, -.150), (0, .041, -.150), (0, .055, -.140), (0, .062, -.124), (0, .0635, -.110), (0, .0635, -.106)],
           [.0105, .0130, .0135, .0135, .0132, .0130, .0128, .0126, .0126, .0126, .0126, .0120, .0095], 'Handle', 18)
    b.tube([(0, 0, .058), (0, 0, .072)], .0085, 'Chrome', 14)
    b.tube([(0, 0, .05), (0, 0, .99)], .0052, 'UmbrellaMetal', 8)
    b.tube([(0, 0, .93), (0, 0, 1.0)], [.009, .003], 'UmbrellaMetal', 8)
    ribs, R, top, drop = 8, .64, .95, .23
    def pt(a, t):
        k = (a / (2 * math.pi / ribs)) % 1
        sag = 4 * k * (1 - k)
        r = R * math.sin(t * 1.12) / math.sin(1.12) * (1 - .045 * sag * t)
        z = top - drop * (1 - math.cos(t * 1.12)) / (1 - math.cos(1.12)) - .020 * sag * t ** 1.5
        return (r * math.cos(a), r * math.sin(a), z)
    sub, rows = 6, 9
    for i in range(ribs * sub):
        a0, a1 = 2 * math.pi * i / (ribs * sub), 2 * math.pi * (i + 1) / (ribs * sub)
        for j in range(rows):
            t0, t1 = j / rows, (j + 1) / rows
            q = [pt(a0, t0), pt(a0, t1), pt(a1, t1), pt(a1, t0)]
            b.poly(q if j else q[:3], 'UmbrellaCloth', [(x / .35, y / .35) for x, y, z in (q if j else q[:3])], True)
    for i in range(ribs):
        a = 2 * math.pi * i / ribs
        b.tube([Vector(pt(a, t / 8)) - Vector((0, 0, .006)) for t in range(1, 9)], .0022, 'UmbrellaMetal', 5)
        m = Vector(pt(a, .52)) - Vector((0, 0, .008))
        b.tube([(math.cos(a) * .012, math.sin(a) * .012, .70), m], .0019, 'UmbrellaMetal', 5)
    b.tube([(0, 0, .685), (0, 0, .715)], .012, 'UmbrellaMetal', 8)
    u = b.build()
    wrist, elbow = (.062, -.050, -.050), (.150, -.185, -.330)
    palm = [(wrist, (.032, -.006, .030), .0135), (wrist, (.034, .000, .010), .0135), (wrist, (.034, .002, -.010), .0135), (wrist, (.032, .000, -.030), .013), (wrist, (.022, -.026, -.016), .0145)]
    f = []
    for z, rad in [(.034, .0096), (.012, .0098), (-.010, .0094), (-.031, .0084)]:
        f.append(([(.034, .000, z), (.022, .026, z + .003), (-.006, .0275, z + .004), (-.0245, .010, z + .003), (-.0195, -.012, z + .001)], rad))
    f.append(([(.022, -.026, -.016), (.004, -.0285, .012), (-.014, -.0235, .030), (-.027, -.008, .040)], .0112))
    hand = hand_object('UmbrellaHand', palm, f, wrist, elbow)
    return [u, hand, sleeve('UmbrellaSleeve', wrist, elbow)]


def reach_rig():
    """Right hand reaching along +Y, palm down. Origin = wrist."""
    def chain(base, yaw, curl, lens):
        p = Vector(base); pts = [tuple(p)]; pit = 0
        for c, l in zip(curl, lens):
            pit += c
            p = p + Vector((math.sin(yaw) * math.cos(pit), math.cos(yaw) * math.cos(pit), -math.sin(pit))) * l
            pts.append(tuple(p))
        return pts
    wrist, elbow = (0, 0, 0), (.060, -.40, -.070)
    kn = [(-.030, .088, .004), (-.010, .094, .008), (.011, .090, .006), (.029, .080, 0)]
    palm = [(wrist, k_, .0140) for k_ in kn] + [(wrist, (-.030, .034, -.010), .0165)]
    f = [(chain(kn[0], -.16, (-.10, .22, .22), (.043, .026, .021)), .0094), (chain(kn[1], -.03, (.02, .30, .25), (.048, .030, .022)), .0096),
         (chain(kn[2], .08, (.16, .36, .28), (.045, .028, .021)), .0092), (chain(kn[3], .24, (.24, .42, .30), (.035, .022, .018)), .0083),
         (chain((-.030, .034, -.010), -.72, (.12, .10, .12), (.044, .033, .026)), .0112)]
    return [hand_object('ReachHand', palm, f, wrist, elbow), sleeve('ReachSleeve', wrist, elbow)]


def noose():
    """The knot. Origin = where the two sides of the loop run in, +Z up the rope, -Y towards the neck; the standing rope leaves at z = KNOT_LENGTH."""
    b = MB('Noose')
    r, tile = .0135, 2 * math.pi * .0135
    H = KNOT_LENGTH
    for x in (-.0115, .0115):
        b.tube([(x * 1.25, -.030, -.020), (x, -.010, -.004), (x, -.002, .010), (x * .92, 0, .035), (x * .8, .002, H - .012)], r * .98, 'Rope', 10, uvscale=tile)
    b.tube([(0, .010, .02), (0, .006, H * .6), (0, 0, H - .02), (0, 0, H - .008)], r, 'Rope', 10, uvscale=tile)
    turns, rad, cr = 6.6, .0262, .0118
    n = int(turns * 20)
    coil = []
    for i in range(n + 1):
        t = i / n
        a = 2 * math.pi * turns * t + .8
        k = rad + .0012 * math.sin(a * 1.7)
        coil.append((math.cos(a) * k * 1.10, math.sin(a) * k, .016 + t * (H - .034)))
    a = coil[0]                                          # the lowest turn comes out from between the strands
    b.tube([(a[0] * .3, a[1] * .3, a[2] + .006), (a[0] * .7, a[1] * .7, a[2] + .002)] + coil, cr, 'Rope', 10, uvscale=2 * math.pi * cr)
    c, d = coil[-2], coil[-1]                            # and the top turn tucks in beside the standing rope
    b.tube([c, d, (d[0] * .55, d[1] * .55, d[2] + .010), (0, 0, d[2] + .012)], [cr, cr, cr * .95, cr * .8], 'Rope', 9, uvscale=2 * math.pi * cr)
    return b.build()


def build():
    out = {}
    out['TrashCan'] = [trash_can()[0]] if False else list(trash_can())
    out['Dumpster'] = [dumpster()]
    out['DumpsterBlue'] = [dumpster('DumpsterBlue', 'MetalBlue')]
    out['BagA'], out['BagB'] = [bag('BagA', 1)], [bag('BagB', 5, .82)]
    out['Crate'], out['Carton'], out['Pallet'] = [crate()], [carton()], [pallet()]
    out['StreetLamp'], out['Hydrant'], out['Mailbox'] = list(lamp()), [hydrant()], [mailbox()]
    out['CarA'], out['CarB'], out['CarC'] = list(car('CarA', 'CarPaint')), list(car('CarB', 'CarPaint2')), list(car('CarC', 'CarPaint3'))
    out['WallLamp'], out['Gate'], out['Noose'] = list(bulkhead_light()), [gate()], [noose()]
    out['FP_Phone'], out['FP_Umbrella'], out['FP_Reach'] = phone_rig(), umbrella_rig(), reach_rig()
    return out
