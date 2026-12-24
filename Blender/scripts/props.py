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
    b.poly([(-W / 2, -D / 2 + .16, .14), (W / 2, -D / 2 + .16, .14), (W / 2, -D / 2, H), (-W / 2, -D / 2, H)], mat)
    b.poly([(W / 2, D / 2, .14), (-W / 2, D / 2, .14), (-W / 2, D / 2, H + .18), (W / 2, D / 2, H + .18)], mat)
    for s in (-1, 1):
        p = [(s * W / 2, -D / 2 + .16, .14), (s * W / 2, D / 2, .14), (s * W / 2, D / 2, H + .18), (s * W / 2, -D / 2, H)]
        b.poly(p if s > 0 else p[::-1], mat)
        b.cbox((s * (W / 2 + .05), 0, .78), (.1, .78, .13), mat)
        for y in (-.32, .36):
            b.cbox((s * .78, y, .075), (.05, .13, .15), 'Rubber')
        for i in range(3):
            b.cbox((s * (W / 2 + .018), -.24 + i * .30, .5), (.036, .05, .56), mat)
    for i in range(6):
        b.cbox((-W / 2 + .19 + i * .304, -D / 2 + .06, .62), (.05, .10, .86), mat)
    b.cbox((0, -D / 2 - .02, H - .03), (W + .06, .07, .07), mat)
    b.cbox((0, D / 2 + .02, H + .15), (W + .06, .07, .07), mat)
    b.poly([(W / 2, -D / 2 + .16, .14), (-W / 2, -D / 2 + .16, .14), (-W / 2, D / 2, .14), (W / 2, D / 2, .14)], mat)
    for s, lift in ((-1, .0), (1, .22)):                 # rubber lids, one propped by bags
        x0, x1 = (-W / 2, -.01) if s < 0 else (.01, W / 2)
        a, c = Vector((0, D / 2 + .02, H + .2)), Vector((0, -D / 2 - .05, H + .03 + lift))
        b.poly([(x0, c.y, c.z), (x1, c.y, c.z), (x1, a.y, a.z), (x0, a.y, a.z)], 'Rubber')
        b.poly([(x1, c.y, c.z - .025), (x0, c.y, c.z - .025), (x0, a.y, a.z - .025), (x1, a.y, a.z - .025)], 'Rubber')
        b.poly([(x0, c.y, c.z - .025), (x1, c.y, c.z - .025), (x1, c.y, c.z), (x0, c.y, c.z)], 'Rubber')
    return b.build()


def bag(name, seed, s=1.0):
    r = np.random.default_rng(seed)
    b = MB(name)
    seg, rings = 18, 10
    ph = r.uniform(0, 6, 6)
    P = []
    for i in range(rings + 1):
        t = i / rings
        z = .52 * t ** 1.05 * s
        rad = (.34 * math.sin(math.pi * min(1, t * .93 + .10)) ** .55 * (1 - .25 * t)) if t < .92 else (.045 if t < .97 else .10)
        P.append([(rad * s * (1 + .09 * math.sin(3 * a + ph[0] + t * 3) + .06 * math.sin(7 * a + ph[1] + 5 * t) + .035 * math.sin(13 * a + ph[2])) * math.cos(a),
                   rad * s * (1 + .10 * math.sin(2 * a + ph[3]) + .06 * math.sin(6 * a + ph[4] + 4 * t)) * math.sin(a), z)
                  for a in (2 * math.pi * k / seg for k in range(seg))])
    for i in range(rings):
        for k in range(seg):
            j = (k + 1) % seg
            b.poly([P[i][k], P[i][j], P[i + 1][j], P[i + 1][k]], 'Bag', [(k / 6, i / 4), ((k + 1) / 6, i / 4), ((k + 1) / 6, (i + 1) / 4), (k / 6, (i + 1) / 4)], True)
    return b.build(weld=True)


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
    b.lathe([(0, 0), (.15, 0), (.15, .05), (.105, .06), (.10, .46), (.13, .47), (.13, .51), (.105, .52), (.09, .60), (.045, .67), (.03, .70), (0, .70)], 'MetalRed', 16)
    for s in (-1, 1):
        b.at(Matrix.Translation((s * .09, 0, .36)) @ rot(y=s * math.pi / 2)).lathe([(0, 0), (.05, 0), (.05, .05), (.062, .05), (.062, .085), (0, .085)], 'MetalRed', 10)
    b.at(Matrix.Translation((0, -.09, .34)) @ rot(x=math.pi / 2)).lathe([(0, 0), (.065, 0), (.065, .05), (.08, .05), (.08, .09), (0, .09)], 'MetalRed', 12)
    return b.build()


