"""What stands inside the shops. Everything is built in the shop's own frame: x to the right, y into the room, z up."""
import math
import numpy as np
from mathutils import Matrix, Vector
from common import *

BOX, CAN, BOTTLE, BAG, COVER, PILL, DEVICE, PLAIN = range(8)             # rows of T_Goods
TV, RADIO, WASHER, TILL, CLOCK, VCR, DRAWERS, PAPER = range(8)           # columns of its DEVICE row
WHITE, GREY, DGREY, BLACK, RED, WINE, PINK, BLUSH, AMBER, LEMON, ORANGE, RUST, GREEN, LEAF, OLIVE, PINE, BLUE, SKY, NAVY, LILAC, PURPLE, PEARL, WOOD, DWOOD, CARD, SAND, TEAL, MINT, MAGENTA, CREAM, SOOT, STONE = range(32)
FLOWERS = (RED, PINK, BLUSH, LEMON, ORANGE, LILAC, PEARL, MAGENTA, CREAM, AMBER)


def cell(row, col, a=.03, b=.97, t0=.03, t1=.97):
    """UV corners of a product face, counter-clockwise from bottom left."""
    u0, v1 = col / 8, 1 - row / 8
    return [(u0 + a / 8, v1 - (1 - t0) / 8), (u0 + b / 8, v1 - (1 - t0) / 8), (u0 + b / 8, v1 - (1 - t1) / 8), (u0 + a / 8, v1 - (1 - t1) / 8)]


