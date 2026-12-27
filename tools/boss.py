"""The Pupil's armour: gothic plate over mail, fitted to the body. tools/people.py runs this. The ornament comes from tools/relief.py."""
import numpy as np
from people import *
from people import Kit, blur, curve, crown, mantle, face, reach, unit, normals, twig, bump, ss, deg, rad, sin, cos, pi, BI, BONES
from relief import Sheet
F = np.array([0, 0, -1.]); UP = np.array([0, 1., 0]); ring = lambda n: np.linspace(-pi, pi, n)
ridge = lambda U, n: (1 - np.abs(np.sin(U * n))) ** 1.6       # sharp gothic flutes

# ---- what is hammered into each kind of plate
def thorns(a, m=3, r=.0042, dots=True, y=.0, len_=.9):
    a.border(.0075, .0026, .0026)
    if dots: a.dots(.0145, .015, .0019, .0016)
    for i in range(m): t = (i + .6) / m; a.vine((a.w * .40 * t, a.h * y + .018 + .02 * i), (-.5 + t) * .9, a.h * len_, r * (1.15 - .3 * t), .0038, 3)
def chest(a):
    a.border(.0085, .0032, .0030); a.dots(.0165, .016, .0022, .0018); c = a.h * .60
    for i, g in enumerate((.25, .7, 1.2, 1.75, 2.3)): a.vine((np.sin(g) * .046, c - np.cos(g) * -.046), g, .22 - i * .015, .0046, .0042, 3, keep=.020)
    for i, x in enumerate((.012, .045, .085)): a.vine((x, .022), .15 + i * .25, .13, .0040, .0038, 3, keep=.020)
    a.sun(0, c, .034)
def feather(a, gold=.9): a.feathers(.024, .030, .0032, gold=gold); a.border(.0065, .0024, .0026, sunk=0)
def quill(a):     # one long feather
    X, Y = a.X / (a.w / 2), a.Y / a.h; al = (slice(None),) * 2; b = np.sin((a.Y * 1.0 + np.abs(a.X) * 1.3) * 2 * pi / .0085); a.H += .0011 * b * (np.abs(X) > .10) + .0016 * (1 - X * X); a.raise_(al, np.sqrt(np.clip(1 - (a.X / (.0036 * (.35 + .65 * Y))) ** 2, 0, 1)) * .0034 + .0012, 1.); a.border(.0045, .0020, .0018, sunk=0)
def lame(a): a.border(.0055, .0021, .0020, sunk=.0005); a.vine((.004, a.h * .5), pi / 2 - .1, a.w * .45, .0025, .0024, 2, step=.003, keep=.009)
def fan(a): a.H += .0022 * (1 - np.abs(np.sin(a.X / a.w * 7 * pi))) ** 2; a.border(.0055, .0022, .0022, sunk=0)
def plain(a): a.border(.005, .0018, .0014, 0., .0004)

