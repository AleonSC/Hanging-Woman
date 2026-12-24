"""Synthesises every sound in the game: python Tools/make_audio.py  (needs numpy, scipy, ffmpeg)"""
import os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Art', 'Audio')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2024)
T = lambda s: np.arange(int(s * SR)) / SR
N = lambda s: rng.standard_normal(int(s * SR))


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        s = butter(order, [lo, min(hi, SR * .49)], 'band', fs=SR, output='sos')
    elif lo:
        s = butter(order, lo, 'high', fs=SR, output='sos')
    else:
        s = butter(order, hi, 'low', fs=SR, output='sos')
    return sosfilt(s, x, axis=0)


def pink(s):
    n = int(s * SR)
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    x = np.fft.irfft(X / np.sqrt(f), n)
    return x / x.std()


def slow(s, rate, lo=0., hi=1.):
    """Smooth random control signal."""
    k = max(4, int(s * rate) + 3)
    v = np.interp(np.linspace(0, k - 1, int(s * SR)), np.arange(k), rng.random(k))
    v = band(np.concatenate([np.full(SR // 4, v[0]), v]), hi=rate * 2)[SR // 4:]
    return lo + (hi - lo) * np.clip(v, 0, 1)


def env(n, a=.002, d=.2, curve=1.):
    t = np.arange(n) / SR
    return np.clip(t / max(a, 1e-5), 0, 1) * np.exp(-np.maximum(t - a, 0) / d) ** curve


def modes(s, freqs, decays, amps, detune=0.):
    t = T(s)
    y = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps):
        y += a * np.sin(2 * np.pi * f * (1 + detune * rng.uniform(-1, 1)) * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return y


def room(x, size=.9, wet=.25, tone=3500, pre=.012):
    """Alley-ish slapback reverb; returns stereo."""
    n = int(size * SR)
    out = []
    for _ in range(2):
        ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (size * SR * .22))
        for k in range(5):
            ir[int((pre + k * .023 * rng.uniform(.8, 1.2)) * SR)] += 9 * .7 ** k
        ir = band(ir, 120, tone); ir /= np.sqrt((ir ** 2).sum())
        w = fftconvolve(x, ir)
        d = np.concatenate([x, np.zeros(len(w) - len(x))])
        out.append(d * (1 - wet) + w * wet)
    return np.stack(out, 1)


def mix(s, *parts):
    y = np.zeros(int(s * SR))
    for at, x in parts:
        i = int(at * SR); x = x[:max(0, len(y) - i)]
        y[i:i + len(x)] += x
    return y


def norm(x, peak=.9):
    return x * (peak / max(1e-9, np.abs(x).max()))


def fade(x, a=.002, b=.03):
    n, m = int(a * SR), int(b * SR)
    x = x.copy(); r = np.linspace(0, 1, n); q = np.linspace(1, 0, m)
    if x.ndim == 2: r, q = r[:, None], q[:, None]
    x[:n] *= r; x[-m:] *= q
    return x


def loop(x, f=1.):
    """Crossfade the tail into the head so the clip loops without a seam."""
    k = int(f * SR); a = np.linspace(0, np.pi / 2, k)
    s, c = np.sin(a), np.cos(a)
    if x.ndim == 2: s, c = s[:, None], c[:, None]
    y = x[:-k].copy(); y[:k] = y[:k] * s + x[-k:] * c
    return y


def shot(name, x, peak=.9, tail=.04):
    x = norm(fade(x - x.mean(0), .001, tail), peak)
    if x.ndim == 2: x = x.mean(1)                        # one-shots play in 3D, so mono
    wavfile.write(os.path.join(OUT, name + '.wav'), SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def ogg(name, x, peak=.8):
    p = os.path.join(OUT, name + '.tmp.wav')
    wavfile.write(p, SR, (np.clip(norm(x, peak), -1, 1) * 32767).astype(np.int16))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, '-c:a', 'libvorbis', '-q:a', '5', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(p)


# ------------------------------------------------------------------ weather
def rain():
    s = 13.
    ch = []
    for c in range(2):
        body = band(pink(s), 400, 9000) * slow(s, .7, .75, 1.) + .5 * band(pink(s), 90, 500)
        drops = np.zeros(int(s * SR))
        for _ in range(2600):
            i = rng.integers(0, len(drops) - 2500); f = rng.uniform(1400, 6500); d = rng.uniform(.0015, .008); n = 2000
            t = np.arange(n) / SR
            drops[i:i + n] += np.sin(2 * np.pi * f * (1 + 6 * t) * t) * np.exp(-t / d) * rng.exponential(.5)
        gutter = band(N(s), 500, 1500) * (.5 + .5 * band(N(s), hi=9) / .02).clip(0, 2) * .25
        ch.append(body * .55 + drops * .55 + gutter * .3)
    ogg('rain_loop', loop(np.stack(ch, 1), 1.), .7)


def umbrella():
    s = 9.
    ch = []
    for c in range(2):
        y = np.zeros(int(s * SR))
        for _ in range(1500):
            i = rng.integers(0, len(y) - 4000); n = 3500; t = np.arange(n) / SR
            f = rng.uniform(170, 520); a = rng.exponential(.5) + .1
            y[i:i + n] += a * (np.sin(2 * np.pi * f * t * (1 - 1.5 * t)) * np.exp(-t / rng.uniform(.006, .02)) + .5 * rng.standard_normal(n) * np.exp(-t / .0018))
        ch.append(band(y, 120, 5200))
    x = np.stack(ch, 1)
    ogg('umbrella_loop', loop(x * .75 + x[:, ::-1] * .25, .8), .75)


def thunder():
    for k, (s, close) in enumerate([(6.5, .8), (8., .25)]):
        rumble = band(pink(s), 22, 140 + 200 * close) * slow(s, 5, .1, 1.) ** 1.6 * np.exp(-T(s) / (s * .32)) * np.clip(T(s) / (.05 + .5 * (1 - close)), 0, 1)
        crack = band(N(s), 300, 5000) * np.exp(-T(s) / .09) * slow(s, 60, 0, 1) * close
        ogg(f'thunder_{k + 1}', fade(room(np.tanh(rumble * 1.6) + crack * .8, 2.2, .45, 1500), .002, 1.), .9)


# ------------------------------------------------------------------ footsteps
def steps():
    for k in range(6):
        s = .42; t = T(s)
        heel = modes(s, [70, 118, 190], [.03, .022, .014], [1, .7, .35], .1)
        grit = band(N(s), 900, 5200) * env(len(t), .002, .022)
        splash = band(N(s), 1500, 9500) * np.clip(t / .03, 0, 1) * np.exp(-t / .055) * slow(s, 70, .1, 1)
        drip = sum(np.roll(modes(s, [rng.uniform(900, 2600)], [.008], [.25]), int(rng.uniform(.06, .22) * SR)) * (t > .05) for _ in range(4))
        toe = np.roll(band(N(s), 500, 3500) * env(len(t), .004, .03), int(.085 * SR)) * (t > .085) * .5
        shot(f'step_{k + 1}', heel * .9 + grit * .5 + splash * .55 + toe + drip * .5, .8)


# ------------------------------------------------------------------ metal
CAN = np.array([187, 271, 402, 533, 689, 911, 1204, 1530, 1933, 2510, 3180, 4110])


def clang(s, base, size=1., decay=.35, bright=1., noise_amt=.6):
    f = base * size * (1 + .03 * rng.standard_normal(len(base)))
    d = decay * (base[0] / base) ** .45 * rng.uniform(.7, 1.3, len(base))
    a = np.exp(-np.linspace(0, 2.4 / bright, len(base))) * rng.uniform(.4, 1., len(base))
    hit = band(N(s), 700, 9000) * env(int(s * SR), .0008, .012)
    return modes(s, f, d, a) + hit * noise_amt * 2


def metal():
    for k in range(5):
        s = 1.7
        parts = [(0, clang(s, CAN, rng.uniform(.85, 1.15), .28, 1.1))]
        at = 0
        for j in range(rng.integers(2, 5)):              # it bounces and rolls
            at += rng.uniform(.10, .26); parts.append((at, clang(s, CAN, rng.uniform(.9, 1.2), .16, .9, .4) * rng.uniform(.25, .6)))
        roll = band(N(s), 200, 1800) * (.5 + .5 * np.sin(2 * np.pi * 7 * T(s) * (1 - .15 * T(s)))) ** 3 * np.exp(-T(s) / .5) * .5
        shot(f'can_{k + 1}', room(mix(s, *parts) + roll, .8, .28), .92, .3)
    BAR = np.array([96, 173, 268, 421, 655, 902, 1340, 1893, 2701])
    y = mix(3., (0, clang(2.5, BAR, 1., .9, 1.2, 1.)), (.07, clang(2., BAR, 1.12, .5, 1.) * .5), (.16, clang(2., BAR, .93, .6, 1.) * .35), (0, modes(1., [52, 78], [.16, .1], [3, 2])))
    shot('gate_slam', room(y, 1.6, .35), .95, .8)
    s = 2.4; t = T(s)
    rasp = band(N(s), 300, 4200) * (.4 + .6 * (np.sin(2 * np.pi * np.cumsum(18 + 14 * np.sin(np.pi * t / s)) / SR) > .3)) * np.sin(np.pi * t / s) ** .6
    shot('gate_open', room(rasp * .5 + creak(s, 210, 60, 3) * .8 + mix(s, (2.1, clang(.3, BAR, 1, .3) * .7)), 1., .3), .85, .3)
    # shutters: a rattling fall and a final slam
    s = 2.1; t = T(s); fall = 1.35
    rate = 9 + 30 * np.clip(t / fall, 0, 1) ** 1.3
    ph = np.cumsum(rate) / SR
    y = np.zeros(len(t))
    for i in np.nonzero(np.diff(np.floor(ph)) > 0)[0]:
        if i / SR > fall: break
        c = clang(.09, CAN * 1.7, rng.uniform(.8, 1.3), .03, 1.3, 1.) * (.35 + .5 * i / SR / fall) * rng.uniform(.6, 1.)
        y[i:i + len(c)] += c[:len(y) - i]
    y += band(N(s), 350, 5200) * np.clip(t / .1, 0, 1) * (t < fall) * .35 * (.6 + .4 * np.sin(2 * np.pi * ph))
    slam = clang(.7, BAR * 1.3, 1, .28, 1.1, 1.2) * 1.8 + modes(.7, [58, 90], [.12, .08], [2.4, 1.6])
    shot('shutter', room(mix(s, (0, y), (fall, slam)), 1.1, .25), .92, .4)
    shot('shutter_slam', room(mix(1.8, (0, slam), (.06, slam * .4)), 1.6, .32), .95, .6)
    shot('umbrella_drop', room(mix(1.1, (0, band(N(.3), 200, 2500) * env(int(.3 * SR), .01, .06)), (.12, clang(.5, CAN * 2.2, 1, .06, 1., .8) * .7), (.27, clang(.5, CAN * 2.6, 1, .05, 1., .6) * .35), (.42, clang(.4, CAN * 2.5, 1, .04) * .2)), .7, .25), .7, .2)


# ------------------------------------------------------------------ rope and body
def creak(s, res, rate, seed_wob=2., rough=.35):
    """Stick-slip: irregular pulses rung through woody resonances."""
    n = int(s * SR); t = T(s)
    r = rate * (1 + .55 * np.sin(2 * np.pi * t / s * seed_wob * .5 + rng.uniform(0, 6)) + .35 * (slow(s, 6) - .5))
    ph = np.cumsum(np.maximum(r, 4)) / SR
    imp = np.zeros(n)
    k = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
    imp[k] = rng.uniform(1 - rough, 1 + rough, len(k))
    out = np.zeros(n)
    for m, g, q in ((1, 1., .010), (2.31, .7, .007), (3.9, .5, .005), (6.4, .35, .003), (9.7, .2, .002)):
        L = int(.05 * SR); tt = np.arange(L) / SR
        out += g * fftconvolve(imp, np.sin(2 * np.pi * res * m * tt) * np.exp(-tt / q))[:n]
    fib = band(N(s), 1800, 7000) * np.convolve(imp, np.exp(-np.arange(600) / 160), 'full')[:n] * .25
    return out + fib


def rope_body():
    for k, (s, res, rate) in enumerate([(1.5, 320, 38), (1.2, 270, 30), (1.8, 380, 46), (1.0, 300, 26)]):
        y = creak(s, res, rate) * np.sin(np.pi * T(s) / s) ** .8
        shot(f'creak_{k + 1}', room(y, .9, .3), .7, .2)
    s = 3.2; t = T(s)                                    # the one the player hears while looking up
    y = creak(s, 235, 24, 2.6, .5) * np.clip(t / .5, 0, 1) * np.clip((s - t) / .35, 0, 1) * (.5 + .5 * t / s)
    shot('creak_long', room(y, 1.5, .36), .92, .4)
    s = 9.; t = T(s)
    y = creak(s, 290, 34, 9) * slow(s, 1.6, 0, 1) ** 1.5 + creak(s, 205, 21, 7) * slow(s, 1.2, 0, 1) ** 1.6 * .8
    ogg('rope_loop', loop(room(y, .8, .25)[:len(t)], 1.), .7)
    s = 7.; t = T(s)
    y = band(N(s), 250, 2600) * slow(s, 4, .1, 1.) ** 1.4 + band(N(s), 2500, 9000) * slow(s, 7, 0, 1.) ** 2 * .6 + band(pink(s), 50, 200) * slow(s, 3, 0, 1) * .5
    ogg('drag_loop', loop(np.stack([y, np.roll(y, 90)], 1), .8), .7)
    for k in range(5):
        s = .9; n = int(s * SR)
        thud = modes(s, np.array([46, 71, 104, 160]) * rng.uniform(.9, 1.15), [.11, .08, .05, .03], [1.6, 1.2, .8, .4])
        flesh = band(N(s), 120, 1400) * env(n, .002, .035) * 1.3
        slap = band(N(s), 1500, 6000) * env(n, .001, .012) * .5
        shot(f'thud_{k + 1}', room(np.tanh(mix(s, (0, thud + flesh + slap), (rng.uniform(.07, .16), (flesh + slap) * .4)) * 1.3), .9, .3, 2200), .95, .3)
    s = 1.6                                              # the noose closing on you
    y = mix(s, (0, band(N(.4), 500, 7000) * env(int(.4 * SR), .001, .03) * 2), (.0, modes(1., [60, 92], [.2, .1], [3, 2])), (.05, creak(1.4, 260, 60) * np.exp(-T(1.4) / .5)))
    shot('noose_snap', room(y, 1.2, .3), .95, .5)


# ------------------------------------------------------------------ electricity and phone
def electric():
    s = 3.; t = T(s)
    y = sum(np.sin(2 * np.pi * 120 * k * t + k) / k ** 1.1 for k in range(1, 26)) * (.8 + .2 * slow(s, 9)) + band(N(s), 3000, 9000) * slow(s, 25, 0, 1) ** 5 * .5
    ogg('neon_loop', loop(y, .4), .5)
    s = 5.; t = T(s)
    y = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((60, .6), (120, 1.), (240, .35), (360, .15))) + band(pink(s), 100, 900) * .10
    ogg('mart_loop', loop(y, .6), .4)
    for k in range(3):
        s = .8; t = T(s)
        clunk = modes(s, np.array([130, 340, 760, 1900]) * rng.uniform(.9, 1.1), [.03, .02, .012, .006], [1.5, 1, .8, .5])
        down = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t / .5)) / SR * 1.) * np.exp(-t / .16) * .5 + np.sign(np.sin(2 * np.pi * np.cumsum(240 * np.exp(-t / .4)) / SR)) * np.exp(-t / .1) * .18
        zap = band(N(s), 2500, 11000) * env(len(t), .001, .02) * slow(s, 90, 0, 1)
        shot(f'power_off_{k + 1}', room(clunk + down + zap, .8, .25), .8, .2)
    s = .16; shot('torch_click', mix(s, (0, modes(.1, [2300, 3900, 5200], [.004, .003, .002], [1, .8, .5])), (.045, modes(.1, [1700, 3100], [.005, .003], [.7, .5]))), .6, .02)
    s = .9; t = T(s)
    y = mix(s, (0, modes(.5, [1318, 2637], [.12, .05], [1, .3])), (.13, modes(.6, [1760, 3520], [.18, .07], [1, .3])))
    shot('phone_ping', y, .5, .1)
    s = .62; t = T(s)
    shot('phone_buzz', np.sign(np.sin(2 * np.pi * 172 * t)) * ((t % .31) < .2) * .5 + band(N(s), 200, 900) * ((t % .31) < .2) * .3, .5, .02)