def mailbox():
    b = MB('Mailbox')
    for x in (-.2, .2):
        for y in (-.18, .18):
            b.cbox((x, y, .1), (.05, .05, .2), 'MetalBlue')
    b.cbox((0, 0, .56), (.52, .48, .72), 'MetalBlue', skip='+z')
    n = 8
    pts = [(-.24 * math.cos(math.pi * i / n), .92 + .24 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[i + 1]
        b.poly([(-.26, y0, z0), (.26, y0, z0), (.26, y1, z1), (-.26, y1, z1)], 'MetalBlue', None, True)
    for s in (-1, 1):
        p = [(s * .26, y, z) for y, z in pts]
        b.poly(p[::-1] if s > 0 else p, 'MetalBlue')
    b.cbox((0, -.25, .95), (.36, .04, .05), 'MetalBlack')
    return b.build()


def car(name, paint):
    """Sedan along +Y, lofted from cross-sections; wheels and glass separate materials."""
    b = MB(name)
    #        y     half-width  sill  belt  roof  roof half-width
    S = [(-2.22, .70, .42, .66, .66, .62), (-2.12, .82, .30, .78, .80, .72), (-1.55, .88, .24, .86, .90, .74), (-1.15, .895, .22, .88, .98, .72),
         (-.55, .90, .22, .90, 1.38, .60), (.0, .90, .22, .90, 1.43, .61), (.55, .90, .22, .89, 1.38, .60), (1.15, .89, .22, .87, .95, .70),
         (1.75, .87, .24, .80, .84, .74), (2.10, .80, .30, .70, .72, .70), (2.24, .68, .40, .60, .60, .60)]
    ring = []
    for y, w, sill, belt, roof, rw in S:
        half = [(w * .90, sill), (w, sill + .10), (w * 1.0, belt - .08), (w * .97, belt), (rw + (.02 if roof > 1.1 else 0), max(belt + .004, roof - .05)), (rw * .86, roof), (0, roof + (.02 if roof > 1.1 else .015))]
        ring.append([(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[-2::-1]])
    for i in range(len(ring) - 1):
        cabin = S[i][4] > 1.1 or S[i + 1][4] > 1.1
        both = S[i][4] > 1.1 and S[i + 1][4] > 1.1
        for k in range(len(ring[i]) - 1):
            side_glass = cabin and k in (3, 8)
            shield = cabin and not both and k in (3, 4, 5, 6, 7, 8)
            m = 'CarGlass' if side_glass or shield else paint
            b.poly([ring[i][k], ring[i + 1][k], ring[i + 1][k + 1], ring[i][k + 1]], m, None, True)
    b.poly(ring[0], paint); b.poly(ring[-1][::-1], paint)
    for y in (-1.38, 1.40):
        for s in (-1, 1):
            b.at(Matrix.Translation((s * .74, y, .315)) @ rot(y=s * math.pi / 2))
            b.lathe([(0, .0), (.315, 0), (.325, .05), (.325, .15), (.30, .175), (.21, .175), (.20, .15)], 'Rubber', 22)
            b.lathe([(.20, .15), (.14, .165), (.06, .15), (0, .15)], 'Chrome', 22)
    b.at(Matrix.Identity(4))
    b.cbox((0, 0, .20), (1.62, 4.0, .10), 'Rubber')
    for s in (-1, 1):
        b.cbox((s * .56, -2.20, .60), (.26, .06, .11), 'LampRed')
        b.cbox((s * .56, 2.205, .56), (.28, .06, .12), 'Chrome')
        b.cbox((s * .97, .62, .93), (.17, .08, .12), paint)
        b.cbox((s * .905, 0, .52), (.012, 3.0, .03), 'Chrome')
    b.cbox((0, -2.235, .45), (.50, .02, .12), 'Chrome')
    amber = MB(name + '_Hazard')
    for s in (-1, 1):
        amber.cbox((s * .72, -2.17, .60), (.07, .08, .11), 'LampAmber')
        amber.cbox((s * .74, 2.14, .56), (.08, .08, .10), 'LampAmber')
    return b.build(weld=True), amber.build()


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
    return sdf_object(name, fn, allp.min(0) - .045, allp.max(0) + .045, step, 'Glove', ratio=.22, tile=.15)


def sleeve(name, wrist, elbow, r0=.043, r1=.068):
    w, e = Vector(wrist), Vector(elbow)
    d = (e - w).normalized()
    b = MB(name)
    n, seg = 26, 22
    a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); c = a.cross(d)
    L = (e - w).length
    R = []
    for i in range(n + 1):
        t = i / n
        base = r0 + (r1 - r0) * t
        ring = []
        for k in range(seg):
            q = 2 * math.pi * k / seg
            f = .0042 * math.sin(t * 46 + 1.7 * math.sin(q + t * 5)) * (1 - .35 * t) + .003 * math.sin(3 * q + t * 21)
            ring.append(w + d * (t * L - .015) + (a * math.cos(q) + c * math.sin(q)) * (base + f))
        R.append(ring)
    R.insert(0, [w + d * .03 + (p - w - d * -.015) * .80 for p in R[0]])
    for i in range(len(R) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            b.poly([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], 'Coat', [((k + 1) / seg, i / n * 3), (k / seg, i / n * 3), (k / seg, (i + 1) / n * 3), ((k + 1) / seg, (i + 1) / n * 3)], True)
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
    b.tube([(0, 0, -.10), (0, 0, .06)], .0135, 'Handle', 12)
    b.tube([(0, 0, -.10), (0, .006, -.135), (0, .028, -.155), (0, .052, -.145), (0, .062, -.120)], .0125, 'Handle', 10)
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
            b.poly(q if j else q[:3], 'UmbrellaCloth', [(0, 0)] * (4 if j else 3), True)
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
    """Knot and loop. Origin = where the standing rope leaves the knot; the neck sits at (0, -.088, -.20)."""
    b = MB('Noose')
    r = .0165
    coils = 7
    pts = [(math.cos(2 * math.pi * coils * t) * .025, math.sin(2 * math.pi * coils * t) * .025, -.012 - t * .155) for t in (i / 140 for i in range(141))]
    b.tube(pts, .0135, 'Rope', 8, uvscale=.09)
    b.tube([(0, 0, .02), (0, 0, -.18)], .017, 'Rope', 10, uvscale=.09)
    n = 28
    loop = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        loop.append((math.sin(a) * .066, -.082 + math.cos(a) * .088, -.178 - .030 * (1 - math.cos(a)) / 2))
    b.tube(loop, .0145, 'Rope', 10, caps=False, uvscale=.09)
    b.tube([(.018, .012, -.155), (.026, .020, -.20), (.020, .028, -.25)], [.013, .012, .015], 'Rope', 8, uvscale=.09)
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
