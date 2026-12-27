"""Relief for the boss's armour: every plate gets its own patch on one big sheet, and the ornament is sculpted there as real heights.
The sheet becomes a normal map (which way the metal faces) and a mask (gold, dirt, bare edges), so the light catches every line."""
import numpy as np, subprocess, zlib
pi = np.pi
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def soft(a, s):     # quick blur, s in pixels
    if s <= 0: return a
    n = max(1, int(round(s * .9)));
    for _ in range(3):
        for ax in (0, 1): c = np.cumsum(np.pad(a, [(n + 1, n) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), ax); a = (np.take(c, range(2 * n + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * n - 1), ax)) / (2 * n + 1)
    return a
def noise(X, Y, f, seed):
    r = np.random.default_rng(seed).random((97, 97)); x, y = X * f + 500.3, Y * f + 500.7; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: r[a % 97, b % 97]
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v

class Art:
    """One plate laid flat, in metres. x: 0 in the middle, y: 0 at the bottom edge."""
    def __init__(s, w, h, den, seed):
        s.w, s.h, s.den = w, h, den; s.nx, s.ny = max(8, int(w * den)), max(8, int(h * den)); s.X, s.Y = np.meshgrid((np.arange(s.nx) + .5) / s.nx * w - w / 2, (np.arange(s.ny) + .5) / s.ny * h); s.H = np.zeros((s.ny, s.nx)); s.G = np.zeros_like(s.H); s.rng = np.random.default_rng(seed); s.seed = seed
        s.edge = np.minimum(np.minimum(s.X + w / 2, w / 2 - s.X), np.minimum(s.Y, h - s.Y))
    def raise_(s, z, H, gold): on = H > s.H[z]; s.H[z] = np.where(on, H, s.H[z]); s.G[z] = np.where(on & (H > 2e-4), gold, s.G[z])
    def line(s, P, r0, r1, up, gold=1.):    # a rounded, tapering ridge through points
        P = np.asarray(P, float); n = len(P) - 1
        for i in range(n):
            a, b = P[i], P[i + 1]; ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n; m = ra * 1.05 + 1 / s.den; x0, x1 = min(a[0], b[0]) - m, max(a[0], b[0]) + m; y0, y1 = min(a[1], b[1]) - m, max(a[1], b[1]) + m
            q = (slice(max(0, int(y0 * s.den)), max(0, int(y1 * s.den) + 2)), slice(max(0, int((x0 + s.w / 2) * s.den)), max(0, int((x1 + s.w / 2) * s.den) + 2))); X, Y = s.X[q], s.Y[q]
            if not X.size: continue
            d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / max(d @ d, 1e-12), 0, 1); r = ra + (rb - ra) * t; D = np.hypot(X - a[0] - d[0] * t, Y - a[1] - d[1] * t) / r; s.raise_(q, np.sqrt(np.clip(1 - D * D, 0, 1)) * up * r / r0, gold)
    def border(s, inset=.007, r=.0024, up=.0022, gold=1., sunk=.0012):     # a gold band just inside the edge, the metal inside it lies lower
        s.H += sunk * (1 - ss(inset + r, inset + r * 2.2, s.edge)); b = np.abs(s.edge - inset) < r; s.raise_((slice(None),) * 2, np.where(b, sunk + np.sqrt(np.clip(1 - ((s.edge - inset) / r) ** 2, 0, 1)) * up, 0), gold); return s
    def dots(s, inset=.013, step=.012, r=.0022, up=.0018, gold=1.):
        a, b = s.w / 2 - inset, s.h - inset; pts = [(x, y) for y in (inset, b) for x in np.linspace(-a, a, max(2, int(2 * a / step)))] + [(x, y) for x in (-a, a) for y in np.linspace(inset, b, max(2, int((b - inset) / step)))]
        for p in pts: s.line([p, (p[0], p[1] + 1e-5)], r, r, up, gold)
        return s
    def vine(s, p, ang, length, r=.0032, up=.0030, depth=3, curl=0., gold=1., mirror=True, step=.004, keep=.012):   # thorn branches, the same wood as the crown
        n = max(4, int(length / step)); P = [np.array(p, float)]; a = ang; bend = curl or s.rng.normal() * 4; kids = []
        for i in range(n):
            bend += s.rng.normal() * 5 - bend * .10; a += bend * step; q = P[-1] + step * np.array([np.sin(a), np.cos(a)])
            if abs(q[0]) > s.w / 2 - keep or not keep < q[1] < s.h - keep: break
            P.append(q)
            if depth and i > 2 and s.rng.random() < .15: kids.append((q, a + s.rng.choice([-1, 1]) * s.rng.uniform(.5, 1.15), i / n))
            elif i > 1 and s.rng.random() < .34: d = a + s.rng.choice([-1, 1]) * s.rng.uniform(.6, 1.2); L = r * s.rng.uniform(2, 4.2); s.both([q, q + L * np.array([np.sin(d), np.cos(d)])], r * .55, r * .08, up * .6, gold, mirror)
        if len(P) > 2: s.both(P, r, r * .22, up, gold, mirror)
        for q, d, t in kids: s.vine(q, d, length * s.rng.uniform(.35, .65) * (1.1 - t * .5), r * .68, up * .78, depth - 1, 0, gold, mirror, step, keep)
        return s
    def both(s, P, r0, r1, up, gold, mirror):
        s.line(P, r0, r1, up, gold)
        if mirror: s.line([(-x, y) for x, y in P], r0, r1, up, gold)
    def sun(s, x, y, r):       # the eclipse: a black disc, a gold ring, uneven rays
        D = np.hypot(s.X - x, s.Y - y); A = np.arctan2(s.X - x, s.Y - y); al = (slice(None),) * 2; s.H = np.where(D < r * 1.12, 0, s.H); s.G = np.where(D < r * 1.12, 0, s.G); s.raise_(al, np.sqrt(np.clip(1 - (D / (r * .86)) ** 2, 0, 1)) * r * .16, 0.); s.raise_(al, np.sqrt(np.clip(1 - ((D - r) / (r * .11)) ** 2, 0, 1)) * .0034, 1.)
        for i in range(28): a = i / 28 * 2 * pi; L = r * ([1.75, 1.32, 1.5, 1.26][i % 4]); q = [(x + np.sin(a + .10 * np.sin(t * 5)) * t2, y + np.cos(a + .10 * np.sin(t * 5)) * t2) for t in np.linspace(0, 1, 6) for t2 in [r * 1.12 + (L - r * 1.12) * t]]; s.line(q, r * .055, r * .012, .0022, 1.)
        return s
    def feathers(s, cw=.026, ch=.030, up=.0030, y1=1., y0=0., gold=.0):    # rows of overlapping feathers, each with a spine and barbs
        rows = int(s.h * (y1 - y0) / (ch * .62)) + 2; base = s.H.copy(); out = np.zeros_like(s.H); g = np.zeros_like(s.H)
        for j in range(rows):    # from the bottom up: every row lies over the one below it
            yt = s.h * y0 + (j + 1) * ch * .62; x = s.X / cw + (j % 2) * .5; u = (x - np.floor(x) - .5) * 2; v = (yt - s.Y) / ch; tip = 1 - np.abs(u) ** 1.7 * .62; inside = (v > 0) & (v < tip); t = np.clip(v / tip, 0, 1); z = up * (.30 + .70 * t) * (1 - .35 * u * u) + up * .30 * np.exp(-(u / .10) ** 2) - up * .16 * (np.sin((v * 1.4 + np.abs(u) * .9) * 46) > .3) * (np.abs(u) > .12) * (t < .95); out = np.where(inside, z, out); g = np.where(inside, gold * ((tip - v < .10) | (np.abs(u) < .07)), g)
        on = (s.Y > s.h * y0) & (s.Y < s.h * y1); s.H = np.where(on, np.maximum(base, out), s.H); s.G = np.where(on & (out > base), g, s.G); return s
    def flutes(s, n, up=.0018, gold=0.): z = s.X / s.w * n; f = 1 - np.abs(np.sin(z * pi)); s.H += up * f ** 2.2; s.G = np.maximum(s.G, gold * (f > .90)); return s
    def finish(s, hurt=1.):
        X, Y, sd = s.X, s.Y, s.seed; H = soft(s.H, .7); f = lambda q, k: noise(X, Y, q, sd + k)
        ding = np.zeros_like(H)
        for _ in range(int(26 * hurt * s.w * s.h / .02) + 2): x, y, r = s.rng.uniform(-s.w / 2, s.w / 2), s.rng.uniform(0, s.h), s.rng.uniform(.002, .010); ding += np.exp(-((X - x) ** 2 + (Y - y) ** 2) / r ** 2) * r * s.rng.uniform(.04, .13)
        cuts = np.zeros_like(H)
        for _ in range(int(20 * hurt * s.w * s.h / .02) + 2): x, y, a, L = s.rng.uniform(-s.w / 2, s.w / 2), s.rng.uniform(0, s.h), s.rng.normal() * .7 + .5, s.rng.uniform(.010, .055); c = Art.__new__(Art); c.__dict__.update(w=s.w, h=s.h, den=s.den, X=X, Y=Y, H=cuts, G=np.zeros_like(H)); c.line([(x, y), (x + np.sin(a) * L, y + np.cos(a) * L)], 1.1 / s.den, .5 / s.den, .0006, 0.); cuts = c.H
        ham = (f(70, 1) - .5) * .0009 + (f(24, 2) - .5) * .0020 + (f(230, 3) - .5) * .00016; full = H + ham - ding - cuts * 1.4
        wide = soft(H - ding, .0035 * s.den); hi = np.clip((H - ding - wide) / .0011, -1, 1); chip = 1 - ss(.0010, .0042, s.edge + (f(130, 4) - .5) * .005); wear = np.clip(ss(.18, .8, hi) * (.35 + .9 * f(60, 5)) + chip * .9 + (cuts > 1e-5) * .8, 0, 1); dirt = np.clip(ss(.05, -.55, hi) * 1.0 + ss(.52, .80, f(16, 6) * .65 + f(52, 7) * .35) * .75, 0, 1)
        gold = s.G * (1 - .85 * ss(.62, .74, f(48, 8) * .6 + f(150, 9) * .4))    # the leaf has flaked off in places
        return full, soft(gold, .5), dirt, wear