# ------------------------------------------------------------------ dread
def saw(f, s, voices=5, spread=.006):
    t = T(s); y = 0
    for v in range(voices):
        ff = f * (1 + spread * rng.uniform(-1, 1)) * (1 + .002 * np.sin(2 * np.pi * rng.uniform(.1, .4) * t + v))
        y = y + (2 * ((np.cumsum(ff) / SR + rng.random()) % 1) - 1)
    return y / voices


def dread():
    s = 26.; ch = []
    for c in range(2):
        low = sum(np.sin(2 * np.pi * f * T(s) + rng.uniform(0, 6)) * slow(s, .25, .3, 1) * a for f, a in ((36.7, 1.), (55., .7), (58.3, .45), (77.8, .25)))
        air = band(pink(s), 180, 700) * slow(s, .3, 0, 1) ** 2 * .35
        cry = sum(band(N(s), f * .985, f * 1.015) * slow(s, .35, 0, 1) ** 3 * 7 for f in (311, 466, 622)) * .5
        ch.append(low + air + cry)
    ogg('drone_loop', loop(np.stack(ch, 1), 2.), .75)

    bpm, beats = 152, 32                                 # chase: low pulses, scraped strings, a rising semitone
    b = 60 / bpm; s = b * beats; extra = 1.
    L = np.zeros(int((s + extra) * SR)); R_ = L.copy()
    for i in range(beats * 2 + 4):
        at = i * b / 2
        if at > s + extra - .3: break
        f = [41.2, 41.2, 43.65, 41.2][(i // 16) % 4]
        x = band(saw(f * 2, .24), hi=420) * env(int(.24 * SR), .004, .09) * (1.3 if i % 4 == 0 else .75)
        i0 = int(at * SR); x = x[:len(L) - i0]; L[i0:i0 + len(x)] += x; R_[i0:i0 + len(x)] += x
        if i % 4 == 0 or i % 16 == 14:
            t = T(.35); k = np.sin(2 * np.pi * np.cumsum(46 + 90 * np.exp(-t / .03)) / SR) * np.exp(-t / .11) * 1.6 + band(N(.35), 1000, 5000) * np.exp(-t / .006) * .4
            k = k[:len(L) - i0]; L[i0:i0 + len(k)] += k; R_[i0:i0 + len(k)] += k
        if i % 8 == 4:
            k = clang(.5, CAN * .8, rng.uniform(.8, 1.2), .12, .9, 1.) * .55; k = k[:len(L) - i0]
            (L if i % 16 == 4 else R_)[i0:i0 + len(k)] += k
    n = len(L); t = np.arange(n) / SR
    for X, det in ((L, 0), (R_, .9)):
        st = sum(saw(f + det, s + extra) for f in (311.1, 329.6, 466.2))[:n]
        trem = .55 + .45 * np.sin(2 * np.pi * 4 / b * t)
        X += band(st, 280, 3000) * trem * (.18 + .30 * (t % (b * 16)) / (b * 16))
    x = np.stack([L, R_], 1)
    k = int(extra * SR); y = x[:int(s * SR)].copy(); y[:k] += x[int(s * SR):int(s * SR) + k] * np.linspace(1, 0, k)[:, None]
    ogg('chase_loop', np.tanh(y * .8), .85)

    s = 4.5; t = T(s)                                    # the turn
    scream = sum(band(saw(f * (1 + .012 * np.sin(2 * np.pi * 6.3 * t + i)), s, 4, .012), 400, 6500) for i, f in enumerate((587, 622, 880, 932, 1245, 1319)))
    scream *= np.clip(t / .006, 0, 1) * (np.exp(-t / .9) * .9 + .1 * np.exp(-t / 2))
    hit = modes(s, [33, 49, 66, 98], [.9, .6, .4, .2], [3, 2.2, 1.4, .8]) + band(N(s), 60, 3000) * np.exp(-t / .05) * 1.6
    ogg('sting_reveal', fade(room(np.tanh(scream * .9 + hit), 2., .3, 5000), .001, 1.), .98)
    s = 2.6; t = T(s)
    y = modes(s, [41, 62, 87], [.8, .5, .3], [2, 1.2, .7]) + sum(band(saw(f, s, 3), 300, 2500) for f in (233, 247)) * np.exp(-t / .5) * np.clip(t / .02, 0, 1) * .5
    ogg('sting_small', fade(room(np.tanh(y), 1.6, .35), .002, .8), .8)
    s = 3.; t = T(s)                                     # heartbeat, two beats per loop
    y = np.zeros(len(t))
    for at, a in ((0, 1.), (.26, .7), (1., 1.), (1.26, .7), (2., 1.), (2.26, .7)):
        tt = T(.3); h = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt / .03)) / SR) * np.exp(-tt / .07) * a
        i = int(at * SR); y[i:i + len(h)] += h
    ogg('heart_loop', y, .9)
    for name, cyc, hard in (('breath_loop', 1.05, 1.), ('breath_calm_loop', 3.4, .5)):
        reps = 6 if cyc < 2 else 3; y = np.zeros(int(cyc * reps * SR))
        for r in range(reps):
            for at, ln, f, g in ((0, .40, 1500, .8), (.48, .46, 820, 1.)):
                n = int(ln * cyc * SR); tt = np.linspace(0, 1, n)
                x = (band(rng.standard_normal(n), f * .55, f * 1.7) + .35 * band(rng.standard_normal(n), 2600, 5200)) * np.sin(np.pi * tt ** .7) ** 1.6 * g * rng.uniform(.8, 1.1)
                i = int((r + at) * cyc * SR); y[i:i + n] += x
        ogg(name, y, .5 + .2 * hard)
    s = .9; n = int(s * SR); tt = np.linspace(0, 1, n)
    x = (band(rng.standard_normal(n), 900, 3200) + .5 * band(rng.standard_normal(n), 3000, 7000)) * np.clip(tt / .55, 0, 1) ** 2 * np.clip((1 - tt) / .06, 0, 1) + .25 * band(saw(330 + 90 * tt, s, 2)[:n], 300, 2500) * np.clip((tt - .3) / .4, 0, 1) * np.clip((1 - tt) / .1, 0, 1)
    shot('gasp', x, .7)


if __name__ == '__main__':
    for f in (rain, umbrella, thunder, steps, metal, rope_body, electric, dread):
        f()
    print(len(os.listdir(OUT)), 'files')