class Smith:
    def __init__(s, K): s.K, s.M, s.sheet, s.at = K, K.M, Sheet(), []; s.M.sheet = s.sheet
    def note(s, i, P, key, draw):
        w = np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).mean(); h = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).mean(); s.sheet.get(key, w, h, draw); u, v = np.meshgrid(np.linspace(0, 1, P.shape[0]), np.linspace(0, 1, P.shape[1]), indexing='ij'); s.at.append((i, key, u.ravel(), v.ravel()))
    def plate(s, key, draw, *a, **o): i = len(s.M.parts); o.setdefault('rim', 'gold'); o.setdefault('skin', 'iron'); P, D = s.M.plate('plate', *a, **o); s.note(i, P, key, draw); return P
    def limb(s, key, draw, tree, top, bot, fwd, u, s0, s1, off, w, **o): W = w if not isinstance(w, dict) else s.M.w(1, **w)[0]; return s.plate(key, draw, tree, top, top - bot, fwd, u, -np.broadcast_to(np.asarray(s1, float), len(u)), -np.broadcast_to(np.asarray(s0, float), len(u)), off, W, **o)
    # a free-standing piece: P is a grid of points, out points away from the body
    def panel(s, key, draw, P, W, out, two=.0045, rim='gold', rimr=.0028, edge=True):
        nu, nv = P.shape[:2]; idx = np.arange(nu * nv).reshape(nu, nv); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); W = np.broadcast_to(W, (nu, nv, len(BONES))); n = normals(P.reshape(-1, 3), q)
        if (n @ np.asarray(out, float) if np.ndim(out) == 1 else (n * np.asarray(out).reshape(-1, 3)).sum(1)).mean() < 0: P, W = P[::-1], W[::-1]; n = normals(P.reshape(-1, 3), q)
        V = P.reshape(-1, 3); w = W.reshape(-1, len(BONES)); i = len(s.M.parts); s.M.add('plate', V, q, w); s.note(i, P, key, draw); s.M.add('iron', V - n * two, q[:, ::-1], w)
        if edge:
            N = n.reshape(nu, nv, 3); loop = [(i_, 0) for i_ in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + [(i_, nv - 1) for i_ in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)]; pts, ws = [], []
            for i_, j in loop:
                p = P[i_, j] - N[i_, j] * two * .5
                if not pts or np.linalg.norm(p - pts[-1]) > .0035: pts.append(p); ws.append(W[i_, j])
            s.M.cord(rim, np.array(pts), rimr, np.array(ws), closed=True, n=5)
        return P
    def leaf(s, key, draw, root, along, out, L, w, W, bend=0., cup=.18, nu=9, nv=12, keel=.10, tip=1.9, **o):    # a long pointed blade: a feather, a petal
        along = unit(np.asarray(along, float)); out = np.asarray(out, float); out = unit(out - along * (out @ along)); side = np.cross(along, out); x = np.linspace(-1, 1, nu); P = np.zeros((nu, nv, 3))
        for j, d in enumerate(np.linspace(0, .985, nv)):
            hw = w * (.72 + .55 * d) * (1 - d ** tip) ** .62 / 1.02
            for i in range(nu): P[i, j] = root + along * L * d + out * (bend * L * d * d - cup * w * x[i] ** 2 * (1 - d * .5) + keel * w * (1 - abs(x[i]))) + side * hw * x[i]
        return s.panel(key, draw, P, W, out, **o)
    def done(s):
        s.sheet.pack(); s.M.flat = np.array(s.sheet.flat)
        for i, key, u, v in s.at: s.M.uvs[i] = s.sheet.uv(key, u, v)