class Sheet:
    """Packs the plates onto one square texture."""
    def __init__(s, size=2048, den=1500): s.size, s.den, s.items = size, den, {}
    def get(s, key, w, h, draw):
        if key not in s.items: s.items[key] = dict(w=w, h=h, draw=draw)
        return key
    def pack(s):
        pad = 5
        while True:
            x = y = row = pad; ok = True
            for k, it in sorted(s.items.items(), key=lambda q: -min(q[1]['h'], 9)):
                nx, ny = max(8, int(it['w'] * s.den)), max(8, int(it['h'] * s.den))
                if x + nx + pad > s.size: x, y, row = pad, y + row + pad, 0
                it['at'] = (x, y, nx, ny); x += nx + pad; row = max(row, ny)
                if y + ny + pad > s.size or nx + 2 * pad > s.size: ok = False; break
            if ok: break
            s.den *= .97
        s.flat = (.5, (s.size - 3) / s.size); print(f'  relief sheet: {len(s.items)} plates, {s.den:.0f} pixels a metre, {(y + row) / s.size:.0%} full')
    def uv(s, key, u, v): x, y, nx, ny = s.items[key]['at']; return np.stack([(x + .5 + u * (nx - 1)) / s.size, (y + .5 + v * (ny - 1)) / s.size], -1)
    def paint(s, out):
        n = s.size; N = np.full((n, n, 3), 128, 'u1'); N[..., 2] = 255; M = np.zeros((n, n, 3), 'u1'); M[..., 1] = 90
        for i, (k, it) in enumerate(s.items.items()):
            x, y, nx, ny = it['at']; a = Art(it['w'], it['h'], s.den, 100 + zlib.crc32(k.encode()) % 9999); 
            if a.nx != nx or a.ny != ny: a.nx, a.ny = nx, ny
            it['draw'](a); H, G, D, W = a.finish(); gy, gx = np.gradient(H, a.h / a.ny, a.w / a.nx); q = 1 / np.sqrt(1 + gx * gx + gy * gy); tile = np.stack([-gx * q, -gy * q, q], -1); tile = np.round(tile * 127.5 + 127.5).clip(0, 255).astype('u1'); m = np.round(np.stack([G, D, W], -1) * 255).clip(0, 255).astype('u1'); p = 4
            for T, t in ((N, tile), (M, m)): e = np.pad(t, ((p, p), (p, p), (0, 0)), mode='edge'); T[y - p:y + ny + p, x - p:x + nx + p] = e
        for name, T, q in (('normal', N, 90), ('mask', M, 78)): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{n}x{n}', '-i', '-', '-c:v', 'libwebp', '-quality', str(q), '-compression_level', '6', str(out / f'boss_{name}.webp')], input=T.tobytes(), check=True); print(f'  boss_{name}.webp', round((out / f'boss_{name}.webp').stat().st_size / 1e6, 2), 'MB')
