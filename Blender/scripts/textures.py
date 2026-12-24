"""Procedural textures for Hanging Woman. Run: python Blender/scripts/textures.py
Albedo maps carry smoothness in alpha unless the map needs alpha for cut-outs."""
import os, sys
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
    neck = ss(.80, .97, v + (drip - .5) * .30)
    col = lerp(col, np.array([.19, .018, .014]) * (.5 + .7 * b)[..., None], neck * .85)
    hem = ss(.80, 1.05, (1 - v) * .82 + drip * .42)
    col = lerp(col, np.array([.15, .012, .010]) * (.5 + .7 * b)[..., None], hem * .75)
    rag = noise(N, 1.25, 45, aniso=(3, .5))
    alpha = np.ones((N, N))
    alpha[v < .02 + .17 * rag] = 0                       # shredded hem
    slits = np.abs(noise(N, 1.6, 46, aniso=(4, .25)) - .5)
    alpha[(slits < .028) & (v < .5 * noise(N, 2, 47) + .12)] = 0
    holes = noise(N, 1.45, 48, lo=5)
    alpha[(holes > .90) & (v < .82)] = 0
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
    save('T_Face', col, .5 + .2 * n)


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


def interiors():
    """Painted back walls seen through the shop windows."""
    themes = {'Laundry': ((150, 175, 185), 'wash'), 'Noodle': ((170, 95, 40), 'bottles'), 'Repair': ((90, 150, 140), 'boxes'),
              'Books': ((130, 95, 55), 'books'), 'Pharmacy': ((190, 210, 200), 'boxes'), 'Pawn': ((140, 100, 60), 'boxes'),
              'Video': ((95, 60, 130), 'books'), 'Cafe': ((150, 95, 60), 'bottles'), 'Florist': ((95, 125, 85), 'bottles'),
              'Mart': ((215, 225, 230), 'boxes')}
    for i, (key, (wall, kind)) in enumerate(themes.items()):
        r = np.random.default_rng(100 + i)
        im = Image.new('RGB', (1024, 512), wall)
        d = ImageDraw.Draw(im)
        if kind == 'wash':
            for k in range(8):
                x = 20 + k * 124
                d.rectangle((x, 230, x + 112, 470), fill=(205, 212, 215), outline=(110, 120, 125), width=3)
                d.ellipse((x + 16, 290, x + 96, 370), fill=(35, 45, 55), outline=(150, 158, 162), width=7)
                d.rectangle((x + 10, 242, x + 100, 266), fill=(120, 130, 138))
            d.rectangle((60, 40, 964, 190), fill=tuple(int(c * .8) for c in wall))
        else:
            shelves = 5
            for s in range(shelves):
                yb = 105 + s * 92
                x = 14
                while x < 1005:
                    if kind == 'books':
                        w, h = r.integers(7, 18), r.integers(48, 78)
                    elif kind == 'bottles':
                        w, h = r.integers(12, 26), r.integers(32, 70)
                    else:
                        w, h = r.integers(20, 58), r.integers(26, 72)
                    hue = r.random(3) * np.array([210, 190, 180]) + 25
                    c = tuple(int(q) for q in hue * .55 + np.array(wall) * .35)
                    if r.random() < .9:
                        d.rectangle((x, yb - h, min(x + w, 1010), yb), fill=c, outline=tuple(int(q * .5) for q in c))
                        if kind == 'bottles':
                            d.rectangle((x + w // 3, yb - h - 10, x + 2 * w // 3, yb - h), fill=tuple(int(q * .7) for q in c))
                    x += w + r.integers(1, 5)
                d.rectangle((0, yb, 1024, yb + 9), fill=tuple(int(q * .45) for q in wall))
        arr = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float) / 255
        yy, xx = np.mgrid[0:512, 0:1024]
        arr *= (.45 + .75 * np.exp(-((yy - 60) / 330) ** 2))[..., None]
        save(f'T_Interior_{key}', arr)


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
    'woman': lambda: (dress(), hair(), skin(), face()),
    'small': lambda: (blood(), bag(), cardboard(), windows(), posters()),
    'ripples': ripples, 'signs': signs, 'interiors': interiors, 'phone': phone,
}

if __name__ == '__main__':
    todo = sys.argv[1:] or list(JOBS)
    if len(todo) > 1:
        from multiprocessing import Pool
        import subprocess
        procs = [subprocess.Popen([sys.executable, __file__, j]) for j in todo]
        sys.exit(max(p.wait() for p in procs))
    JOBS[todo[0]]()