def boss(b):
    K = Kit(b); M, J, k = K.M, K.J, K.k; T = Smith(K); g = 'gold'; W = M.w; w1 = lambda **n: M.w(1, **n)[0]; A = lambda y=0: np.array([0, K.yc + y, K.zc]); cusp = lambda u, w=.35: np.exp(-(np.asarray(u) / w) ** 2)
    # ---- padding and mail underneath
    legs = K.col('hips', 'thR', 'thL', 'shR', 'shL', 'ftR', 'ftL') > .45; legs &= (b.v[:, 1] > J['anR'][1] + .02) & (b.v[:, 1] < K.waist + .03); v, f, e, ids = cut(b, legs, .006 * k); v, f = drape('boss_legs', b, v, f, np.where(e, 1., 0.), let=.10, keep=.4); lw = b.nearest(v, K.arms < .5); M.add('cloth', v, f, lw); A1 = (v, f, lw)
    top = (b.v[:, 1] > b.hips[1] - .02) & (b.w[:, BI['head']] < .4) & (K.col('handR', 'handL') < .5); v, f, e, ids = cut(b, top, .007 * k); v, f = drape('boss_top', b, v, f, np.where(e, 1., 0.), let=.07, keep=.45); tw = b.nearest(v, K.col('thR', 'thL') < .5); M.add('mail', v, f, tw); K.wear(A1, (v, f, tw)); K.gloves('leather'); K.shoes('leather')
    def skirt(a, d): h = np.clip(d, 0, 1) * .74; r = ss(-.35, .35, sin(a)); return w1(hips=1 - h, thR=h * r, thL=h * (1 - r))
    u = np.linspace(0, 2 * pi, 72, endpoint=False); wsk = np.array([[skirt(a, d) for d in np.linspace(1, 0, 15)] for a in u])
    M.plate('mail', K.torso, A(), UP, F, u, b.hips[1] - (.30 + .07 * np.abs(sin(u * 5)) ** .6) * k - K.yc, b.hips[1] + .06 * k - K.yc, .008, wsk, nv=15, wrap=True, soft=(5, 2), shape=lambda U, v, S: (1 - v) * (.034 + .012 * sin(U * 11)), rim='mail', rimr=.004)
    # ---- the chest: pinched hard at the waist, a sharp keel, flutes that spread like a hand
    wy = K.waist - K.yc; pinch = lambda S: -.010 * k * bump(S, wy + .02 * k, .07 * k)
    def cuirass(key, draw, fwd, off, keel, n):
        u = deg(-98, 98, n); a = np.abs(np.degrees(u)); hi = rad((44 + 15 * ss(12, 42, a)) * (1 - ss(60, 82, a)) + 5) * .16 * k; lo = wy - .02 * k - .035 * k * np.exp(-(a / 34) ** 2); T.plate(key, draw, K.torso, A(), UP, fwd, u, lo, hi, off, w1(chest=.88, mid=.12), nv=36, R0=.16 * k, soft=(2.6, 2.2), rimr=.0050 * k, thick=.006, shape=lambda U, v, S: pinch(S) + keel * (1 - np.clip(np.abs(U) / .42, 0, 1)) ** 1.5 * ss(.0, .3, v) * (1 - ss(.75, 1., v)) + .010 * k * bump(np.abs(U), .66, .34) * bump(v, .58, .22) + .006 * k * ridge(U, 5) * (1 - ss(.05, .5, v)) + .010 * k * ss(.93, 1, v))
    cuirass('breast', chest, F, .013 * k, .026 * k, 71); cuirass('back', lambda a: thorns(a, 4, .0048), -F, .010 * k, .008, 53)
    u = deg(-92, 92, 57); T.plate('belly', lambda a: thorns(a, 4, .0034, y=.02, len_=.75), K.torso, A(), UP, F, u, wy - .045 * k - .035 * k * cusp(u, .5), wy + (.045 + .150 * cusp(u, .30) + .035 * cusp(np.abs(u) - .95, .22)) * k, .023 * k, w1(chest=.6, mid=.4), nv=18, R0=.16 * k, soft=(2, 2), rimr=.0044 * k, shape=lambda U, v, S: pinch(S) + .018 * k * (1 - np.clip(np.abs(U) / .3, 0, 1)) ** 1.5 + .008 * k * ridge(U, 6) * (.3 + .7 * v))
    # ---- hoops round the hips, then two rows of steel petals
    u = ring(65)
    for i in range(4): y = K.waist - .026 * k - i * .034 * k; T.plate('hoop', lame, K.torso, A(), UP, F, u, y - .050 * k - K.yc - .016 * k * np.abs(np.sin(u * 3)) ** 1.5, y - K.yc, (.010 + i * .0060) * k, w1(hips=[.45, .7, .9, 1][i], mid=[.55, .3, .1, 0][i]), nv=6, soft=(3, 1), shape=lambda U, v, S: (1 - v) ** 2 * .012 * k + pinch(S) * .5, rimr=.0032 * k, rims='v')
    def petal(key, a, y0, L, w, off, flare):
        nu, nv = 11, 15; x = np.linspace(-1, 1, nu); P = np.zeros((nu, nv, 3)); wv = np.zeros((nu, nv, len(BONES))); O = np.zeros((nu, nv, 3)); r0 = max(reach(K.torso, (0, y0 - q, K.zc), (sin(a), 0, -cos(a)), none=.12) for q in (0, .05 * k, .10 * k))
        for j, d in enumerate(np.linspace(0, .985, nv)):
            hw = w * (.78 + .75 * d) * (1 - d ** 1.9) ** .85; r = r0 + off + flare * d * (1 - .35 * d) + .012 * k * bump(d, 1, .2)
            for i in range(nu): t = a + hw * x[i] / r; q = r + .014 * k * (1 - abs(x[i])); O[i, j] = (sin(t), 0, -cos(t)); P[i, j] = O[i, j] * q + [0, y0 - L * d, K.zc]; wv[i, j] = skirt(t, d * L / (.50 * k))
        T.panel(key, feather if key == 'petal2' else lambda q: thorns(q, 2, .0036, dots=False), P, wv, O, rimr=.0034 * k)
    hy = K.waist - .120 * k
    for a in (62, 100, 138): [petal('petal2', rad(q * a), hy + .012 * k, .480 * k, .082 * k, .016 * k, .100 * k) for q in (1, -1)]
    for a in (42, 81, 119, 158): [petal('petal1', rad(q * a), hy + .022 * k, .320 * k, .074 * k, .034 * k, .105 * k) for q in (1, -1)]
    # ---- legs and arms
    for S, q in (('R', 1), ('L', -1)):
        th, kn, an, to, sh, el, wr = [J[n + S] for n in ('hip', 'kn', 'an', 'to', 'sh', 'el', 'wr')]; Lt, Ls, Lu, Lf = [np.linalg.norm(x - y) for x, y in ((th, kn), (kn, an), (sh, el), (el, wr))]; out = np.array([q, 0, 0.]); Lg = K.leg[S]; Am = K.arm[S]; f = unit(F * .94 + out * .30); half = {'th' + S: .5, 'sh' + S: .5}
        u = deg(-128, 128, 37); T.limb('thigh', lambda a: thorns(a, 4), Lg, th, kn, f, u, .09 * k, Lt - (.070 - .020 * cusp(u, .5)) * k, .007 * k, {'th' + S: 1}, nv=20, soft=(2, 2), rimr=.0034 * k, shape=lambda U, v, _: .016 * k * (1 - np.clip(np.abs(U) / .5, 0, 1)) ** 1.4 + .005 * k * ridge(U, 4) * v + .014 * k * (1 - ss(0, .16, v)))
        for d0, d1, oo, m in ((.088, .036, .020, .2), (-.020, -.074, .018, .8)): u = deg(-104, 104, 27); T.limb('kneelame', lame, Lg, th, kn, F, u, Lt - d0 * k, Lt - d1 * k + (.014 * k * cusp(u, .3)) * (1 if m > .5 else 0), oo * k, {'th' + S: 1 - m, 'sh' + S: m}, nv=5, soft=(2, 1), rims='vV', rimr=.0024 * k, shape=lambda U, v, _: .010 * k * bump(U, 0, .16))
        u = ring(29); T.plate('knee', lambda a: feather(a, .5), Lg, kn + [0, 0, .010], F, UP, u, .10 * k * rad(26 - 8 * np.abs(cos(u)) ** 6), .10 * k * rad(88), .026 * k, w1(**half), R0=.10 * k, nv=9, far=.125 * k, soft=(1, 1), rims='v', rimr=.0034 * k, shape=lambda U, v, _: .030 * k * v ** 2.2 + .008 * k * bump(np.abs(cos(U)), 1, .10) * (1 - v))
        def wing(key, at, o, back, up, r0, r1, wt, lift, sp=78, n=7):      # a scalloped steel fan at the side of a joint
            nu, nv = n * 6 + 1, 8; P = np.zeros((nu, nv, 3)); o, back, up = unit(o), unit(back), unit(up)
            for i, t in enumerate(np.linspace(-1, 1, nu)):
                sc = abs(sin((t + 1) / 2 * pi * n)) ** .55; R = r1 * (.80 + .20 * sc) * (1 - .22 * t * t)
                for j, d in enumerate(np.linspace(0, 1, nv)): r = r0 + (R - r0) * d; P[i, j] = at + (back * cos(rad(sp) * t) + up * sin(rad(sp) * t)) * r + o * (lift * (1 - (1 - d) ** 2) * .5 + lift * .8 * d ** 3 + .005 * k * sc * d)
            T.panel(key, fan, P, wt, o, two=.0035, rimr=.0024 * k)
        side = reach(Lg, kn, out, .15, .05); wing('kneewing', kn + out * (side + .012 * k) - F * .0, out, -F * .9 + F * .0, UP, .016 * k, .112 * k, w1(**half), .032 * k)
        u = deg(-98, 98, 31); T.limb('shin', lambda a: thorns(a, 4, .0044), Lg, kn, an, F, u, (.050 - .050 * cusp(u, .36)) * k, Ls - (.012 + .010 * (1 - cos(u))) * k, .009 * k, {'sh' + S: 1}, nv=26, soft=(1.6, 2), rimr=.0036 * k, shape=lambda U, v, _: .020 * k * (1 - np.clip(np.abs(U) / .46, 0, 1)) ** 1.3 + .013 * k * ss(.86, 1, v) + .012 * k * (1 - ss(0, .10, v)))
        T.limb('calf', lambda a: feather(a, .35), Lg, kn, an, -F, u, .065 * k, Ls - .02 * k, .006 * k, {'sh' + S: 1}, nv=20, soft=(1.6, 2), rimr=.0028 * k, shape=lambda U, v, _: .006 * k * bump(U, 0, .12) + .012 * k * (1 - ss(0, .12, v)))
        toe = to + unit(to - an) * np.array([1, 0, 1]) * .100 * k; toe[1] = .022; heel = an * [1, 0, 1] + [0, .045 * k, 0]; heel = heel - unit(toe - heel) * .02; Lft = np.linalg.norm(toe - heel)
        for i in range(7): u = deg(-104, 104, 23); s0 = Lft * (.10 + i * .122); T.limb('foot', plain, K.foot[S], heel, toe, UP, u, s0, s0 + Lft * .165 + .012 * k * cusp(u, .3), (.010 - i * .0008) * k, {'ft' + S: 1} if i < 5 else {'toe' + S: 1}, nv=5, soft=(2, 1), rims='v', rimr=.0022 * k, shape=lambda U, v, _, i=i: .013 * k * (1 - np.clip(np.abs(U) / .5, 0, 1)) + (1 - v) ** 2 * .004)
        T.plate('heel', lambda a: thorns(a, 2, .0030, dots=False), K.foot[S], an * [1, 0, 1] + [0, .010, .012], UP, -F, deg(-104, 104, 25), .004, (.085 + .035 * cusp(deg(-104, 104, 25), .5)) * k, .007 * k, w1(**{'ft' + S: 1}), nv=9, soft=(2, 1.5), rimr=.0026 * k, shape=lambda U, v, _: .010 * k * bump(U, 0, .15) * (1 - v))
        # shoulder: a deep cap and lames that end in points. The left one is a size bigger
        big = 1.22 if S == 'L' else 1.; ax = unit(unit(sh - el) * .8 + np.array([-q * .25, .75, 0])); o = unit(out + [0, .55, 0]); at = sh + np.array([-q * .012, -.012, 0]) * k
        for i in range(5, 0, -1): s0 = (-.004 + i * .031) * k * big; m = i / 5; u = deg(-124 + i * 6, 124 - i * 6, 35); T.plate('shoulderlame', lame, Am, at, ax * (1 - m * .8) + unit(sh - el) * m * .8, o, u, -s0 - (.036 + .030 * cusp(u, .42)) * k, -s0 + .010 * k, (.034 * big - i * .0030) * k, w1(**{'clav' + S: .5 - m * .5, 'ua0' + S: .5, 'ua1' + S: m * .5}), nv=7, soft=(2, 1), rims='uvU', rimr=.0034 * k, shape=lambda U, v, _: (1 - v) ** 2 * .017 * k + .012 * k * (1 - np.clip(np.abs(U) / .35, 0, 1)))
        u = deg(-132, 132, 41); T.plate('shoulder' + S, lambda a: thorns(a, 5, .0044), Am, at, ax, o, u, (-.020 - .026 * cusp(u, .42)) * k * big, .11 * k * rad(60 + 14 * cos(u)), .040 * k * big, w1(**{'clav' + S: .62, 'ua0' + S: .38}), R0=.11 * k, nv=15, soft=(2.4, 2), rimr=.0046 * k, shape=lambda U, v, _: .020 * k * (1 - np.clip(np.abs(U) / .4, 0, 1)) ** 1.3 * (1 - v * .6) + .006 * k * ridge(U, 4) * v + (1 - v) ** 3 * .016 * k)
        u = ring(35); T.limb('upperarm', lambda a: thorns(a, 3, .0034), Am, sh, el, out, u, .13 * k, Lu - .055 * k, .007 * k, {'ua1' + S: 1}, nv=11, soft=(2, 1.5), rims='vV', rimr=.0028 * k, shape=lambda U, v, _: .008 * k * bump(U, 0, .2) + .010 * k * (1 - ss(0, .2, v)))
        eo = unit(el - (sh + wr) / 2); hf = {'ua1' + S: .5, 'fa0' + S: .5}; u = ring(27); T.plate('elbow', lambda a: feather(a, .5), Am, el - eo * .02 * k, eo, unit(sh - el), u, .08 * k * rad(18), .08 * k * rad(88), .018 * k, w1(**hf), R0=.08 * k, nv=9, far=.12 * k, soft=(1, 1), rims='v', rimr=.0030 * k, shape=lambda U, v, _: .030 * k * v ** 2.4)
        no = unit(np.cross(sh - el, wr - el)); no = no if no @ out > 0 else -no; wing('elbowwing', el + no * (reach(Am, el, no, .12, .04) + .010 * k), no, -eo, unit(sh - wr), .012 * k, .092 * k, w1(**hf), .030 * k, 74, 5)
        u = ring(33); T.limb('forearm', lambda a: thorns(a, 4, .0036), Am, el, wr, eo, u, (.045 - .018 * cusp(u, .4)) * k, Lf - .045 * k, .006 * k, K.along(33, 16, {'fa1' + S: 1}, {'fa0' + S: 1}), nv=16, soft=(1.6, 2), rims='vV', rimr=.0032 * k, shape=lambda U, v, _: .013 * k * (1 - np.clip(np.abs(U) / .5, 0, 1)) + .010 * k * ss(.8, 1, v))
        T.limb('cuff', lambda a: (a.flutes(12, .0018), thorns(a, 3, .0028, dots=False)), Am, el, wr, eo, u, Lf - (.105 + .050 * cusp(np.abs(u) - 0, .5) + .012 * np.abs(sin(u * 6))) * k, Lf + .006 * k, .010 * k, {'fa1' + S: .75, 'hand' + S: .25}, nv=13, soft=(1.4, 1), rims='vV', rimr=.0036 * k, shape=lambda U, v, _: v ** 1.7 * .034 * k + (1 - ss(0, .12, v)) * .006 * k + .004 * k * ridge(U, 6) * v)
        z = 'r' if S == 'R' else 'l'; fw, pl, ac = b.t['fwd_' + z], b.t['palm_' + z], b.t['grip_' + z]; back = -pl; c = wr * .45 + (b.j[f'middle_01_{z}'] + b.j[f'ring_01_{z}']) / 2 * .55; u = deg(-78, 78, 17)
        for i in range(3): T.plate('handlame', plain, K.hand[S], c + pl * .004, -fw, back, u, (-.044 + (2 - i) * .024) * k, (-.010 + (2 - i) * .024) * k, (.0070 + i * .0016) * k, w1(**{'hand' + S: 1}), nv=4, soft=(2, 1), rims='v', rimr=.0020 * k, R0=1., shape=lambda U, v, _: .004 * k * ridge(U, 2.2))
        for n in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for i in range(1 if n == 'thumb' else 0, 3):
                p0, p1 = b.ph[z, n, i]; d = unit(p1 - p0); bk = unit(np.cross(d, ac) * (1 if S == 'R' else -1)) if n != 'thumb' else unit(np.cross(d, back)); bk = bk if n == 'thumb' or bk @ (p0 + p1 - 2 * b.j['grip_' + z]) > 0 else -bk; L_ = np.linalg.norm(p1 - p0); M.plate('iron', K.hand[S], p0, -d, bk, deg(-78, 78, 7), -L_ * 1.02, L_ * .06, .0032 * k, w1(**{'hand' + S: 1}), nv=5, soft=(1, .8), shape=lambda U, v, _: .0040 * k * v ** 2 + .0022 * k * bump(U, 0, .3), rims='V', rimr=.0013, R0=1., thick=.0015, rim=g if i == 0 else 'iron')
    # ---- neck, face, helm
    nk = b.j['neck_01']; hd = b.j['head']; ax = unit(hd - nk); u = ring(45)
    for i in range(5): s0 = (-.055 + i * .026) * k; T.plate('collar', lame, K.headt, nk, ax, F, u, s0 - .008 * k - .010 * k * cusp(u, .3), s0 + .028 * k, (.050 - i * .010) * k if i < 2 else (.032 - (i - 2) * .005) * k, w1(chest=[1, .8, .4, .15, 0][i], neck=[0, .2, .6, .85, 1][i]), nv=5, soft=(4, 1), shape=lambda U, v, _: (1 - v) ** 2 * .009 * k, rims='V' if i == 4 else 'v', rimr=.003 * k, R0=1.)
    m = K.col('head', 'neck') > .3; v, f, e, ids = cut(b, m, 0); v = relax(v, f, 40, .6, e); v += normals(v, f) * (.010 + .016 * ss(.2, .8, b.w[ids, BI['neck']]))[:, None] * k; hw = b.w[ids, BI['head']][:, None]; v = hd + (v - hd) * (1 - .13 * hw); shut = ~((v[:, 2] < hd[2] - .030 * k) & (v[:, 1] > hd[1] - .050 * k)); f = f[shut[f].any(1)]; v[~shut, 2] += .02 * k; M.add('mail', v, f, b.w[ids])
    face(M, b, K); helm(T, M, b, K)
    # ---- belts, and what hangs from them
    wb = w1(hips=.6, mid=.4); u = np.linspace(0, 2 * pi, 60, endpoint=False); M.plate('leather', K.torso, A(), UP, F, u, wy - .062 * k, wy - .010 * k, .040 * k, wb, nv=7, wrap=True, soft=(6, 1), shape=lambda U, v, S: .003 * k * np.abs(sin(v * pi * 2)), rim=g, rimr=.0034 * k)
    tilt = .045 * k * sin(u + .5); pr = M.plate('leather', K.torso, A(), UP, F, u, wy - .130 * k + tilt, wy - .100 * k + tilt, .052 * k, w1(hips=1), nv=5, wrap=True, soft=(6, 1), rim=g, rimr=.0028 * k)[0]
    u = deg(-25, 25, 21); T.plate('buckle', lambda a: a.border(.005, .002, .002).sun(0, a.h * .52, .019), K.torso, A(), UP, F, u, wy - .075 * k - .050 * k * cusp(u, .2), wy + .020 * k + .025 * k * cusp(u, .16), .054 * k, wb, nv=9, soft=(3, 2), rimr=.0042 * k, shape=lambda U, v, S: .012 * k * bump(U, 0, .2) * bump(v, .55, .4))
    rng = np.random.default_rng(4)
    for i0, i1, sag in ((8, 20, .075), (20, 30, .055), (40, 53, .085)):      # chains between points on the lower belt
        a, c = pr[i0, 2], pr[i1 % 60, 2]; o = unit((a + c) / 2 * [1, 0, 1]); n = int(np.linalg.norm(a - c) / (.0125 * k)) + 5; t = np.linspace(0, 1, n); C = a + (c - a) * t[:, None] + (o * .030 * k)[None] * sin(t * pi)[:, None] - UP * (sag * k * 4 * t * (1 - t))[:, None]; tg = unit(np.gradient(C, axis=0)); aw = np.arctan2((a + c)[0], -(a + c)[2])
        for i in range(n): x = unit(np.cross(tg[i], o)); x = x if i % 2 else o; r = np.linspace(0, 2 * pi, 8, endpoint=False); M.cord(g if i % 5 == 0 else 'iron', C[i] + (cos(r)[:, None] * tg[i] * .0095 + sin(r)[:, None] * x * .0055) * k, .0019 * k, np.repeat(skirt(aw, sag)[None], 8, 0), closed=True, n=4)
    mantle(M, b, K, 4300, 1.22, 1.06); crown(M, b)
    # ---- the left shoulder: what is left of a golden wing
    sh = J['shL']; wt = w1(clavL=.66, ua0L=.34)
    for i, (a, L, w, bk) in enumerate(((82, .33, .036, .62), (64, .46, .042, .50), (47, .43, .044, .42), (30, .36, .042, .34), (13, .28, .040, .28), (-4, .20, .036, .22))): d = np.array([-cos(rad(a)), sin(rad(a)), bk]); T.leaf('quill', quill, sh + np.array([-.046 - .009 * i, .066 - .016 * i, .018 - .005 * i]) * k, d, np.array([-sin(rad(a)) * .7, cos(rad(a)) * .7, -.75]), L * k * 1.05, w * k, wt, bend=-.16, nv=16, rimr=.0026 * k)
    T.done(); return M