def plain(i):
    q = i % 4
    return ((i // 4 + (.25 if q % 2 == 0 else .75)) / 8, 1 - (7 + (.25 if q < 2 else .75)) / 8)


class Fit:
    def __init__(self, mesh, seed):
        self.m, self.r = mesh, np.random.default_rng(seed)

    # -------------------------------------------------------------- pieces
    def block(self, c, s, col, front=None, rot=0., skip='-z', top=None):
        """A box in one plain colour, optionally with a product face on the front (towards the street)."""
        m = self.m; keep = m.mtx
        m.mtx = keep @ Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z')
        x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
        q = {'-y': [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)], '+y': [(x, y, -z), (-x, y, -z), (-x, y, z), (x, y, z)],
             '-x': [(-x, y, -z), (-x, -y, -z), (-x, -y, z), (-x, y, z)], '+x': [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)],
             '+z': [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], '-z': [(-x, y, -z), (x, y, -z), (x, -y, -z), (-x, -y, -z)]}
        for k, p in q.items():
            if k in skip.split():
                continue
            uv = front if front and k == '-y' else [plain(top if top is not None and k == '+z' else col)] * 4
            m.poly(p, 'Goods', uv)
        m.mtx = keep

    def item(self, x, y, z, row, col, w, d, h, rot=0.):
        """A packet: product face on all four sides, a slice of it on top."""
        m = self.m; keep = m.mtx
        m.mtx = keep @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
        X, Y = w / 2, d / 2; uv, side = cell(row, col), cell(row, col, .03, .3)
        m.poly([(-X, -Y, 0), (X, -Y, 0), (X, -Y, h), (-X, -Y, h)], 'Goods', uv); m.poly([(X, Y, 0), (-X, Y, 0), (-X, Y, h), (X, Y, h)], 'Goods', uv)
        m.poly([(X, -Y, 0), (X, Y, 0), (X, Y, h), (X, -Y, h)], 'Goods', side); m.poly([(-X, Y, 0), (-X, -Y, 0), (-X, -Y, h), (-X, Y, h)], 'Goods', side)
        m.poly([(-X, -Y, h), (X, -Y, h), (X, Y, h), (-X, Y, h)], 'Goods', cell(row, col, .06, .2, .04, .10))
        m.mtx = keep

    def turned(self, x, y, z, prof, row=None, col=None, seg=8, colour=None, tilt=None):
        """Lathe with either a label wrapped round it or one plain colour."""
        m = self.m; keep = m.mtx
        m.mtx = keep @ Matrix.Translation((x, y, z)) @ (tilt or Matrix.Identity(4))
        H = prof[-1][1] - prof[0][1] or 1
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(seg):
                a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
                p = [(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0), (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r1 * math.cos(a0), r1 * math.sin(a0), z1)]
                if colour is None:
                    t0, t1 = (z0 - prof[0][1]) / H, (z1 - prof[0][1]) / H
                    f = lambda k, t: ((col + .02 + .96 * ((k / seg * 2) % 1.0001 if False else k / seg)) / 8, 1 - (row + 1 - .02 - .96 * t) / 8)
                    uv = [f(k, t0), f(k + 1, t0), f(k + 1, t1), f(k, t1)]
                else:
                    uv = [plain(colour)] * 4
                if r0 < 1e-6: p, uv = p[1:], uv[1:]
                elif r1 < 1e-6: p, uv = p[:3], uv[:3]
                m.poly(p, 'Goods', uv, True)
        m.mtx = keep

    def goods(self, x, y, z, room, face=0.):
        """One random product, no taller than room; returns its width."""
        r = self.r; k = r.random(); c = int(r.integers(8))
        if k < .42:
            w, h = r.uniform(.11, .19), min(room, r.uniform(.16, .30)); self.item(x + w / 2, y, z, BOX, c, w, .07, h, face); return w
        if k < .62:
            self.can(x + .04, y, z, c); return .08
        if k < .82:
            h = min(room, .28); self.bottle(x + .04, y, z, c, h); return .082
        w, h = r.uniform(.14, .19), min(room, r.uniform(.18, .26)); self.item(x + w / 2, y, z, BAG, c, w, .05, h, face); return w

    def can(self, x, y, z, c): self.turned(x, y, z, [(.034, 0), (.036, .006), (.036, .104), (.033, .112), (0, .1121)], CAN, c)

    def bottle(self, x, y, z, c, h=.28): self.turned(x, y, z, [(.034, 0), (.036, .02 * h), (.036, .58 * h), (.014, .80 * h), (.013, .95 * h), (.015, .96 * h), (.015, h), (0, h * 1.001)], BOTTLE, c)

    def shelf(self, x0, x1, y, z, kind='goods', room=.30, fill=.94, deep=1):
        r, x = self.r, x0
        while x < x1 - .10:
            if r.random() > fill: x += r.uniform(.06, .22); continue
            run, c = int(r.integers(2, 6)), int(r.integers(8))          # the same thing several times over, as shops do
            row = {'goods': [BOX, CAN, BOTTLE, BAG][int(r.integers(4))], 'pills': PILL, 'tapes': COVER, 'bottles': BOTTLE, 'cans': CAN, 'boxes': BOX}[kind]
            w = {BOX: r.uniform(.12, .19), CAN: .078, BOTTLE: .080, BAG: r.uniform(.15, .20), PILL: r.uniform(.07, .14), COVER: .112}[row]
            h = min(room, {BOX: r.uniform(.17, .29), CAN: .112, BOTTLE: r.uniform(.22, .30), BAG: r.uniform(.18, .27), PILL: r.uniform(.06, .15), COVER: .195}[row])
            if kind == 'tapes': run = 1; c = int(r.integers(4))
            for _ in range(run):
                if x + w > x1: break
                for q in range(deep if row != COVER else 1):
                    yy = y + q * (.09 if row in (CAN, BOTTLE) else .10)
                    if row == CAN: self.can(x + w / 2, yy, z, c); self.can(x + w / 2, yy, z + .112, c) if room > .24 and r.random() < .7 else None
                    elif row == BOTTLE: self.bottle(x + w / 2, yy, z, c, h)
                    else: self.item(x + w / 2, yy, z, row, c, w * .97, .03 if row == COVER else .06, h, r.normal(0, .03))
                x += w + .006
            x += r.uniform(.004, .03)

    def rack(self, x0, x1, y, H, levels, kind, colour=WHITE, depth=.30, back=True):
        """Shelving against a wall, open towards the street. y is its back."""
        gap = (H - .12) / levels
        for x in (x0, x1): self.block((x, y - depth / 2, H / 2), (.03, depth, H), colour)
        if back: self.block(((x0 + x1) / 2, y - .01, H / 2), (x1 - x0, .02, H), colour)
        for k in range(levels):
            z = .10 + k * gap
            self.block(((x0 + x1) / 2, y - depth / 2, z), (x1 - x0, depth, .022), colour, skip='')
            self.shelf(x0 + .03, x1 - .02, y - depth + .07, z + .012, kind, gap - .06, deep=2 if kind not in ('tapes', 'pills') else 1)
        self.block(((x0 + x1) / 2, y - depth / 2, H), (x1 - x0 + .03, depth, .025), colour, skip='')

    def gondola(self, x, y0, y1, H=1.62, kind='goods', header=BLUE):
        """Free-standing shop shelving running away from the window, stocked on both sides and on the end."""
        m = self.m; keep = m.mtx; L = y1 - y0
        self.block((x, (y0 + y1) / 2, .07), (.58, L, .14), DGREY); self.block((x, (y0 + y1) / 2, H / 2), (.04, L, H), CREAM); self.block((x, (y0 + y1) / 2, H + .05), (.10, L, .10), header, skip='')
        for s in (-1, 1):                                # turn the frame so that each side is "the front"
            m.mtx = keep @ Matrix.Translation((x, (y0 + y1) / 2, 0)) @ Matrix.Rotation(math.pi / 2 * s, 4, 'Z')
            for k in range(4):
                z = .15 + k * .37
                self.block((0, -.15, z), (L, .27, .02), WHITE, skip=''); self.block((0, -.288, z), (L, .006, .035), [RED, LEMON, WHITE, LEMON][k], skip='')
                self.shelf(-L / 2 + .02, L / 2 - .02, -.235, z + .012, kind, .31, .96, 2)
        m.mtx = keep @ Matrix.Translation((x, y0, 0))
        self.block((0, -.02, .72), (.58, .04, 1.44), CREAM)
        for k in range(4): z = .15 + k * .34; self.block((0, -.13, z), (.56, .20, .02), WHITE, skip=''); self.shelf(-.27, .27, -.15, z + .012, ['bottles', 'cans', 'goods', 'goods'][k], .28, 1.)
        m.mtx = keep

    def counter(self, x0, x1, y, d=.62, h=1.0, side='Counter'):
        self.m.cbox(((x0 + x1) / 2, y, h / 2), (x1 - x0, d, h), side); self.m.cbox(((x0 + x1) / 2, y - .02, h + .02), (x1 - x0 + .08, d + .10, .04), 'MetalBlack')

    def till(self, x, y, z, rot=0.):
        m = self.m; keep = m.mtx; m.mtx = keep @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
        self.block((0, 0, .05), (.40, .40, .10), DGREY)
        m.poly([(-.19, -.17, .10), (.19, -.17, .10), (.19, .08, .22), (-.19, .08, .22)], 'Goods', cell(DEVICE, TILL, .05, .95, .05, .70))
        self.block((0, .13, .17), (.38, .12, .14), DGREY); self.block((0, .13, .31), (.03, .03, .14), DGREY); self.block((0, .12, .42), (.24, .05, .10), BLACK, cell(DEVICE, TILL, .08, .92, .72, .92)); m.mtx = keep

    def stool(self, x, y, h=.72, col=RED):
        self.turned(x, y, 0, [(0, .0), (.17, .0), (.165, .02), (.03, .035), (.022, h - .08), (.05, h - .07)], colour=GREY, seg=12)
        self.turned(x, y, h - .07, [(0, 0), (.165, 0), (.175, .03), (.165, .065), (.10, .075), (0, .076)], colour=col, seg=14)

    def chair(self, x, y, rot, col=DWOOD):
        m = self.m; keep = m.mtx; m.mtx = keep @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z')
        for a in (-.17, .17):
            self.block((a, -.17, .22), (.03, .03, .44), col); self.block((a, .17, .43), (.03, .03, .86), col)
        self.block((0, 0, .45), (.40, .40, .035), col, skip='')
        for z in (.62, .72, .82): self.block((0, .17, z), (.34, .018, .05), col, skip='')
        m.mtx = keep

    def table(self, x, y, r=.34, col=CREAM):
        self.turned(x, y, 0, [(0, 0), (.21, 0), (.20, .02), (.035, .04), (.03, .70)], colour=BLACK, seg=12); self.turned(x, y, .70, [(0, 0), (r, 0), (r, .03), (0, .031)], colour=col, seg=22)

    def set(self, x, y, z, w, h, d, kind=TV, rot=0.):
        """A television, radio or tape deck."""
        m = self.m; keep = m.mtx; m.mtx = keep @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
        if kind == TV:
            self.block((0, 0, h / 2), (w, d * .45, h), [DWOOD, DGREY, BLACK, WOOD][int(self.r.integers(4))]); self.block((0, d * .32, h * .46), (w * .7, d * .5, h * .66), BLACK)
            b = d * .225 + .004; m.poly([(-w * .44, -b, h * .10), (w * .24, -b, h * .10), (w * .24, -b, h * .92), (-w * .44, -b, h * .92)], 'Goods', cell(DEVICE, TV))
            for k in range(2): self.turned(w * .36, -b + .004, h * (.78 - .2 * k), [(.028, 0), (.026, .02), (0, .021)], colour=STONE, seg=8, tilt=Matrix.Rotation(math.pi / 2, 4, 'X'))
            for s in (-1, 1): m.tube([(0, 0, h), (s * w * .4, .02, h + w * .55)], .004, 'Chrome', 4)
        else:
            self.block((0, 0, h / 2), (w, d, h), DWOOD if kind == RADIO else BLACK, cell(DEVICE, kind, .02, .98, .24, .80))
        m.mtx = keep

    def bouquet(self, x, y, z, size=1., wide=.16):
        r = self.r
        self.turned(x, y, z, [(0, 0), (.075, 0), (.105, .25), (.11, .26), (.10, .255), (.085, .20), (0, .20)], colour=[GREY, DGREY, TEAL, GREY][int(r.integers(4))], seg=10)
        a, b = FLOWERS[int(r.integers(len(FLOWERS)))], FLOWERS[int(r.integers(len(FLOWERS)))]
        for k in range(int(9 * size)):
            q, t = r.uniform(0, 6.283), math.sqrt(r.random()) * wide
            p = Vector((x + math.cos(q) * t, y + math.sin(q) * t, z + r.uniform(.40, .60) - t * .5)); base = Vector((x + math.cos(q) * t * .3, y + math.sin(q) * t * .3, z + .2))
            self.leaf(base, p, GREEN if k % 2 else LEAF)
            s = r.uniform(.026, .046); self.turned(*p, [(0, -s * .7), (s * .8, -s * .2), (s, s * .3), (s * .55, s * .75), (0, s * .6)], colour=a if r.random() < .7 else b, seg=6)
        for k in range(int(8 * size)):
            q = r.uniform(0, 6.283); base = Vector((x, y, z + .2)); self.leaf(base, base + Vector((math.cos(q) * wide * 1.2, math.sin(q) * wide * 1.2, r.uniform(.08, .34))), [GREEN, LEAF, PINE, OLIVE][k % 4], .035)

    def leaf(self, a, b, col, w=.012):
        d = b - a; s = d.cross(Vector((.3, 1, .2))).normalized() * w; c = a + d * .55
        for p in ([a, c + s, b, c - s],): self.m.poly(p, 'Goods', [plain(col)] * 4); self.m.poly(p[::-1], 'Goods', [plain(col)] * 4)

    def pendant(self, x, y, top, z, col=BLACK, r=.17):
        self.m.tube([(x, y, z + .16), (x, y, top)], .006, 'Rubber', 4)
        self.turned(x, y, z, [(r, 0), (r * .92, .05), (r * .45, .13), (.03, .16), (0, .162)], colour=col, seg=16); self.turned(x, y, z, [(r * .45, .125), (r * .90, .045), (r * .985, 0)][::-1][::-1], colour=CREAM, seg=16)
        self.m.at_(x, y, z).lathe([(0, .0), (.035, .02), (.04, .05), (.02, .09), (0, .095)], 'LampLens', 10); self.m.back_()

    def guitar(self, x, y, z, col):
        m = self.m
        def slab(pts, t, c):
            f = [(x + px, y, z + pz) for px, pz in pts]; bk = [(px, y + t, pz) for px, _, pz in f]
            m.poly(f, 'Goods', [plain(c)] * len(f))
            for k in range(len(f)): j = (k + 1) % len(f); m.poly([f[j], f[k], bk[k], bk[j]], 'Goods', [plain(DWOOD)] * 4)
        out = []
        for k in range(24):
            a = 2 * math.pi * k / 24; s, c = math.sin(a), math.cos(a); rad = .19 - .035 * c - .045 * math.exp(-((c - .15) / .28) ** 2); out.append((s * rad, .24 + c * .24))
        slab(out[::-1], .07, col); m.mtx, keep = m.mtx @ Matrix.Translation((0, -.004, 0)), m.mtx
        slab([(.045 * math.cos(a), .30 + .045 * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(14))], .003, BLACK); slab([(-.022, .30), (.022, .30), (.020, .90), (-.020, .90)], .02, SOOT); slab([(-.032, .90), (.032, .90), (.038, 1.06), (-.038, 1.06)], .02, DWOOD); slab([(-.05, .10), (.05, .10), (.05, .125), (-.05, .125)], .01, SOOT)
        m.mtx = keep


