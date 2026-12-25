"""Procedural textures for Hanging Woman. Run: python Blender/scripts/textures.py
Albedo maps carry smoothness in alpha unless the map needs alpha for cut-outs."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'Art', 'Textures')
FONTS = os.path.join(ROOT, 'Blender', 'fonts')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def noise(n, beta=1.8, seed=0, h=None, lo=0, aniso=(1, 1)):
    """Tileable 1/f noise in 0..1. aniso=(big, small) stretches it into vertical streaks."""
    h = h or n
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h * aniso[0]
    fx = np.fft.fftfreq(n)[None, :] * n * aniso[1]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    amp = f ** (-beta)
    amp[f < lo] = 0
    amp[0, 0] = 0
    x = np.fft.ifft2(np.fft.fft2(r.standard_normal((h, n))) * amp).real
    a, b = np.percentile(x, [0.5, 99.5])
    return np.clip((x - a) / (b - a), 0, 1)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if t.ndim == 2 and (a.ndim in (1, 3) or b.ndim in (1, 3)):
        t = t[..., None]
    return a + (b - a) * t


def save(name, rgb, alpha=None):
    rgb = np.clip(rgb, 0, 1)
    if alpha is not None:
        rgb = np.dstack([rgb, np.clip(alpha, 0, 1)])
    Image.fromarray((rgb * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name + '.png'), optimize=True)


def save_normal(name, height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])        # OpenGL/Unity convention (+Y up)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name + '_N.png'), optimize=True)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + '.ttf'), size)


# ------------------------------------------------------------------ surfaces
def brick(name, palette, mortar, seed):
    N, cols, rows = 1024, 9, 26
    y, x = np.mgrid[0:N, 0:N] / N
    warp = (noise(N, 1.6, seed) - .5) * .004
    v = (y + warp) * rows
    r = np.floor(v).astype(int)
    u = (x + warp) * cols + (r % 2) * .5
    c = np.floor(u).astype(int) % cols
    fu, fv = u % 1, v % 1
    du = np.minimum(fu, 1 - fu) / cols * N
    dv = np.minimum(fv, 1 - fv) / rows * N
    rough = noise(N, 1.0, seed + 1)
    d = np.minimum(du, dv) + (rough - .5) * 5
    m = ss(2.5, 6.5, d)
    rr = np.random.default_rng(seed)
    tone = rr.random((rows, cols))
    pick = rr.integers(0, len(palette), (rows, cols))
    pal = np.array(palette)
    col = pal[pick[r % rows, c]] * (.75 + .45 * tone[r % rows, c])[..., None]
    col *= (.72 + .5 * noise(N, .9, seed + 2))[..., None]
    col = lerp(np.array(mortar) * (.7 + .6 * rough)[..., None], col, m)
    grime = ss(.45, .85, noise(N, 1.7, seed + 3, aniso=(3, .6)))
    col *= (1 - .55 * grime)[..., None]
    height = m * (.75 + .25 * tone[r % rows, c]) + rough * .18
    save(name, col, .30 + .35 * grime + .12 * rough * m)
    save_normal(name, height, 3.2)


def concrete(name, base, seed, streak=.5, smooth=.35):
    N = 1024
    a, b, c = noise(N, 1.5, seed), noise(N, .7, seed + 1), noise(N, 1.6, seed + 2, aniso=(4, .5))
    col = np.array(base) * (.65 + .5 * a + .2 * (b - .5))[..., None]
    col *= (1 - streak * ss(.5, .9, c))[..., None]
    pits = ss(.80, .9, noise(N, .55, seed + 4))
    col *= (1 - .4 * pits)[..., None]
    crack = 1 - ss(0, .012, np.abs(noise(N, 1.75, seed + 5) - .5))
    crack *= ss(.45, .6, noise(N, 2, seed + 6))
    col *= (1 - .6 * crack)[..., None]
    save(name, col, smooth + .3 * ss(.5, .9, c) + .1 * a)
    save_normal(name, a * .5 + b * .15 - pits * .25 - crack * .5, 2.4)


def ground(name, base, seed, joints=0, aggregate=.2, puddle=(.55, .72), cracks=1.0):
    """Wet ground: alpha = smoothness, near-1 where water pools."""
    N = 1024
    y, x = np.mgrid[0:N, 0:N] / N
    a, b, fine = noise(N, 1.6, seed), noise(N, 1.0, seed + 1), noise(N, .15, seed + 2)
    col = np.array(base) * (.6 + .5 * a + aggregate * 1.6 * (fine - .5) + .25 * (b - .5))[..., None]
    h = a * .35 + b * .1 + fine * aggregate * .55
    if joints:
        e = np.minimum(np.minimum((x * joints) % 1, 1 - (x * joints) % 1),
                       np.minimum((y * joints) % 1, 1 - (y * joints) % 1)) / joints * N
        j = 1 - ss(1.5, 6, e + (b - .5) * 3)
        col *= (1 - .65 * j)[..., None]
        h -= j * .5
        rr = np.random.default_rng(seed).random((joints, joints))
        tint = rr[(y * joints).astype(int) % joints, (x * joints).astype(int) % joints]
        col *= (.85 + .3 * tint)[..., None]
        for _ in range(26):                              # old chewing gum
            cx, cy, rad = rng.random(), rng.random(), rng.uniform(4, 10)
            dd = np.hypot((x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5) * N
            col *= (1 - .4 * (1 - ss(rad * .6, rad, dd)))[..., None]
    crack = (1 - ss(0, .009, np.abs(noise(N, 1.8, seed + 5) - .5))) * ss(.4, .6, noise(N, 2, seed + 6)) * cracks
    col *= (1 - .6 * crack)[..., None]
    h -= crack * .35
    p = ss(puddle[0], puddle[1], noise(N, 2.1, seed + 9) + (.5 - a) * .25)
    col *= (1 - .45 * p)[..., None]
    h = lerp(h, np.full_like(h, .12), p)
    save(name, col, lerp(.52 + .2 * b, np.full_like(b, .965), p))
    save_normal(name, h, 2.6)


def metal(name, base, seed, rust=.5, smooth=.45):
    N = 1024
    a, b = noise(N, 1.5, seed), noise(N, .8, seed + 1)
    run = noise(N, 1.5, seed + 2, aniso=(6, .35))
    col = np.array(base) * (.8 + .3 * a)[..., None]
    r = ss(1 - rust * .62, 1 - rust * .62 + .12, a * .6 + run * .45 + (b - .5) * .25)
    col = lerp(col, np.array([.23, .095, .04]) * (.5 + .9 * b)[..., None], r)
    scr = ss(.86, .93, noise(N, .8, seed + 3, aniso=(.3, 5)))
    col = lerp(col, np.array([.4, .4, .42]), scr * (1 - r) * .5)
    save(name, col, lerp(smooth + .2 * run, .18 + .15 * b, r))
    save_normal(name, a * .15 - r * .12 + b * r * .3 - scr * .1, 2)


def wood(name, base, seed, planks=8):
    N = 1024
    y, x = np.mgrid[0:N, 0:N] / N
    g = noise(N, 1.3, seed, aniso=(5, .35))
    p = (x * planks).astype(int) % planks
    t = np.random.default_rng(seed).random(planks)[p]
    e = np.minimum((x * planks) % 1, 1 - (x * planks) % 1) / planks * N
    j = 1 - ss(1, 5, e)
    col = np.array(base) * ((.55 + .55 * g) * (.75 + .5 * t) * (1 - .7 * j))[..., None]
    save(name, col, .25 + .3 * g)
    save_normal(name, g * .4 - j * .6, 2)


def rope(name):
    W, H = 256, 512                                      # u round the rope, v along it
    v, u = np.mgrid[0:H, 0:W]
    u, v = u / W, v / H
    s = (u * 3 + v * 3) % 1                              # three-strand twist
    strand = np.sin(np.pi * s)
    fib = noise(W, .6, 3, h=H)
    yarn = .5 + .5 * np.sin(2 * np.pi * ((u * 3 - v * 14) + strand * .3))
    h = strand ** .6 + yarn * .12 + fib * .15
    col = np.array([.36, .27, .165]) * (.25 + .75 * strand ** .7 * (.75 + .25 * yarn) + .3 * (fib - .5))[..., None]
    save(name, col, .25 + .15 * strand)
    save_normal(name, h, 5)


def cloth():
    """Wool coat, glove leather and umbrella nylon: near-white so the material tint sets the colour."""
    N = 512
    y, x = np.mgrid[0:N, 0:N] / N
    n, f = noise(N, 1.4, 140), noise(N, .5, 141)
    tw = .5 + .5 * np.sin(2 * np.pi * ((x + y) * 36))     # twill diagonal
    th = .5 + .5 * np.sin(2 * np.pi * (x - y) * 72)
    h = tw * .6 + th * .25 + f * .35
    save('T_Cloth', np.repeat((.09 + .075 * h + .05 * (n - .5))[..., None], 3, 2) * np.array([1, 1, 1.03]), .16 + .14 * n)
    save_normal('T_Cloth', h, 1.5)
    from scipy.spatial import cKDTree
    r = np.random.default_rng(142)
    p = r.random((5200, 2)); q = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    d, _ = cKDTree(q).query(np.stack([x + (n - .5) * .02, y], -1).reshape(-1, 2), k=2)
    cell = ss(0, .0062, (d[:, 1] - d[:, 0]).reshape(N, N))  # pebble grain
    crease = 1 - ss(0, .02, np.abs(noise(N, 1.7, 143) - .5))
    save('T_Leather', np.repeat((.115 * (.55 + .45 * cell) * (.8 + .4 * n) * (1 - .3 * crease))[..., None], 3, 2), .15 + .13 * cell * (1 - .5 * crease))
    save_normal('T_Leather', cell * .22 - crease * .5 + f * .08, 1.5)
    g = ((x * 24) % 1 < .07) | ((y * 24) % 1 < .07)       # ripstop grid
    fold = noise(N, 1.9, 144, aniso=(.5, 2.))
    save('T_Nylon', np.repeat((.022 * (.8 + .5 * n) + .006 * g)[..., None], 3, 2), .56 + .22 * n)
    save_normal('T_Nylon', fold * .9 + g * .06, 2.)


def rooms():
    """Shop floor lino and ceiling tiles."""
    N = 1024
    y, x = np.mgrid[0:N, 0:N] / N
    a, b = noise(N, 1.4, 150), noise(N, .5, 151)
    k = 6
    ck = ((x * k).astype(int) + (y * k).astype(int)) % 2
    e = np.minimum(np.minimum((x * k) % 1, 1 - (x * k) % 1), np.minimum((y * k) % 1, 1 - (y * k) % 1)) / k * N
    j = 1 - ss(.8, 2.2, e)
    col = lerp(np.array([.34, .335, .30]), np.array([.17, .185, .18]), ck.astype(float)) * (.72 + .36 * a + .22 * (b - .5) * 2)[..., None]
    scuff = ss(.80, .92, noise(N, 1.0, 152, aniso=(.4, 3)))
    col = lerp(col, np.array([.07, .065, .06]), scuff * .45) * (1 - .6 * j)[..., None]
    save('T_Lino', col, .70 + .16 * a - .35 * scuff - .3 * j)
    save_normal('T_Lino', a * .2 - j * .3, 1.2)
    k = 2
    e = np.minimum(np.minimum((x * k) % 1, 1 - (x * k) % 1), np.minimum((y * k) % 1, 1 - (y * k) % 1)) / k * N
    j = 1 - ss(5, 8, e)
    pits = ss(.72, .84, noise(N, .35, 153))
    stain = ss(.70, .92, noise(N, 1.9, 154))
    col = np.array([.50, .50, .475]) * (.9 + .15 * (a - .5) - .35 * pits)[..., None]
    col = lerp(col, np.array([.30, .215, .12]), stain * .55)
    save('T_CeilingTile', lerp(col, np.array([.58, .58, .57]), j), .2 + 0 * a)
    save_normal('T_CeilingTile', j * .6 - pits * .3, 2)


def plate():
    im = Image.new('RGB', (512, 166), (216, 208, 178))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 503, 157), 16, outline=(28, 40, 88), width=5)
    ctext(d, (256, 92), '7KR 419', font('Oswald-SemiBold', 104), (26, 36, 80))
    ctext(d, (256, 27), 'MERCER', font('Oswald-SemiBold', 24), (150, 32, 28))
    a = np.asarray(im, float) / 255
    n = np.asarray(Image.fromarray((noise(512, 1.5, 160) * 255).astype(np.uint8)).crop((0, 0, 512, 166)), float) / 255
    save('T_Plate', a * (.42 + .5 * n)[..., None])


# ------------------------------------------------------------------ woman
def dress():
    """u wraps the body, v=1 at the neckline and 0 at the hem; alpha = tears."""
    N = 1024
    v, u = np.mgrid[0:N, 0:N] / N
    v = 1 - v
    a, b, folds = noise(N, 1.6, 40), noise(N, .8, 41), noise(N, 1.5, 42, aniso=(4, .35))
    weave = .5 + .25 * np.sin(u * 2 * np.pi * 220) + .25 * np.sin(v * 2 * np.pi * 220)
    col = np.array([.66, .645, .60]) * (.62 + .35 * folds + .12 * (b - .5) + .06 * weave)[..., None]
    dirt = ss(.42, .95, (1 - v) * .85 + (a - .5) * .7)
    col = lerp(col, np.array([.17, .135, .10]) * (.6 + .8 * b)[..., None], dirt * .82)
    drip = noise(N, 1.5, 44, aniso=(7, .4))
    front = .5 + .5 * np.cos(2 * np.pi * u)              # it ran down her chest from the rope
    front = front ** 3
    neck = ss(.98, 1.12, v + (drip - .5) * (.10 + .60 * front) + .10 * front)
    col = lerp(col, np.array([.19, .018, .014]) * (.5 + .7 * b)[..., None], neck * .85)
    hem = ss(.80, 1.05, (1 - v) * .82 + drip * .42)
    col = lerp(col, np.array([.15, .012, .010]) * (.5 + .7 * b)[..., None], hem * .75)
    rag = noise(N, 1.25, 45, aniso=(3, .5))
    alpha = np.ones((N, N))
    big = noise(N, 1.9, 49, aniso=(6, .5), lo=2)
    alpha[v < .02 + .15 * rag + .12 * ss(.5, .9, big)] = 0   # shredded hem
    slits = np.abs(noise(N, 1.6, 46, aniso=(4, .25)) - .5)
    alpha[(slits < .028) & (v < .5 * noise(N, 2, 47) + .12)] = 0
    holes = noise(N, 1.45, 48, lo=5, aniso=(2.4, .55))   # torn along the weave
    thread = np.sin(v * 2 * np.pi * 95 + 6 * b) > .80    # a few threads still hold
    alpha[(holes > .915) & (v < .82) & ~(thread & (holes < .96))] = 0
    edge = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))) / 255
    col *= (.45 + .55 * ss(.5, .98, edge))[..., None]
    save('T_Dress', col, np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))) / 255)
    save_normal('T_Dress', folds * .9 + a * .3 + weave * .02, 3.5)


def hair():
    """Strand card; root at the top (v=1), ragged wet tips at v=0."""
    W, H = 512, 1024
    col, alpha = np.zeros((H, W, 3)), np.zeros((H, W))
    hgt = np.zeros((H, W))
    r = np.random.default_rng(11)
    t = np.linspace(0, 1, H)
    X = np.arange(W)[None, :]
    for i in range(210):
        x0 = r.uniform(.04, .96)
        spread = (x0 - .5) * r.uniform(-.35, .05)        # wet hair clumps toward the tip
        path = (x0 + spread * t ** 1.5 + .012 * np.sin(t * r.uniform(4, 12) + r.uniform(0, 6))) * W
        end = r.uniform(.60, 1.0) if r.random() < .75 else r.uniform(.3, .6)
        w = r.uniform(1.3, 3.8) * np.clip((end - t) / .22, 0, 1) ** .7
        d = np.abs(X - path[:, None])
        m = np.clip(w[:, None] - d + .5, 0, 1) * (t < end)[:, None]
        tone = r.uniform(.35, 1)
        hh = np.clip(1 - d / (w[:, None] + 1e-3), 0, 1)
        up = m > alpha * .7
        col = np.where(up[..., None], np.array([.020, .017, .018]) * (tone * (.5 + .9 * hh))[..., None] * 1.6, col)
        hgt = np.where(up, hh * tone, hgt)
        alpha = np.maximum(alpha, m)
    root = ss(.10, .0, np.broadcast_to(t[:, None], (H, W)))
    alpha = np.maximum(alpha, ss(.03, .06, np.minimum(np.arange(W) / W, 1 - np.arange(W) / W))[None, :] * root)
    save('T_Hair', col + .006, alpha)
    save_normal('T_Hair', hgt, 2.2)


def skin():
    N = 1024
    a, b = noise(N, 1.6, 60), noise(N, .8, 61)
    col = np.array([.50, .51, .49]) * (.72 + .36 * a + .08 * (b - .5))[..., None]
    blot = ss(.55, .9, noise(N, 1.5, 62))
    col = lerp(col, np.array([.27, .24, .31]), blot * .55)
    vein = 1 - ss(0, .018, np.abs(noise(N, 1.65, 63) - .5))
    col = lerp(col, np.array([.17, .19, .28]), vein * .38)
    dirt = ss(.6, .95, noise(N, 1.2, 64))
    col = lerp(col, np.array([.12, .09, .07]), dirt * .55)
    save('T_Skin', col, .42 + .25 * a)
    save_normal('T_Skin', a * .2 + b * .12 + vein * .06, 1.6)


def face():
    """Front-projected head map (square = 0.26 m). Eyes at v=.50, mouth at v=.27."""
    N = 1024
    skin_img = np.asarray(Image.open(os.path.join(OUT, 'T_Skin.png')))[..., :3] / 255.
    v, u = np.mgrid[0:N, 0:N] / N
    v = 1 - v
    n = noise(N, 1.4, 70)
    col = skin_img.copy()
    def blob(cx, cy, rx, ry, soft):
        return 1 - ss(1 - soft, 1 + soft, np.hypot((u - cx) / rx, (v - cy) / ry) + (n - .5) * .35)
    for s in (-1, 1):
        cx = .5 + s * .125
        col = lerp(col, np.array([.10, .055, .065]), blob(cx, .505, .125, .115, .6) * .85)
        col = lerp(col, np.array([.012, .006, .008]), blob(cx, .512, .080, .062, .45) * .97)
        eye = blob(cx, .510, .040, .019, .35)            # clouded, no pupil
        col = lerp(col, np.array([.30, .29, .27]) * (.55 + .6 * n)[..., None], eye * .8)
        run = ss(.50, .72, noise(N, 1.3, 75 + s, aniso=(9, .3))) * (1 - ss(.012, .045, np.abs(u - cx)))
        run *= (1 - ss(.46, .50, v)) * ss(.16, .42, v)
        col = lerp(col, np.array([.035, .012, .014]), run * .85)
    cheek = blob(.5, .30, .20, .16, .8)
    col = lerp(col, col * np.array([.62, .60, .66]), cheek)
    lips = blob(.497, .265, .074, .088, .45)             # slack, open mouth
    col = lerp(col, np.array([.085, .040, .052]), lips * .9)
    m = blob(.497, .258, .050, .066, .3)
    col = lerp(col, np.array([.006, .003, .004]), m)
    teeth = ss(.022, .008, np.abs(v - .312)) * ss(.040, .028, np.abs(u - .497)) * ss(.06, .2, np.minimum((u * 78) % 1, 1 - (u * 78) % 1))
    col = lerp(col, np.array([.17, .15, .10]), teeth * m * .8)
    spill = ss(.50, .75, noise(N, 1.3, 78, aniso=(8, .3))) * (1 - ss(.02, .07, np.abs(u - .49))) * (1 - ss(.20, .25, v))
    col = lerp(col, np.array([.075, .007, .007]), spill * .85)
    line = ss(.79, .87, v + (noise(N, 1.2, 79, aniso=(6, .4)) - .5) * .10)          # hairline
    col = lerp(col, np.array([.03, .026, .028]), line * .85)
    save('T_Face', col, .36 + .2 * n + .18 * blob(.5, .51, .22, .06, .5))


def blood():
    """One dragged-foot streak; v runs along the drag."""
    W, H = 256, 1024
    v, u = np.mgrid[0:H, 0:W]
    u, v = u / W, v / H
    n1, n2 = noise(W, 1.4, 80, h=H, aniso=(4, .5)), noise(W, 1.1, 81, h=H)
    long = noise(W, 1.3, 82, h=H, aniso=(9, .12))
    c = .5 + .05 * np.sin(v * 2 * np.pi * 2)
    prof = 1 - ss(.18, .44, np.abs(u - c) + (n1 - .5) * .22)
    dens = prof * (.35 + .75 * long) * (.72 + .5 * n2)
    a = ss(.20, .62, dens)
    spl = ss(.93, .97, noise(W, .7, 83, h=H)) * (np.abs(u - .5) < .46)
    a = np.maximum(a * .95, spl * .7)
    col = lerp(np.array([.21, .014, .012]), np.array([.055, .003, .004]), ss(.35, .9, dens))
    save('T_Blood', col, a)


def bag():
    N = 512
    a = noise(N, 1.35, 90)
    f = 1 - np.abs(noise(N, 1.5, 91) - .5) * 2
    save('T_Bag', np.array([.022, .022, .026]) * (.6 + .9 * a)[..., None], .62 + .25 * a)
    save_normal('T_Bag', f ** 3 * .8 + a * .3, 5)


def cardboard():
    N = 512
    y, x = np.mgrid[0:N, 0:N] / N
    a = noise(N, 1.6, 95)
    col = np.array([.33, .235, .14]) * (.55 + .5 * a + .04 * np.sin(x * 2 * np.pi * 90))[..., None]
    col *= (1 - .5 * ss(.5, .9, noise(N, 1.7, 96)))[..., None]
    save('T_Cardboard', col, .2 + .25 * a)


def ripples():
    """16 looping normal-map frames of raindrop rings (used as Lit's detail normal)."""
    N, F = 256, 16
    y, x = np.mgrid[0:N, 0:N] / N
    r = np.random.default_rng(5)
    drops = [(r.random(), r.random(), r.random(), r.uniform(.06, .13)) for _ in range(34)]
    for f in range(F):
        h = np.zeros((N, N))
        for cx, cy, ph, rad in drops:
            t = (f / F + ph) % 1
            d = np.hypot((x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5)
            k = d - t * rad
            h += np.sin(k * 2 * np.pi / .017) * np.exp(-(k / .012) ** 2) * (1 - t) ** 1.5 * ss(0, .1, np.array(t))
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 1.1
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 1.1
        n = np.dstack([-dx, dy, np.ones_like(h)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, f'T_Ripple_{f:02d}.png'), optimize=True)


# ------------------------------------------------------------------ shops
SIGNS = [
    # key, text, font, size, fg, bg, sub
    ('Laundry', 'MOONLIGHT', 'Righteous', 150, (150, 225, 255), (8, 18, 30), 'COIN LAUNDRY'),
    ('Noodle', 'GOLDEN NOODLE', 'Righteous', 130, (255, 190, 70), (50, 6, 4), 'HOT SOUP  ·  HAND PULLED'),
    ('Repair', 'PIXEL REPAIR', 'BebasNeue', 190, (90, 255, 190), (6, 18, 16), 'PHONES · SCREENS · CASH'),
    ('Books', 'Ink & Paper', 'Pacifico', 135, (255, 226, 170), (20, 28, 18), 'USED BOOKS'),
    ('Pharmacy', 'CORNER PHARMACY', 'Oswald-SemiBold', 118, (235, 255, 240), (4, 62, 34), 'PRESCRIPTIONS'),
    ('Pawn', 'LUCKY 8 PAWN', 'BebasNeue', 190, (255, 90, 70), (24, 14, 4), 'WE BUY ANYTHING'),
    ('Video', 'LATE NITE VIDEO', 'BebasNeue', 180, (255, 95, 215), (18, 6, 34), 'BE KIND · REWIND'),
    ('Cafe', 'Vesper Cafe', 'Pacifico', 130, (255, 205, 150), (34, 16, 10), 'COFFEE & PIE'),
    ('Florist', 'Wild Lily Florist', 'Pacifico', 110, (255, 210, 225), (18, 40, 30), 'FUNERALS · WEDDINGS'),
    ('Mart', 'MERCER MART', 'Oswald-SemiBold', 140, (255, 255, 255), (10, 70, 150), 'OPEN 24 HOURS'),
]


def ctext(d, xy, s, f, fill):
    d.text(xy, s, font=f, fill=fill, anchor='mm')


def signs():
    for key, text, fn, size, fg, bg, sub in SIGNS:
        im = Image.new('RGB', (1024, 256), bg)
        d = ImageDraw.Draw(im)
        d.rectangle((10, 10, 1013, 245), outline=tuple(int(c * .55) for c in fg), width=5)
        while font(fn, size).getlength(text) > 930:
            size -= 4
        glow = Image.new('RGB', im.size)
        ctext(ImageDraw.Draw(glow), (512, 104), text, font(fn, size), fg)
        im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(glow.filter(ImageFilter.GaussianBlur(16)), int) // 2, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        ctext(d, (512, 104), text, font(fn, size), fg)
        ctext(d, (512, 212), sub, font('Oswald-SemiBold', 38), tuple(int(c * .8) for c in fg))
        im.save(os.path.join(OUT, f'T_Sign_{key}.png'), optimize=True)
    for key, text, fn, col in [('Open', 'OPEN', 'Monoton', (255, 60, 70)), ('Hotel', 'HOTEL', 'Monoton', (255, 60, 50)),
                               ('Bar', 'BAR', 'Monoton', (70, 170, 255))]:
        vert = key == 'Hotel'
        im = Image.new('RGB', (256, 1024) if vert else (512, 256))
        d = ImageDraw.Draw(im)
        if vert:
            for i, ch in enumerate(text):
                ctext(d, (128, 112 + i * 200), ch, font(fn, 190), col)
        else:
            ctext(d, (256, 128), text, font(fn, 150 if key == 'Open' else 190), col)
        g = np.asarray(im.filter(ImageFilter.GaussianBlur(12)), int)
        core = np.asarray(im, int)
        Image.fromarray(np.clip(core + g, 0, 255).astype(np.uint8)).save(os.path.join(OUT, f'T_Neon_{key}.png'), optimize=True)


def goods():
    """Atlas of 8 x 8 product faces for everything standing on shelves; shops.py picks cells by row and column."""
    C = 512
    sheet = Image.new('RGB', (2048, 2048), (30, 30, 30))
    r = np.random.default_rng(300)
    PAL = [(196, 52, 40), (232, 160, 40), (52, 120, 176), (60, 140, 84), (238, 226, 196), (122, 58, 130), (222, 104, 52), (40, 58, 96), (212, 196, 90), (170, 210, 214), (142, 30, 52), (92, 70, 52)]
    WORDS = ['OATIES', 'SUDZ', 'KRISPS', 'GLO', 'TIDY', 'POP!', 'ZEST', 'MOON', 'BRITE', 'HARBOR', 'DUSK', 'NIPPY', 'GOLDIE', 'MELLO', 'ROOST', 'FIZZ', 'TANGO', 'PLUM', 'HUSH', 'NORTH']
    F = ['BebasNeue', 'Righteous', 'Oswald-SemiBold', 'Pacifico']
    def fit(d, xy, t, f, wmax, size, fill):
        while font(f, size).getlength(t) > wmax: size -= 4
        ctext(d, xy, t, font(f, size), fill)
    def lum(c): return .3 * c[0] + .59 * c[1] + .11 * c[2]
    def pair():
        a = PAL[r.integers(len(PAL))]
        while True:
            c = PAL[r.integers(len(PAL))]
            if abs(lum(a) - lum(c)) > 70: return a, c
    def cell(row, col, im):
        a = np.asarray(im.resize((256, 256), Image.LANCZOS), float) / 255
        y, x = np.mgrid[0:256, 0:256] / 255
        e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
        if row < 7:
            a = a * (.80 + .20 * ss(0, .05, e))[..., None] * (1.04 - .16 * y)[..., None]
        sheet.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (col * 256, row * 256))
    k = 0
    for col in range(8):
        # 0: cartons
        a, c = pair(); im = Image.new('RGB', (C, C), a); d = ImageDraw.Draw(im)
        if col % 3 == 0: d.ellipse((60, 190, 452, 600), fill=c)
        elif col % 3 == 1: d.polygon([(0, 300), (512, 180), (512, 512), (0, 512)], fill=c)
        else: d.rectangle((0, 210, 512, 400), fill=c)
        for _ in range(9):
            x, y, q = r.integers(120, 390), r.integers(300, 470), r.integers(14, 34); d.ellipse((x - q, y - q, x + q, y + q), fill=tuple(int(v * .8 + 40) for v in PAL[(col * 5 + 3) % 12]))
        d.rectangle((40, 40, 472, 170), fill=c); fit(d, (256, 108), WORDS[k % 20], F[col % 3], 400, 150, a); k += 1
        ctext(d, (256, 486), 'NET WT 14 OZ', font('Oswald-SemiBold', 26), c if col % 3 else a); cell(0, col, im)
        # 1: cans
        a, c = pair(); im = Image.new('RGB', (C, C), a); d = ImageDraw.Draw(im)
        d.rectangle((0, 180, 512, 350), fill=c)
        for x in (128, 384): fit(d, (x, 262), WORDS[k % 20], F[(col + 1) % 3], 220, 110, a); d.ellipse((x - 46, 366, x + 46, 440), fill=c)
        k += 1
        for y0, y1 in ((0, 34), (478, 512)): d.rectangle((0, y0, 512, y1), fill=(176, 178, 182)); d.line((0, y1 if y0 == 0 else y0, 512, y1 if y0 == 0 else y0), fill=(90, 92, 96), width=5)
        cell(1, col, im)
        # 2: bottles: cap at the top, label round the belly
        glass = [(26, 60, 34), (88, 44, 16), (168, 40, 30), (210, 150, 40), (120, 160, 180), (30, 30, 34), (190, 90, 120), (90, 130, 50)][col]
        a, c = pair(); im = Image.new('RGB', (C, C), glass); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 512, 60), fill=c); d.rectangle((0, 236, 512, 440), fill=(234, 226, 204)); d.rectangle((0, 236, 512, 256), fill=a); d.rectangle((0, 420, 512, 440), fill=a)
        for x in (128, 384): fit(d, (x, 336), WORDS[k % 20], F[(col + 2) % 4], 220, 100, tuple(int(v * .7) for v in a) if lum(a) > 120 else a)
        k += 1; cell(2, col, im)
        # 3: snack bags
        a, c = pair(); im = Image.new('RGB', (C, C), a); d = ImageDraw.Draw(im)
        d.polygon([(0, 260), (170, 200), (340, 290), (512, 220), (512, 512), (0, 512)], fill=c)
        for _ in range(7):
            x, y = r.integers(90, 420), r.integers(330, 460); d.ellipse((x - 52, y - 30, x + 52, y + 30), fill=(226, 172, 70), outline=(170, 110, 40), width=5)
        for x in range(0, 512, 16): d.rectangle((x, 0, x + 7, 34), fill=(200, 200, 204)); d.rectangle((x, 478, x + 7, 512), fill=(200, 200, 204))
        fit(d, (256, 130), WORDS[k % 20], F[(col * 3) % 3 if col % 2 else 1], 420, 170, (246, 240, 224) if lum(a) < 130 else (40, 24, 20)); k += 1; cell(3, col, im)
        # 4: tape boxes and book covers
        a = [(14, 16, 30), (70, 14, 18), (18, 44, 44), (40, 24, 60), (120, 92, 50), (24, 50, 34), (110, 36, 30), (196, 180, 150)][col]
        c = [(230, 80, 50), (240, 214, 120), (130, 230, 210), (240, 120, 200), (30, 20, 14), (214, 200, 150), (238, 222, 190), (90, 30, 26)][col]
        im = Image.new('RGB', (C, C), a); d = ImageDraw.Draw(im)
        if col < 4:
            for y in range(180, 512, 4): d.line((0, y, 512, y), fill=tuple(int(a[q] + (c[q] - a[q]) * (y - 180) / 332 * .6) for q in range(3)))
            d.ellipse((150, 200, 362, 412), fill=c); d.polygon([(190, 512), (230, 250), (282, 250), (322, 512)], fill=tuple(int(v * .4) for v in a)); d.ellipse((226, 200, 286, 268), fill=tuple(int(v * .4) for v in a))
        else:
            d.rectangle((40, 40, 472, 472), outline=c, width=8); d.ellipse((186, 230, 326, 370), outline=c, width=10); d.line((256, 200, 256, 400), fill=c, width=8)
        t = ['NIGHT TIDE', 'THE CELLAR', 'LOW ORBIT', 'NEON HEART', 'SALT ROADS', 'WILD GARDENS', 'THE LODGER', 'TALL SHIPS'][col]
        fit(d, (256, 110), t, 'BebasNeue' if col < 4 else 'SpecialElite', 400, 130, c); cell(4, col, im)
        # 5: medicine
        a = [(40, 120, 190), (200, 60, 60), (60, 150, 100), (230, 140, 40), (120, 80, 160), (30, 80, 120), (210, 80, 130), (70, 160, 170)][col]
        im = Image.new('RGB', (C, C), (232, 234, 232)); d = ImageDraw.Draw(im)
        if col % 2: d.rectangle((0, 330, 512, 512), fill=a)
        else: d.polygon([(330, 0), (512, 0), (512, 512), (190, 512)], fill=a)
        fit(d, (172, 130), ['ACHELESS', 'COLDEX', 'TUMEASE', 'VITA-C', 'SLEEPWEL', 'DERMOL', 'COUGHNIL', 'EYEBRITE'][col], 'Oswald-SemiBold', 290, 110, a); ctext(d, (150, 250), '24 TABLETS', font('Inter-SemiBold', 34), (70, 76, 84))
        d.rectangle((60, 380, 100, 460), fill=(255, 255, 255)); d.rectangle((40, 400, 120, 440), fill=(255, 255, 255)); cell(5, col, im)
    dark, steel = (26, 27, 30), (150, 152, 156)
    def dev(col, fn):
        im = Image.new('RGB', (C, C), dark); fn(ImageDraw.Draw(im)); cell(6, col, im)
    def tv(d):
        for y in range(0, 512, 6): d.line((0, y, 512, y), fill=(30 + y // 14, 52 + y // 12, 58 + y // 11), width=5)
        d.polygon([(30, 20), (230, 20), (90, 300), (30, 300)], fill=(74, 96, 100))
    def radio(d):
        d.rectangle((0, 0, 512, 512), fill=(96, 62, 36)); d.ellipse((30, 130, 250, 350), fill=(40, 34, 30))
        for q in range(8): d.ellipse((38 + q * 13, 138 + q * 13, 242 - q * 13, 342 - q * 13), outline=(80, 70, 60), width=4)
        d.rectangle((290, 130, 480, 210), fill=(226, 206, 150)); d.line((370, 130, 370, 210), fill=(190, 40, 30), width=6)
        for x in (330, 440): d.ellipse((x - 34, 260, x + 34, 328), fill=(200, 196, 186), outline=(70, 60, 50), width=6)
    def washer(d):
        d.rectangle((0, 0, 512, 512), fill=(196, 202, 206)); d.rectangle((20, 80, 200, 430), fill=(60, 74, 88)); d.ellipse((330, 130, 480, 380), fill=(230, 232, 234), outline=(110, 116, 122), width=12); d.line((405, 160, 405, 250), fill=(60, 64, 70), width=14)
        for x in (240, 290): d.rectangle((x - 16, 200, x + 16, 300), fill=(180, 60, 50) if x == 240 else (60, 140, 90))
    def till(d):
        d.rectangle((0, 0, 512, 512), fill=(52, 54, 58)); d.rectangle((40, 40, 472, 140), fill=(10, 40, 24)); ctext(d, (330, 90), '0.00', font('Inter-SemiBold', 78), (90, 240, 140))
        for y in range(4):
            for x in range(6): d.rounded_rectangle((44 + x * 72, 176 + y * 78, 102 + x * 72, 236 + y * 78), 8, fill=(196, 60, 50) if x == 5 else (206, 206, 200))
    def clock(d):
        d.rectangle((0, 0, 512, 512), fill=(60, 40, 26)); d.ellipse((26, 26, 486, 486), fill=(232, 226, 208), outline=(130, 96, 50), width=18)
        for h in range(12): d.line((256 + 190 * math.sin(h * math.pi / 6), 256 - 190 * math.cos(h * math.pi / 6), 256 + 165 * math.sin(h * math.pi / 6), 256 - 165 * math.cos(h * math.pi / 6)), fill=(30, 26, 22), width=10)
        d.line((256, 256, 246, 150), fill=(20, 18, 16), width=14); d.line((256, 256, 250, 90), fill=(20, 18, 16), width=9)
    def vcr(d):
        d.rectangle((0, 0, 512, 512), fill=(30, 31, 34)); d.rectangle((30, 90, 330, 250), fill=(14, 14, 16), outline=(70, 72, 76), width=5); ctext(d, (420, 170), '12:00', font('Inter-SemiBold', 54), (90, 230, 210))
        for x in range(6): d.rectangle((40 + x * 74, 340, 96 + x * 74, 400), fill=(90, 92, 96))
    def drawers(d):
        for y in range(5):
            for x in range(4): d.rectangle((x * 128 + 6, y * 102 + 6, x * 128 + 122, y * 102 + 96), fill=[(150, 160, 160), (170, 90, 60), (90, 120, 140)][(x * 3 + y * 5) % 3]); d.rectangle((x * 128 + 40, y * 102 + 58, x * 128 + 88, y * 102 + 70), fill=(40, 40, 44)); d.rectangle((x * 128 + 36, y * 102 + 22, x * 128 + 92, y * 102 + 46), fill=(224, 220, 206))
    def paper(d):
        d.rectangle((0, 0, 512, 512), fill=(206, 200, 184)); ctext(d, (256, 60), 'THE MERCER POST', font('SpecialElite', 50), (30, 28, 26)); d.line((20, 100, 492, 100), fill=(30, 28, 26), width=5)
        ctext(d, (256, 160), 'THIRD WOMAN MISSING', font('BebasNeue', 64), (24, 22, 22)); d.rectangle((30, 214, 250, 420), fill=(90, 90, 88))
        for y in range(220, 490, 14): d.line((272, y, 480, y), fill=(120, 116, 108), width=5)
        for y in range(436, 490, 14): d.line((30, y, 250, y), fill=(120, 116, 108), width=5)
    for q, fn in enumerate((tv, radio, washer, till, clock, vcr, drawers, paper)): dev(q, fn)
    for col in range(8):                                 # 7: plain colours, four to a cell
        im = Image.new('RGB', (C, C)); d = ImageDraw.Draw(im)
        for q in range(4):
            c = [(224, 222, 214), (150, 152, 150), (70, 72, 74), (22, 22, 24), (196, 40, 44), (120, 24, 36), (232, 96, 130), (244, 190, 206), (240, 178, 40), (246, 222, 110), (226, 110, 40), (150, 84, 40),
                 (40, 104, 52), (74, 140, 66), (120, 164, 84), (24, 60, 40), (40, 92, 160), (110, 160, 206), (28, 44, 84), (150, 110, 190), (92, 52, 120), (238, 234, 246), (96, 62, 38), (60, 38, 24),
                 (180, 132, 80), (214, 180, 130), (12, 110, 110), (170, 214, 206), (206, 60, 160), (250, 250, 244), (44, 34, 30), (100, 100, 92)][col * 4 + q]
            d.rectangle((q % 2 * 256, q // 2 * 256, q % 2 * 256 + 256, q // 2 * 256 + 256), fill=c)
        cell(7, col, im)
    save('T_Goods', (np.asarray(sheet, float) / 255) ** 1.25, None)


def interiors():
    """Back walls of the shops, drawn in metres (9.4 x 3.0). The fittings in front of them are real geometry: see shops.py."""
    PX, PZ = 2048, 1024
    def page(wall, W=9.4, H=3.0):
        im = Image.new('RGB', (PX, PZ), wall); d = ImageDraw.Draw(im)
        X, Z = lambda x: x / W * PX, lambda z: (1 - z / H) * PZ
        def rect(x0, z0, x1, z1, fill=None, outline=None, width=1): d.rectangle((X(x0), Z(z1), X(x1), Z(z0)), fill=fill, outline=outline, width=width)
        def oval(x, z, r, fill=None, outline=None, width=1): d.ellipse((X(x - r), Z(z + r), X(x + r), Z(z - r)), fill=fill, outline=outline, width=width)
        def line(pts, fill, w=.02): d.line([(X(x), Z(z)) for x, z in pts], fill=fill, width=max(1, int(w / W * PX)))
        def text(x, z, t, f, h, fill, wmax=9):            # h = height in metres; squeezed so it is undistorted on the wall
            ff = font(f, 160); l, tp, rr, bt = ff.getbbox(t); tm = Image.new('L', (rr - l + 8, bt - tp + 8)); ImageDraw.Draw(tm).text((4 - l, 4 - tp), t, font=ff, fill=255)
            wm = h * tm.width / tm.height
            if wm > wmax: h, wm = h * wmax / wm, wmax
            tm = tm.resize((max(1, int(wm / W * PX)), max(1, int(h / H * PZ))), Image.LANCZOS)
            im.paste(Image.new('RGB', tm.size, fill), (int(X(x) - tm.width / 2), int(Z(z) - tm.height / 2)), tm)
        return im, rect, oval, line, text
    def tiles(rect, line, z0, z1, s, grout, W=9.4):
        for x in np.arange(0, W + s, s): line([(x, z0), (x, z1)], grout, .010)
        for z in np.arange(z0, z1 + .001, s): line([(0, z), (W, z)], grout, .008)
    def bricks(rect, z0, z1, a, seed, W=9.4):
        r = np.random.default_rng(seed)
        for i, z in enumerate(np.arange(z0, z1, .085)):
            for x in np.arange(-.12 * (i % 2), W, .24): rect(x + .006, z + .006, x + .234, z + .079, tint(a, r.uniform(.72, 1.12)))
    def tint(c, k): return tuple(int(min(255, v * k)) for v in c)
    def frame(rect, x, z, w, h, inner, edge=(40, 28, 20)): rect(x - w / 2 - .04, z - h / 2 - .04, x + w / 2 + .04, z + h / 2 + .04, edge); rect(x - w / 2, z - h / 2, x + w / 2, z + h / 2, inner)
    def books(rect, x0, x1, z, hmax, r):
        x = x0
        while x < x1 - .03:
            w, h = r.uniform(.022, .055), hmax * r.uniform(.68, .98); base = np.array([(112, 40, 34), (40, 60, 90), (52, 84, 60), (150, 118, 66), (70, 46, 34), (170, 156, 124), (90, 50, 84)][r.integers(7)]) * r.uniform(.6, 1.15)
            c = tuple(int(min(255, v)) for v in base); rect(x, z, min(x + w, x1), z + h, c); rect(x + w * .15, z + h * .72, x + w * .85, z + h * .80, tuple(min(255, int(v * 1.5 + 30)) for v in c)); x += w + .003
            if r.random() < .06: x += r.uniform(.05, .16)
    out = {}
    # ---- laundry
    im, rect, oval, line, text = page((152, 178, 186)); tiles(rect, line, 0, 2.2, .15, (126, 152, 160)); rect(0, 2.2, 9.4, 3, (206, 214, 210)); rect(0, 2.16, 9.4, 2.24, (36, 96, 130))
    text(3.0, 2.60, 'WASH · DRY · FOLD', 'Righteous', .34, (30, 86, 122)); frame(rect, 6.4, 2.60, 1.5, .52, (240, 238, 226), (36, 96, 130)); text(6.4, 2.70, 'WASH 2.50', 'Oswald-SemiBold', .13, (40, 40, 44)); text(6.4, 2.49, 'DRY 0.50 / 10 MIN', 'Oswald-SemiBold', .13, (40, 40, 44)); oval(8.4, 2.6, .20, (238, 236, 228), (40, 44, 48), 7); line([(8.4, 2.6), (8.4, 2.75)], (30, 30, 34), .02); line([(8.4, 2.6), (8.32, 2.67)], (30, 30, 34), .03); out['Laundry'] = im
    # ---- noodle bar
    im, rect, oval, line, text = page((158, 78, 34)); r = np.random.default_rng(3)
    for x in np.arange(0, 9.4, .16): rect(x, 0, x + .152, 1.25, tint((92, 50, 26), r.uniform(.75, 1.05)))
    rect(0, 1.22, 9.4, 1.32, (60, 30, 16)); rect(2.6, 1.32, 5.4, 2.25, (30, 18, 12)); rect(2.7, 1.35, 5.3, 2.15, (230, 170, 90)); rect(2.7, 1.35, 5.3, 1.62, (120, 118, 112))
    for k in range(5): rect(2.62 + k * .556, 1.86, 2.62 + k * .556 + .54, 2.36, (150, 28, 22)); oval(2.89 + k * .556, 2.10, .13, (236, 220, 190)); oval(2.89 + k * .556, 2.10, .085, (150, 28, 22))
    for k, t in enumerate(('BEEF BONE  11', 'MISO  9', 'PORK BELLY  12', 'TOFU  8', 'SPICY  10', 'DUMPLINGS  6')):
        x = [.55, 1.15, 1.75, 6.15, 6.75, 7.35][k]; frame(rect, x, 1.95, .44, .92, (232, 216, 176), (70, 34, 18)); rect(x - .17, 2.22, x + .17, 2.27, (160, 36, 28))
        for q, w in enumerate(t.split('  ')): text(x, 2.05 - q * .36, w, 'SpecialElite' if q == 0 else 'BebasNeue', .10 if q == 0 else .22, (44, 24, 16), .40)
    text(8.4, 2.1, 'RAMEN', 'Righteous', .30, (246, 206, 130), 1.4); out['Noodle'] = im
    # ---- repairs
    im, rect, oval, line, text = page((92, 142, 130)); rect(.4, 1.15, 5.2, 2.75, (176, 150, 112))
    for x in np.arange(.5, 5.2, .10):
        for z in np.arange(1.25, 2.72, .10): oval(x, z, .008, (120, 98, 70))
    r = np.random.default_rng(4)
    for k in range(22):                                   # tools on the pegboard
        x, z, h, c = .7 + (k % 11) * .43, 2.5 if k < 11 else 1.85, r.uniform(.26, .44), [(190, 40, 34), (40, 44, 48), (226, 170, 40), (50, 90, 150)][r.integers(4)]
        kind = r.integers(3)
        rect(x - .022, z - h, x + .022, z - h * .45, c); rect(x - .010, z - h * .45, x + .010, z, (172, 176, 180))
        if kind == 0: oval(x, z, .055, (172, 176, 180)); rect(x - .02, z, x + .02, z + .06, (176, 150, 112))
        if kind == 1: rect(x - .10, z - .04, x + .10, z + .03, (110, 112, 116))
    text(6.9, 2.45, 'FIXED TODAY', 'BebasNeue', .30, (238, 230, 200)); text(6.9, 2.12, 'OR FIXED TOMORROW', 'BebasNeue', .18, (238, 230, 200)); rect(5.6, 1.1, 8.9, 1.14, (60, 44, 30)); out['Repair'] = im
    # ---- books
    im, rect, oval, line, text = page((70, 48, 32)); r = np.random.default_rng(5)
    for k in range(6):
        rect(k * 1.57 + .03, .08, k * 1.57 + 1.53, 2.75, (40, 26, 18))
        for q in range(7): z = .12 + q * .37; books(rect, k * 1.57 + .08, k * 1.57 + 1.48, z, .33, r); rect(k * 1.57 + .03, z - .035, k * 1.57 + 1.53, z, (92, 62, 40))
    out['Books'] = im
    # ---- pharmacy
    im, rect, oval, line, text = page((206, 222, 214)); rect(0, 2.42, 9.4, 3, (30, 122, 84)); text(4.0, 2.70, 'PRESCRIPTIONS', 'Oswald-SemiBold', .27, (240, 248, 242)); rect(7.55, 2.62, 8.05, 2.78, (240, 248, 242)); rect(7.72, 2.48, 7.88, 2.92, (240, 248, 242))
    r = np.random.default_rng(6)
    for q in range(6):
        z = .55 + q * .30; x = .3
        while x < 7.0:
            w, h = r.uniform(.07, .17), r.uniform(.12, .23); c = [(236, 238, 236), (196, 214, 226), (226, 200, 196), (206, 226, 206), (240, 226, 190)][r.integers(5)]
            if r.random() < .93: rect(x, z, x + w, z + h, c); rect(x, z + h * .2, x + w, z + h * .48, [(50, 110, 170), (190, 60, 56), (60, 140, 96), (220, 140, 50), (120, 90, 160)][r.integers(5)])
            x += w + .012
        rect(.25, z - .03, 7.05, z, (150, 164, 158))
    out['Pharmacy'] = im
    # ---- pawn shop
    im, rect, oval, line, text = page((112, 74, 44)); r = np.random.default_rng(7)
    for x in np.arange(0, 9.4, .30): rect(x, 0, x + .285, 3, tint((112, 74, 44), r.uniform(.78, 1.05)))
    text(2.6, 2.62, 'WE BUY GOLD', 'BebasNeue', .34, (246, 200, 70)); text(6.4, 2.62, 'NO QUESTIONS', 'BebasNeue', .24, (238, 226, 200))
    for k in range(5): frame(rect, 5.6 + k * .72, 1.95, .50, .38 + .1 * (k % 2), [(80, 110, 120), (140, 120, 70), (60, 80, 60), (150, 90, 70), (90, 90, 120)][k], (150, 116, 50)); rect(5.42 + k * .72, 1.80, 5.78 + k * .72, 1.90, (50, 60, 44))
    out['Pawn'] = im
    # ---- video rental
    im, rect, oval, line, text = page((66, 38, 104)); r = np.random.default_rng(8); rect(0, 2.46, 9.4, 3., (24, 16, 44)); text(2.9, 2.72, 'NEW RELEASES', 'Monoton', .26, (255, 110, 210), 3.6); text(7.2, 2.72, 'HORROR', 'Monoton', .26, (110, 220, 255), 2.4)
    for k in range(6): c = [(170, 40, 40), (30, 90, 110), (200, 150, 50), (40, 40, 60), (120, 50, 120), (50, 110, 70)][k]; x = .7 + k * 1.5; frame(rect, x, 2.02, .56, .80, c, (12, 10, 18)); oval(x, 2.08, .17, tuple(min(255, v + 70) for v in c)); rect(x - .07, 1.64, x + .07, 2.06, tuple(v // 3 for v in c)); text(x, 2.32, ['THE CELLAR', 'LOW ORBIT', 'DUST', 'NIGHT TIDE', 'NEON HEART', 'THE LODGER'][k], 'BebasNeue', .10, (246, 236, 214), .50)
    out['Video'] = im
    # ---- cafe
    im, rect, oval, line, text = page((60, 34, 24)); bricks(rect, 0, 3, (132, 70, 48), 9); frame(rect, 3.4, 2.05, 2.7, 1.15, (26, 32, 30), (110, 74, 44)); text(3.4, 2.48, 'Vesper', 'Pacifico', .26, (238, 232, 216))
    for k, (a, p) in enumerate((('coffee', '2'), ('flat white', '3'), ('mocha', '3.5'), ('pie of the day', '4'), ('soup', '5'), ('toast', '2'))): x, z = 2.65 + (k % 2) * 1.45, 2.22 - (k // 2) * .22; text(x, z, a, 'SpecialElite', .11, (226, 222, 206), .9); text(x + .58, z, p, 'SpecialElite', .10, (238, 190, 110), .3)
    for k, x in enumerate((.7, 1.4, 5.7, 6.5, 7.4)): frame(rect, x, 2.0 + .12 * (k % 2), .42, .52, [(170, 150, 110), (90, 110, 100), (180, 120, 80), (70, 80, 96), (150, 60, 50)][k], (26, 18, 14))
    out['Cafe'] = im
    # ---- florist
    im, rect, oval, line, text = page((104, 138, 100)); r = np.random.default_rng(10)
    for x in np.arange(0, 9.4, .22): rect(x, 0, x + .21, 1.1, tint((196, 206, 184), r.uniform(.88, 1.05)))
    rect(0, 1.08, 9.4, 1.16, (228, 232, 214)); text(6.9, 2.45, 'with sympathy', 'Pacifico', .30, (238, 236, 220))
    for cx in (1.2, 2.6, 4.1):                            # wreaths
        for k in range(150): a = r.uniform(0, 6.283); q = .30 + r.normal(0, .045); oval(cx + q * math.cos(a), 2.05 + q * math.sin(a), r.uniform(.02, .045), tint((40, 84, 44), r.uniform(.6, 1.2)))
        for k in range(26): a = r.uniform(0, 6.283); q = .30 + r.normal(0, .03); oval(cx + q * math.cos(a), 2.05 + q * math.sin(a), .032, [(238, 232, 226), (190, 40, 60), (238, 200, 210)][r.integers(3)])
    out['Florist'] = im
    # ---- the mart: a wall of lit coolers, 7.5 m a repeat
    im, rect, oval, line, text = page((226, 232, 234), 7.5, 3.1); r = np.random.default_rng(11); rect(0, 2.30, 7.5, 3.1, (20, 78, 150)); rect(0, 2.26, 7.5, 2.32, (238, 60, 50))
    for k, t in enumerate(('BEER', 'SODA', 'MILK', 'JUICE', 'ICE')): text(.75 + k * 1.5, 2.66, t, 'Oswald-SemiBold', .26, (244, 246, 248))
    for k in range(10):
        x0 = k * .75 + .03; rect(x0, .10, x0 + .69, 2.20, (44, 48, 52)); rect(x0 + .04, .16, x0 + .65, 2.14, (196, 214, 222))
        for q in range(6):
            z = .20 + q * .325; c = np.array([(40, 110, 60), (180, 40, 40), (226, 228, 230), (236, 150, 50), (40, 90, 170), (120, 70, 30)][r.integers(6)]); x = x0 + .06
            while x < x0 + .60: w = .062; cc = tint(c, r.uniform(.8, 1.1)); h = [.24, .14, .22, .20][(k + q) % 4]; rect(x, z, x + w, z + h * .78, cc); rect(x + w * .25, z + h * .78, x + w * .75, z + h, tuple(v // 2 for v in cc)); rect(x, z + h * .28, x + w, z + h * .52, (236, 232, 220)); x += .072
            rect(x0 + .04, z - .022, x0 + .65, z, (120, 126, 132))
        rect(x0 + .62, .8, x0 + .645, 1.5, (210, 214, 218)); line([(x0 + .12, .2), (x0 + .34, 2.1)], (214, 228, 234), .03)
    out['Mart'] = im
    for i, (key, im) in enumerate(out.items()):
        arr = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255
        yy, xx = np.mgrid[0:PZ, 0:PX]
        n = noise(PX, 1.5, 200 + i, h=PZ)
        arr = arr ** 1.15 * (.42 + .66 * np.exp(-((yy - 170) / 620) ** 2))[..., None] * (.82 + .30 * n)[..., None]
        save(f'T_Interior_{key}', arr * {'Pharmacy': .72, 'Mart': .74, 'Laundry': .88}.get(key, 1.))      # white walls would burn out


def windows():
    """Upper-storey windows: dark glass, a few with curtains and lamplight."""
    for key, lit in [('Dark', 0), ('Lit', 1)]:
        N = 512
        y, x = np.mgrid[0:N, 0:N] / N
        n = noise(N, 1.6, 120 + lit)
        if lit:
            col = np.array([1., .66, .30]) * (.35 + .6 * np.exp(-(((x - .5) / .5) ** 2 + ((y - .55) / .55) ** 2)))[..., None]
            folds = .72 + .28 * np.sin(x * 2 * np.pi * 13 + n * 4)
            curtain = ss(.30, .27, np.minimum(x, 1 - x))
            col = lerp(col, col * (folds * .55)[..., None], curtain)
        else:
            col = np.array([.020, .026, .038]) * (.5 + 1.2 * n)[..., None]
        fr = (np.minimum(x, 1 - x) < .045) | (np.minimum(y, 1 - y) < .045) | (np.abs(x - .5) < .02) | (np.abs(y - .45) < .022)
        col = np.where(fr[..., None], np.array([.045, .042, .040]) * (.6 + .8 * n)[..., None], col)
        save(f'T_Window_{key}', col, np.where(fr, .35, .93))


def posters():
    im = Image.new('RGB', (512, 768), (188, 180, 160))
    d = ImageDraw.Draw(im)
    ctext(d, (256, 80), 'MISSING', font('BebasNeue', 150), (150, 20, 16))
    d.rectangle((96, 170, 416, 520), fill=(70, 70, 72))
    d.ellipse((186, 215, 326, 400), fill=(150, 146, 140))
    d.polygon([(170, 215), (256, 180), (342, 215), (352, 520), (300, 520), (318, 300), (256, 235), (194, 300), (212, 520), (160, 520)], fill=(16, 14, 16))
    d.ellipse((222, 290, 240, 302), fill=(20, 18, 20)); d.ellipse((272, 290, 290, 302), fill=(20, 18, 20))
    d.polygon([(130, 520), (200, 430), (312, 430), (382, 520)], fill=(205, 203, 198))
    ctext(d, (256, 560), 'LAST SEEN MERCER ST.', font('Oswald-SemiBold', 42), (30, 28, 28))
    ctext(d, (256, 615), 'long black hair, white dress', font('SpecialElite', 30), (40, 38, 36))
    ctext(d, (256, 690), 'PLEASE CALL', font('BebasNeue', 80), (30, 28, 28))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255
    n = np.asarray(Image.fromarray((noise(768, 1.7, 130) * 255).astype(np.uint8)).crop((0, 0, 512, 768)), float) / 255
    save('T_Poster', a * (.45 + .6 * n)[..., None] * .8)


# ------------------------------------------------------------------ phone
def wrap(text, f, width):
    out, line = [], ''
    for w in text.split():
        if f.getlength(line + ' ' + w) > width and line:
            out.append(line); line = w
        else:
            line = (line + ' ' + w).strip()
    return out + [line]


def photo(kind, w, h, seed):
    n = noise(512, 1.7, seed)[:h, :w] if w <= 512 and h <= 512 else noise(max(w, h), 1.7, seed)[:h, :w]
    y, x = np.mgrid[0:h, 0:w]
    x, y = x / w, y / h
    if kind == 'rope':                                   # "rope hanging out of the sky"
        c = np.array([.10, .12, .17]) * (.5 + 1.1 * n)[..., None] + np.array([.10, .07, .04]) * (y ** 3)[..., None]
        c[np.abs(x - .56 - .01 * y) < .0045] = .30
        roofs = y > .82 - .10 * (np.floor(x * 7) * 37 % 5) / 5
        c[roofs] *= .15
    elif kind == 'street':
        c = np.array([.07, .08, .12]) * (.5 + n)[..., None]
        for cx, cy, s, col in [(.2, .35, .05, (1, .7, .3)), (.42, .42, .03, (1, .7, .3)), (.8, .3, .07, (1, .3, .4)), (.62, .45, .02, (.4, .8, 1))]:
            g = np.exp(-(((x - cx) / s) ** 2 + ((y - cy) / s) ** 2))
            r = np.exp(-(((x - cx) / s) ** 2)) * np.clip(y - .55, 0, 1) * .8
            c += (g + r)[..., None] * np.array(col)
    elif kind == 'food':
        c = np.array([.25, .16, .10]) * (.6 + .7 * n)[..., None]
        d = np.hypot((x - .5) * w / h, y - .5)
        c = np.where((d < .42)[..., None], np.array([.85, .82, .78]), c)
        c = np.where((d < .36)[..., None], np.array([.75, .38, .12]) * (.6 + .7 * n)[..., None], c)
        c = np.where((np.abs(((x + n * .15) * 24) % 1 - .5) < .16)[..., None] & (d < .30)[..., None], np.array([.93, .80, .5]), c)
    else:                                                # cat
        c = np.array([.35, .32, .38]) * (.6 + .6 * n)[..., None]
        head = np.hypot((x - .5) * w / h, y - .6) < .27
        ears = ((np.abs(x - .5) * w / h - .17) ** 2 + ((y - .36) * .8) ** 2) ** .5 < .085
        c[head | ears] = (.05, .05, .06)
        for s in (-1, 1):
            c[np.hypot((x - .5) * w / h - s * .10, (y - .57) * 1.3) < .035] = (.7, .85, .2)
    img = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
    return img


POSTS = [
    ('Mercer St Neighbors', '2m', 'Is every shop on Mercer closing early tonight or is it just me? Laundromat shut the lights off with people still inside.', None, 41, 17),
    ('dani.k', '4m', 'nothing beats noodles when it rains like this', 'food', 212, 9),
    ('Transit Alerts', '6m', 'Night buses are NOT stopping on Mercer St until further notice. Please keep walking.', None, 88, 34),
    ('theo_shoots', '11m', 'ok what is this. rope just hanging down out of the sky over 5th. cant see the top of it', 'rope', 1204, 386),
    ('marisol', '13m', '@theo_shoots stop looking at it', None, 3, 0),
    ('Rainwatch', '19m', 'Heavy rain until 4 AM. Drains are backing up. Anything on the pavement will be gone by morning.', 'street', 76, 12),
    ('jun', '22m', 'does anyone else hear creaking on the roof. like a boat', None, 57, 61),
    ('biscuit the cat', '31m', 'he will not stop staring at the window', 'cat', 3301, 140),
    ('Mercer St Neighbors', '40m', 'Third missing poster this month. If you are out alone tonight keep your head up.', None, 129, 48),
    ('theo_shoots', '44m', 'it moved', None, 9, 0),
]


def phone():
    W, H = 512, 4096
    im = Image.new('RGB', (W, H), (14, 15, 18))
    d = ImageDraw.Draw(im)
    fb, fr, fs = font('Inter-SemiBold', 25), font('Inter-Regular', 24), font('Inter-Regular', 20)
    y, i = 12, 0
    r = np.random.default_rng(3)
    while y < H - 40:
        who, when, text, pic, likes, com = POSTS[i % len(POSTS)]
        c = tuple(int(q) for q in r.integers(70, 210, 3))
        d.ellipse((22, y + 6, 74, y + 58), fill=c)
        ctext(d, (48, y + 32), who[0].upper(), fb, (255, 255, 255))
        d.text((88, y + 4), who, font=fb, fill=(236, 238, 242))
        d.text((88, y + 35), when + ' ago', font=fs, fill=(130, 134, 144))
        y += 74
        for ln in wrap(text, fr, W - 48):
            d.text((24, y), ln, font=fr, fill=(214, 217, 224)); y += 32
        if pic:
            y += 10
            im.paste(photo(pic, 464, 300, 200 + i), (24, y)); y += 310
        y += 8
        d.text((24, y), f'{likes} likes     {com} replies', font=fs, fill=(130, 134, 144))
        y += 44
        d.line((0, y, W, y), fill=(38, 40, 47), width=2)
        y += 14; i += 1
        if i >= 2 * len(POSTS):
            break
    im.save(os.path.join(OUT, 'T_Phone_Feed.png'), optimize=True)

    bar = Image.new('RGB', (512, 96), (20, 21, 26))
    d = ImageDraw.Draw(bar)
    d.text((24, 8), '11:47', font=font('Inter-SemiBold', 22), fill=(235, 235, 240))
    d.text((430, 8), '13%', font=font('Inter-SemiBold', 22), fill=(255, 92, 80))
    d.text((24, 46), 'nearby', font=font('Righteous', 34), fill=(120, 190, 255))
    bar.save(os.path.join(OUT, 'T_Phone_Bar.png'), optimize=True)

    torch = Image.new('RGB', (512, 1024), (6, 7, 10))
    d = ImageDraw.Draw(torch)
    ctext(d, (256, 190), '11:52', font('Inter-Regular', 120), (225, 228, 235))
    ctext(d, (256, 290), '9% battery', font('Inter-Regular', 32), (255, 92, 80))
    d.ellipse((186, 560, 326, 700), fill=(240, 242, 250))
    d.rectangle((240, 590, 272, 625), fill=(10, 10, 14)); d.polygon([(236, 625), (276, 625), (266, 645), (246, 645)], fill=(10, 10, 14))
    d.rectangle((246, 645, 266, 675), fill=(10, 10, 14))
    ctext(d, (256, 745), 'Flashlight on', font('Inter-Regular', 30), (170, 175, 186))
    torch.save(os.path.join(OUT, 'T_Phone_Torch.png'), optimize=True)

    end = Image.new('RGB', (512, 1024), (6, 7, 10))
    d = ImageDraw.Draw(end)
    d.rounded_rectangle((24, 330, 488, 560), 28, fill=(30, 32, 40))
    d.text((52, 352), 'theo_shoots', font=fb, fill=(236, 238, 242))
    d.text((52, 392), 'now', font=fs, fill=(130, 134, 144))
    for k, ln in enumerate(['it doesnt need the sky.', 'any ceiling will do']):
        d.text((52, 440 + k * 38), ln, font=font('Inter-Regular', 28), fill=(214, 217, 224))
    ctext(d, (256, 190), '11:58', font('Inter-Regular', 120), (225, 228, 235))
    ctext(d, (256, 290), '1% battery', font('Inter-Regular', 32), (255, 92, 80))
    end.save(os.path.join(OUT, 'T_Phone_End.png'), optimize=True)


JOBS = {
    'brick': lambda: (brick('T_BrickRed', [(.30, .125, .085), (.25, .10, .07), (.34, .16, .105)], (.21, .20, .18), 1),
                      brick('T_BrickDark', [(.15, .125, .115), (.12, .10, .095), (.18, .14, .125)], (.13, .125, .12), 20),
                      brick('T_BrickTan', [(.34, .27, .19), (.30, .235, .165), (.37, .30, .215)], (.23, .215, .19), 21)),
    'conc': lambda: (concrete('T_Concrete', (.27, .265, .25), 30), concrete('T_Plaster', (.31, .29, .25), 33, streak=.65, smooth=.3)),
    'ground': lambda: (ground('T_Sidewalk', (.235, .23, .22), 50, joints=2, puddle=(.60, .74)),
                       ground('T_Asphalt', (.085, .087, .092), 55, aggregate=.55, puddle=(.55, .70), cracks=.6),
                       ground('T_AlleyGround', (.145, .14, .13), 58, aggregate=.35, puddle=(.50, .64), cracks=1)),
    'metal': lambda: (metal('T_MetalPaint', (.42, .42, .42), 65, rust=.42), metal('T_MetalRust', (.20, .185, .17), 68, rust=.85, smooth=.3)),
    'wood': lambda: wood('T_Wood', (.26, .17, .10), 77),
    'rope': lambda: rope('T_Rope'),
    'cloth': lambda: (cloth(), rooms(), plate()),
    'woman': lambda: (dress(), hair(), skin(), face()),
    'small': lambda: (blood(), bag(), cardboard(), windows(), posters()),
    'ripples': ripples, 'signs': signs, 'goods': goods, 'interiors': interiors, 'phone': phone,
}

if __name__ == '__main__':
    todo = sys.argv[1:] or list(JOBS)
    if len(todo) > 1:
        from multiprocessing import Pool
        import subprocess
        procs = [subprocess.Popen([sys.executable, __file__, j]) for j in todo]
        sys.exit(max(p.wait() for p in procs))
    JOBS[todo[0]]()