def helm(T, M, b, K):    # a tall swept helm: pointed arch round the face, a keel over the top, steel feathers lying back from the temples
    k = b.k; z = FACE / .88; hd = b.j['head']; w = M.w(1, head=1)[0]; m = np.concatenate([p[1] for p in M.parts if p[0] == 'mask']) - hd; X, Z0, top = np.abs(m[:, 0]).max() + .010, m[:, 2].min(), m[:, 1].max(); c = np.array([0, .035, .020]) * z; rx, rf, rb, ry = X, -Z0 + .016 * z, .128 * z, top + .020 * z
    a = rad(np.r_[-np.r_[np.linspace(0, 36, 13), np.linspace(38, 66, 18), np.linspace(70, 180, 24)][::-1][:-1], np.r_[np.linspace(0, 36, 13), np.linspace(38, 66, 18), np.linspace(70, 180, 24)]]); nu, nv = len(a), 30; Aa = np.abs(np.degrees(a)); P = np.zeros((nu, nv, 3)); O = np.zeros_like(P)
    low = top - .014 * z + .010 * z * np.exp(-(Aa / 7) ** 2) - .030 * z * ss(10, 38, Aa); low = low * (1 - ss(38, 56, Aa)) + z * (-.122 - .040 * np.exp(-((Aa - 58) / 11) ** 2) + .034 * ss(76, 112, Aa) - .050 * ss(125, 180, Aa)) * ss(38, 56, Aa)
    for i, t in enumerate(a):
        A_ = Aa[i]
        for q in range(nv):
            v = q / (nv - 1); y = c[1] + ry - (c[1] + ry - low[i]) * v ** 1.35; h = np.clip((y - c[1]) / ry, 0, 1); r = max(1 - h ** 2.0, 0) ** .56; d = max(0, c[1] - y); fl = 1 + 1.5 * d * ss(105, 180, A_) + .30 * (d / .1) ** 2 * .22 * ss(120, 180, A_) - .75 * d * ss(100, 60, A_) * ss(40, 60, A_); rz = rf if A_ < 90 else rb * (1 + .16 * ss(.15, .8, h) * ss(120, 180, A_))
            keel = 1 + .060 * (1 - np.clip(A_ / 11, 0, 1)) * ss(.5, 1, h) + .07 * np.clip(1 - (180 - A_) / 14, 0, 1) + .040 * bump(A_, 37, 6) * ss(.1, .5, v) + .020 * ridge(t * 1., 7) * ss(70, 95, A_) * ss(.2, .6, v) * (1 - ss(.80, 1., h)) + .05 * bump(y, low[i] + .005, .010) * (A_ < 42); O[i, q] = (sin(t), .3, -cos(t)); P[i, q] = hd + [sin(t) * rx * r * fl * keel, y, c[2] - cos(t) * rz * r * fl * keel]
    def art(s):
        s.border(.006, .0024, .0026, sunk=.0008)
        for t in (.12, .20, .29): s.vine((s.w * t, s.h * .06), .1, s.h * .9, .0034, .0032, 3)
    T.panel('helm', art, P[:, ::-1], w, O[:, ::-1], rimr=.0036, edge=False); M.cord('gold', P[:, -1], .0038, np.repeat(w[None], nu, 0), closed=False)
    # lobster tail over the nape
    for i in range(3):
        t = rad(np.linspace(104, 256, 29)); n = 6; Q = np.zeros((29, n, 3)); R = np.zeros_like(Q)
        for j, d in enumerate(np.linspace(0, 1, n)): r = (1.10 + .13 * i + .10 * d) * np.array([rx, rb]); y = -.128 * z - i * .024 * z - d * .034 * z; Q[:, j] = np.stack([sin(t) * r[0], y - .016 * z * np.exp(-((t - pi) / .3) ** 2) * d, c[2] - cos(t) * r[1] * 1.10], 1) + hd; R[:, j] = np.stack([sin(t), 0 * t, -cos(t)], 1)
        T.panel('nape', lame, Q[:, ::-1], M.w(1, head=[.8, .5, .25][i], neck=[.2, .5, .75][i])[0], R[:, ::-1], rimr=.0026)
    # the keel, a gold line from brow to nape
    n = 44; t = np.linspace(-1.0, 2.15, n); H = .034 * z * np.sin(np.clip((t + 1.0) / 3.15, 0, 1) * pi) ** .7 * (1 + .9 * ss(.2, 1.8, t)); rr = np.where(t < 0, rf, rb * 1.13); mid = np.stack([0 * t, c[1] + ry * np.clip(cos(t), -.25, 1) * 1.0, c[2] + rr * sin(t) * 1.05], 1); out = unit(np.stack([0 * t, cos(t) / ry, sin(t) / rr], 1)); C = np.stack([mid - out * .008 + [.012, 0, 0], mid + out * H[:, None] * .5 + [.0045, 0, 0], mid + out * H[:, None], mid + out * H[:, None] * .5 - [.0045, 0, 0], mid - out * .008 - [.012, 0, 0]], 1) + hd
    nq = np.arange(n * 5).reshape(n, 5); M.add('iron', C.reshape(-1, 3), np.stack([nq[:-1, :-1], nq[:-1, 1:], nq[1:, 1:], nq[1:, :-1]], -1).reshape(-1, 4), np.repeat(w[None], n * 5, 0)); M.cord('gold', hd + mid + out * H[:, None], .0032, np.repeat(w[None], n, 0))
    for s in (1, -1):
        for i, (y, el, L, wd) in enumerate(((.012, 6, .115, .020), (.040, 20, .150, .022), (.068, 34, .165, .022), (.096, 50, .150, .020))): d = np.array([s * .30, sin(rad(el)), cos(rad(el))]); T.leaf('plume', quill, hd + np.array([s * (rx * .985 - .008 * (i - 1) ** 2 * .6), y * z, (.004 + .010 * i) * z]), d, np.array([s, .10, -.25]), L * z, wd * z, w, bend=.05, cup=.25, nv=13, nu=7, rimr=.0019)
from people import FACE, cut, drape, relax