def furnish(key, m, W, D, seed):
    """m: the shop's _Interior mesh, whose glow goes out with the lights. The window runs from x = .55 to W - 2.4; the way in is on the right."""
    f = Fit(m, seed); r = f.r; X1 = W - 2.5; wall = D - .02
    m.cbox((W - 1.52, .95, .008), (.95, .60, .016), 'Rubber')              # doormat
    if key == 'Laundry':
        n = int((X1 - .4) // .70)
        for k in range(n):
            x = .75 + k * .70
            for z, h in ((.0, .90), (.92, .88)):
                f.block((x, wall - .33, z + h / 2), (.67, .64, h), WHITE); m.poly([(x - .31, wall - .655, z + h - .15), (x + .31, wall - .655, z + h - .15), (x + .31, wall - .655, z + h - .03), (x - .31, wall - .655, z + h - .03)], 'Goods', cell(DEVICE, WASHER, .02, .98, .3, .7))
                q = Matrix.Translation((x, wall - .65, z + .40)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); keep = m.mtx; m.mtx = keep @ q
                m.lathe([(.235, 0), (.235, .025), (.20, .045), (.185, .02)], 'Chrome', 24); m.lathe([(.187, .018), (.12, .040), (0, .048)], 'CarGlass', 24); m.mtx = keep
                if r.random() < .22: f.item(x + r.uniform(-.1, .1), wall - .45, z + h, BOX, int(r.integers(8)), .16, .08, .22) if z > .5 else None
        f.block((2.9, 1.15, .80), (2.6, .75, .05), CREAM, skip='')
        for x in (1.75, 4.05): f.block((x, 1.15, .39), (.06, .60, .78), GREY)
        for k in range(9): f.block((1.9 + k % 5 * .46, 1.05 + k // 5 * .22, .87 + .02 * (k % 2)), (.34, .28, .09 + .04 * (k % 3)), [WHITE, SKY, BLUSH, PEARL, TEAL, CREAM, RED, SAND, NAVY][k], rot=r.normal(0, .12))
        for k in range(3):
            x = 4.9 + k * .56; f.block((x, .62, .44), (.48, .44, .04), ORANGE, skip=''); f.block((x, .84, .70), (.48, .04, .46), ORANGE); [f.block((x + a, .62 + b, .21), (.03, .03, .42), GREY) for a in (-.18, .18) for b in (-.16, .16)]
        for x, y, c in ((1.0, .75, SKY), (4.45, 1.75, LEMON)):
            f.turned(x, y, 0, [(0, .01), (.20, .01), (.25, .30), (.26, .31), (.24, .30), (.19, .10), (0, .10)], colour=c, seg=14)
            for k in range(5): f.turned(x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), .22 + k * .03, [(0, -.06), (.11, -.02), (.10, .05), (0, .08)], colour=[WHITE, NAVY, BLUSH, STONE, RED][k], seg=7)
        f.block((W - .16, 2.0, 1.35), (.26, .62, 1.1), BLUE)
    elif key == 'Noodle':
        f.counter(.7, X1 - .2, 1.25, .55, 1.02)
        for k in range(6): f.stool(1.15 + k * .92, .72)
        for k in range(6):
            x = 1.15 + k * .92
            if k % 2 == 0: f.turned(x, 1.12, 1.04, [(0, 0), (.05, 0), (.055, .02), (.11, .085), (.10, .082), (.05, .03), (0, .06)], colour=[WHITE, NAVY, WINE][k // 2], seg=16)
            f.bottle(x + .36, 1.34, 1.04, 2, .17); f.bottle(x + .43, 1.34, 1.04, 1, .15); f.turned(x + .52, 1.32, 1.04, [(0, 0), (.035, 0), (.04, .11), (.036, .11), (0, .02)], colour=WOOD, seg=8); [m.tube([(x + .52 + a, 1.32, 1.08), (x + .52 + a * 2.2, 1.32 + b, 1.27)], .003, 'Handle', 3) for a, b in ((-.01, .01), (.0, -.012), (.012, .008))]
        f.block((4.0, wall - .32, .45), (2.7, .60, .90), GREY); [f.turned(3.1 + k * .75, wall - .34, .90, [(0, 0), (.20, 0), (.20, .30), (.21, .31), (.19, .31), (.18, .26), (0, .26)], colour=GREY, seg=18) for k in range(3)]
        f.rack(.5, 2.4, wall, 1.9, 4, 'bottles', DWOOD, .26); f.rack(5.6, X1 + .2, wall, 1.9, 4, 'boxes', DWOOD, .26)
        for k in range(6):                               # paper lanterns
            x = 1.0 + k * 1.0; m.tube([(x, .55, 2.60), (x, .55, 3.0)], .004, 'Rubber', 4); keep = m.mtx; m.mtx = keep @ Matrix.Translation((x, .55, 2.38))
            m.lathe([(.05, -.20), (.12, -.17), (.165, -.10), (.18, 0), (.165, .10), (.12, .17), (.05, .20)], 'Lantern', 18); m.mtx = keep; f.turned(x, .55, 2.15, [(0, 0), (.06, 0), (.06, .03), (0, .031)], colour=BLACK, seg=12); f.turned(x, .55, 2.57, [(0, 0), (.06, 0), (.06, .03), (0, .031)], colour=BLACK, seg=12)
    elif key == 'Repair':
        f.counter(1.0, 5.6, 1.75, .75, .92)
        for x, y, z, w, k in ((1.5, 1.7, .96, .52, TV), (2.35, 1.75, .96, .44, TV), (3.1, 1.6, .96, .34, RADIO), (3.75, 1.75, .96, .48, TV), (4.5, 1.65, .96, .42, VCR), (4.5, 1.65, 1.08, .40, VCR), (5.2, 1.75, .96, .36, RADIO)): f.set(x, y, z, w, w * (.78 if k == TV else .5 if k == RADIO else .26), w * (.9 if k == TV else .5), k, r.normal(0, .15))
        for x, y, z, w in ((.95, .55, 0, .66), (1.75, .62, 0, .58), (.98, .55, .52, .50), (2.5, .52, 0, .52), (1.72, .6, .46, .44)): f.set(x, y, z, w, w * .78, w * .8, TV, r.normal(0, .10))
        f.rack(5.7, X1 + .3, wall, 2.0, 5, 'boxes', DWOOD, .32); f.block((4.0, wall - .15, .55), (2.4, .28, 1.1), GREY, cell(DEVICE, DRAWERS))
        for k in range(4): m.tube([(3.2 + k * .3, .5, 0), (3.2 + k * .3, .5, .02), (3.3 + k * .28, .62, .03)], .02, 'Rubber', 5)
        f.pendant(2.2, 1.6, 3., 1.95, PINE); f.pendant(4.3, 1.6, 3., 1.95, PINE)
    elif key in ('Books',):
        for x, y, w in ((1.8, 1.0, 1.5), (4.2, 1.1, 1.7)):
            f.block((x, y, .72), (w, .7, .05), DWOOD, skip=''); [f.block((x + a * (w / 2 - .06), y + b * .28, .35), (.06, .06, .70), DWOOD) for a in (-1, 1) for b in (-1, 1)]
            for k in range(int(w / .22)):
                for q in range(int(r.integers(1, 6))): f.item(x - w / 2 + .14 + k * .22, y + r.uniform(-.12, .12), .745 + q * .035, COVER, int(r.integers(4, 8)), .17, .23, .033, r.normal(0, .2))
        f.chair(6.1, 1.2, 2.6)
    elif key == 'Pharmacy':
        for k, x in enumerate((1.35, 2.75, 4.15)):
            f.block((x, 1.05, .06), (1.05, .34, .12), DGREY); [f.block((x + s * .52, 1.05, .62), (.03, .34, 1.24), WHITE) for s in (-1, 1)]; f.block((x, 1.18, .62), (1.05, .02, 1.24), CREAM)
            for q in range(4): z = .14 + q * .30; f.block((x, 1.03, z), (1.04, .30, .018), WHITE, skip=''); f.shelf(x - .50, x + .50, .93, z + .01, ['bottles', 'boxes', 'pills', 'pills'][q], .26, .95, 1)
            f.block((x, 1.05, 1.30), (1.05, .05, .13), GREEN, skip='')
        f.counter(1.0, X1, 2.15, .55, 1.02, 'ShopWhite'); f.till(4.6, 2.1, 1.06); [f.item(1.4 + k * .16, 2.05, 1.06, PILL, k % 8, .12, .05, .16) for k in range(12)]
        f.turned(5.9, .6, 0, [(0, 0), (.17, 0), (.17, .04), (.03, .05), (.03, 1.0), (.10, 1.05), (.10, 1.10), (0, 1.11)], colour=GREY, seg=14)
    elif key == 'Pawn':
        f.counter(.8, 5.4, 1.35, .60, .52); f.block((3.1, 1.35, .565), (4.54, .54, .012), WINE)                       # glass case on a velvet bed
        m.cbox((3.1, 1.06, .79), (4.6, .008, .46), 'Glass'); m.cbox((3.1, 1.35, 1.03), (4.6, .60, .014), 'Glass'); f.block((3.1, 1.635, .79), (4.6, .012, .46), DWOOD)
        for z in (.56, 1.025): m.cbox((3.1, 1.055, z), (4.64, .022, .022), 'Chrome')
        for x in (.80, 2.33, 3.87, 5.40): m.cbox((x, 1.055, .79), (.020, .022, .47), 'Chrome')
        f.block((3.1, 1.48, .80), (4.5, .24, .012), WINE, skip='')
        for k in range(22): f.block((1.0 + k * .20, 1.46, .830), (.09, .10, .05), [CREAM, BLACK, NAVY][k % 3]); f.turned(1.0 + k * .20, 1.44, .855, [(0, 0), (.024, 0), (.024, .010), (0, .012)], colour=[AMBER, WHITE, SAND][k % 3], seg=9)
        for k in range(14): x = 1.05 + k * .32; f.turned(x, 1.25, .58, [(0, 0), (.055, 0), (.05, .02), (.03, .03), (.026, .10), (0, .11)], colour=[WINE, NAVY, BLACK][k % 3], seg=9); f.turned(x, 1.25, .67, [(.030, 0), (.034, .006), (.030, .012)], colour=[AMBER, CREAM, LEMON][k % 3], seg=9)
        f.till(4.7, 1.35, 1.04)
        for k in range(6): f.guitar(1.0 + k * .60, wall - .10, 1.42 + .05 * (k % 2), [RUST, RED, WOOD, BLACK, SAND, TEAL][k])
        for x, z, w, k in ((.95, 0, .60, TV), (1.7, 0, .50, TV), (.95, .47, .46, TV), (2.4, 0, .40, RADIO), (2.4, .2, .36, RADIO)): f.set(x, .55, z, w, w * (.78 if k == TV else .5), w * .7, k, r.normal(0, .08))
        f.rack(5.3, X1 + .5, wall, 1.45, 3, 'boxes', DWOOD, .34); [f.set(5.6 + k * .55, wall - .18, 1.48, .42, .24, .22, [RADIO, VCR, RADIO, CLOCK][k]) for k in range(4)]
        [f.block((3.2 + k * .45, .5, .26), (.34, .34, .52), [RUST, NAVY, WINE][k], rot=r.normal(0, .1)) for k in range(3)]
    elif key == 'Video':
        f.rack(.45, X1 + .4, wall, 1.56, 6, 'tapes', BLACK, .20)
        for x in (1.5, 3.6, 5.7):
            f.block((x, 1.20, .60), (1.6, .10, 1.2), PURPLE)
            for q in range(4): z = .12 + q * .28; f.block((x, 1.08, z), (1.6, .16, .015), BLACK, skip=''); f.shelf(x - .78, x + .78, 1.06, z + .008, 'tapes', .24, .95)
        f.set(6.9, 1.9, 2.05, .62, .48, .5, TV, -.5); f.block((6.9, 2.1, 2.02), (.5, .5, .03), BLACK, skip=''); f.item(1.0, .45, 0, COVER, 1, .60, .03, 1.45, .25); f.item(6.6, .5, 0, COVER, 3, .55, .03, 1.35, -.2)
    elif key == 'Cafe':
        for x in (1.25, 3.0, 4.75): f.table(x, .85); f.chair(x - .52, .85, math.pi / 2 + .1); f.chair(x + .52, .90, -math.pi / 2 - .15); f.turned(x - .08, .80, .731, [(0, 0), (.055, 0), (.075, .012), (0, .013)], colour=WHITE, seg=14); f.turned(x - .08, .80, .742, [(0, 0), (.026, 0), (.036, .06), (.032, .06), (0, .02)], colour=WHITE, seg=12); f.turned(x + .1, .92, .731, [(0, 0), (.03, 0), (.036, .05), (.012, .10), (0, .10)], colour=TEAL, seg=10); f.leaf(Vector((x + .1, .92, .82)), Vector((x + .06, .90, .96)), LEAF, .02); f.leaf(Vector((x + .1, .92, .82)), Vector((x + .15, .95, .94)), GREEN, .02)
        f.counter(1.6, X1 + .2, 2.12, .60, 1.05)
        m.cbox((2.6, 2.05, 1.12), (1.5, .45, .03), 'Chrome'); m.cbox((2.6, 2.05, 1.48), (1.5, .45, .03), 'Chrome'); [f.block((2.6 + s * .73, 2.05, 1.30), (.03, .43, .34), GREY) for s in (-1, 1)]; f.block((2.6, 2.05, 1.30), (1.44, .40, .012), CREAM, skip='')
        for k in range(12): f.turned(2.02 + k % 6 * .23, 1.95, 1.14 + .17 * (k // 6), [(0, 0), (.075, 0), (.085, .045), (.05, .06), (0, .062)], colour=[RUST, SAND, AMBER, WINE, CARD, BLUSH][(k * 5) % 6], seg=12)
        m.cbox((4.5, 2.10, 1.33), (.78, .46, .44), 'Chrome'); f.block((4.5, 1.86, 1.42), (.74, .02, .14), BLACK); [f.turned(4.28 + k * .42, 1.82, 1.27, [(0, 0), (.035, 0), (.035, .05), (0, .051)], colour=BLACK, seg=10) for k in range(2)]; [f.turned(4.2 + k * .12, 2.10, 1.555, [(0, 0), (.03, 0), (.042, .06), (.036, .06), (0, .02)], colour=WHITE, seg=9) for k in range(6)]
        f.till(5.6, 2.05, 1.09)
        [f.pendant(x, .85, 3., 1.85, RUST) for x in (1.25, 3.0, 4.75)]; [f.pendant(x, 2.05, 3., 1.98, BLACK, .13) for x in (2.6, 4.0, 5.4)]
    elif key == 'Florist':
        for q, (y, z) in enumerate(((.62, .0), (1.05, .28), (1.48, .56))):
            if z: f.block((3.35, y, z / 2), (5.4, .44, z), WOOD)
            for k in range(12): f.bouquet(.95 + k * .44 + .1 * (q % 2), y + r.uniform(-.05, .05), z, 1.15, .17)
        for x in (1.2, 3.1, 5.0):                        # hanging baskets
            m.tube([(x, .9, 2.35), (x, .9, 3.0)], .005, 'Rubber', 4); f.turned(x, .9, 2.12, [(0, 0), (.12, .04), (.19, .16), (.17, .16), (0, .10)], colour=DWOOD, seg=12)
            for k in range(44):                          # leaves arch over the rim, then hang
                a, R, c = r.uniform(0, 6.283), r.uniform(.12, .22), [GREEN, LEAF, OLIVE, LEAF][k % 4]; d = Vector((math.cos(a), math.sin(a), 0))
                p0 = Vector((x, .9, 2.25)) + d * .06; p1 = p0 + d * (R - .06) + Vector((0, 0, r.uniform(.02, .12))); p2 = p1 + d * .06 - Vector((0, 0, r.uniform(.06, .30)))
                f.leaf(p0, p1, c, .040); f.leaf(p1, p2, c, .046)
            for k in range(9): a = r.uniform(0, 6.283); f.turned(x + math.cos(a) * .24, .9 + math.sin(a) * .24, 2.28 + r.uniform(-.12, .1), [(0, -.02), (.03, 0), (.025, .025), (0, .02)], colour=[PINK, BLUSH, LILAC][k % 3], seg=6)
        f.counter(5.4, X1 + .3, 2.3, .6, 1.0); f.till(6.2, 2.25, 1.04)


def furnish_mart(m, W, D):
    f = Fit(m, 77); r = f.r
    for x, h in ((1.6, RED), (3.6, BLUE), (10.6, BLUE), (12.8, RED)): f.gondola(x, 1.68, 5.15, header=h)
    m.cbox((7.5, 5.7, .50), (3.2, .7, 1.0), 'ShopWhite'); m.cbox((7.5, 5.68, 1.02), (3.3, .82, .05), 'MetalBlack'); f.block((7.5, 5.342, .55), (3.2, .012, .16), RED, skip='')
    f.till(8.35, 5.62, 1.045); f.block((6.35, 5.62, 1.16), (.42, .30, .24), DGREY); f.block((7.9, 5.45, 1.06), (.10, .16, .04), BLACK)
    for k in range(3):                                   # sweets under the lip of the counter
        z = .22 + k * .22; f.block((7.5, 5.27, z), (3.0, .13, .015), GREY, skip=''); f.shelf(6.02, 8.98, 5.25, z + .008, 'pills', .16, .97)
    for k in range(9): f.item(6.75 + k * .11, 5.45, 1.045, BAG, k % 8, .10, .03, .14, r.normal(0, .1))
    f.block((7.5, 6.80, 1.55), (3.4, .30, .04), GREY, skip=''); f.shelf(5.85, 9.15, 6.75, 1.57, 'pills', .2); f.block((7.5, 6.80, 1.95), (3.4, .30, .04), GREY, skip=''); f.shelf(5.85, 9.15, 6.75, 1.97, 'bottles', .3); f.block((7.5, 6.80, 2.38), (3.4, .32, .10), RED, skip='')
    f.block((5.35, .62, .45), (.60, .34, .90), WINE)     # newspapers by the door, facing the room
    for q in range(3): z = .06 + q * .28; f.block((5.35, .83, z), (.60, .10, .02), DGREY, skip=''); f.item(5.22, .84, z + .012, DEVICE, PAPER, .24, .05, .24); f.item(5.49, .84, z + .012, DEVICE, PAPER, .24, .05, .24)
    f.item(5.35, .62, .90, DEVICE, PAPER, .40, .30, .06)
    f.turned(9.35, .62, 0, [(0, 0), (.15, 0), (.16, .55), (.15, .55), (.13, .08), (0, .08)], colour=DGREY, seg=16)
    for a, b, c in ((-.04, .03, NAVY), (.03, -.05, WINE), (.05, .05, BLACK)):                                        # umbrella stand
        f.turned(9.35 + a * 1.4, .62 + b, .16, [(0, 0), (.014, .02), (.034, .50), (.012, .56), (.008, .72), (0, .721)], colour=c, seg=9); m.tube([(9.35 + a * 1.4, .62 + b, .84), (9.35 + a * 1.4, .62 + b, .92), (9.37 + a * 1.4, .62 + b, .955), (9.40 + a * 1.4, .62 + b, .94), (9.405 + a * 1.4, .62 + b, .90)], .009, 'Handle', 7)
    for s in (-1, 1): p = [(9.0, 2.6 + s * .16, 0), (9.36, 2.6 + s * .16, 0), (9.30, 2.6, .62), (9.06, 2.6, .62)]; m.poly(p if s < 0 else p[::-1], 'Goods', [plain(LEMON)] * 4)
    m.cbox((7.5, 1.1, .008), (1.9, 1.3, .014), 'Rubber')
    for x in (3.1, 11.9): f.block((x, 1.0, 2.55), (1.5, .03, .34), BLUE, skip=''); [m.tube([(x + s * .65, 1.0, 2.7), (x + s * .65, 1.0, 3.1)], .004, 'Rubber', 4) for s in (-1, 1)]
