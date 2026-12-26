"""Makes the two fighters: MakeHuman bodies, with cloth and armour cut to fit them.  Writes src/people.bin

Needs Blender's Python with MakeHuman (MPFB), as WASD Engine installs it:
  ~/.wasdengine/blender/runtime/<version>/python/python.exe tools/people.py [--preview]
Everything here is in the game's axes: x right, y up, -z forward, metres."""
import sys, os, json, struct, time, zlib, pathlib, importlib.util, tempfile
os.environ.setdefault('BLENDER_USER_RESOURCES', tempfile.mkdtemp(prefix='pupil_blender_'))
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parent.parent; CACHE = ROOT / 'shots/people'; CACHE.mkdir(parents=True, exist_ok=True)
rad, sin, cos, pi = np.radians, np.sin, np.cos, np.pi
flip = lambda a: np.stack([-a[:, 0], a[:, 2], a[:, 1]], 1)      # Blender's axes <-> the game's
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
bump = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
SIDE = ['clav', 'ua0', 'ua1', 'fa0', 'fa1', 'hand', 'th', 'sh', 'ft', 'toe']; BONES = ['hips', 'mid', 'chest', 'neck', 'head'] + [n + s for s in 'RL' for n in SIDE]; BI = {n: i for i, n in enumerate(BONES)}
MATS = ['skin', 'plate', 'fur', 'gold', 'steel', 'iron', 'leather', 'wool', 'cloth', 'mail', 'mask', 'eye']

def start():
    H = pathlib.Path.home() / '.wasdengine/game-addons'; bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.extensions.repos.new(name='wasd', module='wasd', custom_directory=str(H / 'blender')); bpy.ops.preferences.addon_enable(module='bl_ext.wasd.mpfb')
    sp = importlib.util.spec_from_file_location('wasd_setup', H / 'blender/.wasd-setup/mpfb/setup.py'); s = importlib.util.module_from_spec(sp); sp.loader.exec_module(s); s.setup('bl_ext.wasd.mpfb', str(H / 'blender-assets/mpfb')); import wasd_mpfb; return wasd_mpfb

class Body:
    """A MakeHuman body as plain arrays, its hands closed around a grip."""
    def __init__(s, mpfb, size, **kw):
        b = mpfb.human(quality='game', cc0=True, hair=False, outfit=[], **kw); me = b.data; n = 13380; v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); s.v = flip(v.reshape(-1, 3)[:n]).astype(float)
        s.f = np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 4 and max(p.vertices) < n]); uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); s.uv = np.zeros((n, 2)); 
        for p in me.polygons:
            for l in p.loop_indices:
                q = me.loops[l].vertex_index
                if q < n: s.uv[q] = uv[l]
        s.j = {q.name: flip(np.array([q.head_local[:]]))[0] for q in b.parent.data.bones}; s.t = {q.name: flip(np.array([q.tail_local[:]]))[0] for q in b.parent.data.bones}
        names = [g.name for g in b.vertex_groups]; s.raw = {q: np.zeros(n) for q in s.j}; s.groups = {g: np.zeros(n) for g in ('lips', 'ears', 'scalp')}
        for vv in me.vertices[:n]:
            for g in vv.groups:
                k = names[g.group]
                if k in s.raw: s.raw[k][vv.index] = g.weight
                elif k in s.groups: s.groups[k][vv.index] = g.weight
        k = size; s.v *= k
        for d in (s.j, s.t):
            for q in d: d[q] = d[q] * k
        s.k = k; ec = [c for c in b.parent.children if 'high-poly' in c.name][0].data; s.eyes = flip(np.array([list(q.co) for q in ec.vertices])) * k; s.eyef = np.array([list(q.vertices) for q in ec.polygons if len(q.vertices) == 4])
        s.skin = next((x.image for x in b.active_material.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image and 'normal' not in x.image.name.lower()), None)
        for q in 'rl': s.fist(q)
        s.w = s.weights(); s.nor = normals(s.v, s.f); J = s.j; s.hips = (J['thigh_l'] + J['thigh_r']) / 2 + [0, .02 * k, 0]; s.hips[2] = J['pelvis'][2] * .5 + s.hips[2] * .5
    def fist(s, q):
        J = s.j; side = 1 if q == 'r' else -1; W = s.raw; total = s.v.copy(); across = unit(J[f'index_01_{q}'] - J[f'pinky_01_{q}']); fwd = unit((J[f'middle_01_{q}'] + J[f'ring_01_{q}']) / 2 - J[f'hand_{q}']); palm = unit(np.cross(across, fwd)) * side   # out of the palm
        def rot(ax, a): ax = unit(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + sin(a) * K + (1 - cos(a)) * K @ K
        out = s.v.copy(); move = np.zeros_like(s.v); mass = np.zeros(len(s.v)); tip = {}
        for name in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            R, P0, Pn = np.eye(3), None, None; heads = [J[f'{name}_0{i}_{q}'] for i in (1, 2, 3)] + [s.t[f'{name}_03_{q}']]; new = heads[0].copy(); s.ph = getattr(s, 'ph', {})
            for i in range(3):
                d = unit(heads[i + 1] - heads[i]); 
                if name == 'thumb': want = [unit(fwd * .62 + palm * .62 + across * .30), unit(fwd * .55 + palm * .55 - across * .55), unit(fwd * .10 + palm * .45 - across * .85)][i]
                else: a = rad([62, 152, 208][i]); want = unit(fwd * cos(a) + palm * sin(a) - across * (.05 if name == 'pinky' else 0))
                ax = np.cross(d, want); an = np.arctan2(np.linalg.norm(ax), d @ want); R = rot(ax, an) if np.linalg.norm(ax) > 1e-6 else np.eye(3); w = W[f'{name}_0{i + 1}_{q}'][:, None]; move += w * ((s.v - heads[i]) @ R.T + new); mass += w[:, 0]; old = new; new = new + R @ (heads[i + 1] - heads[i]); s.ph[q, name, i] = (old, new.copy()); tip[name, i] = new.copy()
        out = move + s.v * (1 - np.clip(mass, 0, 1))[:, None]; s.v = np.where(mass[:, None] > .001, out, s.v)
        grip = (J[f'middle_01_{q}'] + J[f'ring_01_{q}']) / 2 * .5 + (tip['middle', 0] + tip['ring', 0] + tip['middle', 1] + tip['ring', 1]) / 4 * .5; s.j['grip_' + q] = grip - fwd * .004; s.t['grip_' + q] = across; s.t['palm_' + q] = palm; s.t['fwd_' + q] = fwd
    def weights(s):
        W = np.zeros((len(s.v), len(BONES))); J, r = s.j, s.raw
        def put(n, w): W[:, BI[n]] += w
        put('hips', r['pelvis'] + r['spine_01'] * .55); put('mid', r['spine_01'] * .45 + r['spine_02'] * .9); put('chest', r['spine_02'] * .1 + r['spine_03']); put('neck', r['neck_01']); put('head', r['head'])
        for q, S in (('r', 'R'), ('l', 'L')):
            along = lambda a, b: np.clip(((s.v - J[a]) @ (J[b] - J[a])) / ((J[b] - J[a]) @ (J[b] - J[a])), 0, 1); t = ss(.1, .75, along('upperarm_' + q, 'lowerarm_' + q)); u = ss(.15, .95, along('lowerarm_' + q, 'hand_' + q))
            put('clav' + S, r['clavicle_' + q]); put('ua0' + S, r['upperarm_' + q] * (1 - t)); put('ua1' + S, r['upperarm_' + q] * t); put('fa0' + S, r['lowerarm_' + q] * (1 - u)); put('fa1' + S, r['lowerarm_' + q] * u); put('hand' + S, sum(r[k] for k in r if k.endswith('_' + q) and k.split('_')[0] in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))); put('th' + S, r['thigh_' + q]); put('sh' + S, r['calf_' + q]); put('ft' + S, r['foot_' + q]); put('toe' + S, r['ball_' + q])
        return W / np.maximum(W.sum(1, keepdims=True), 1e-6)
    def tree(s, keep=None):
        f = s.f if keep is None else s.f[keep[s.f].all(1)]; return BVHTree.FromPolygons(s.v.tolist(), f.tolist())
    def nearest(s, P, pool=None):
        from mathutils.kdtree import KDTree
        ids = np.arange(len(s.v)) if pool is None else np.flatnonzero(pool); t = KDTree(len(ids)); [t.insert(s.v[i], i) for i in ids]; t.balance(); W = np.zeros((len(P), len(BONES)))
        for i, p in enumerate(P):
            hit = t.find_n(p, 6); k = np.array([1 / (h[2] ** 2 + 1e-6) for h in hit]); W[i] = (s.w[[h[1] for h in hit]] * k[:, None]).sum(0) / k.sum()
        return W

def normals(v, f):
    n = np.zeros_like(v); f = np.asarray(f); q = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3 if f.shape[1] == 4 else 1]] - v[f[:, 1 if f.shape[1] == 4 else 0]]) * (1 if f.shape[1] == 4 else -1)
    for i in range(f.shape[1]): np.add.at(n, f[:, i], q)
    return unit(n)
def blur(a, su, sv, wrap=False):
    for ax, s in ((0, su), (1, sv)):
        if s <= 0: continue
        r = int(s * 3) + 1; k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum(); p = [(0, 0), (0, 0)]; p[ax] = (r, r); a = np.apply_along_axis(lambda m: np.convolve(m, k, 'valid'), ax, np.pad(a, p, mode='wrap' if wrap and ax == 0 else 'edge'))
    return a

def reach(tree, o, d, far=.42, none=np.nan):   # how far out the outermost surface is
    o = np.asarray(o, float); d = np.asarray(d, float); h = tree.ray_cast(Vector(o + d * far), Vector(-d), far); return far - h[3] if h[0] is not None else none

class Model:
    def __init__(s, body): s.b = body; s.parts = []
    def w(s, n, **k): W = np.zeros((n, len(BONES))); [W.__setitem__((slice(None), BI[b]), x) for b, x in k.items()]; return W / np.maximum(W.sum(1, keepdims=True), 1e-6)
    def add(s, mat, v, f, w, uv=None): s.parts.append((mat, np.asarray(v, float), np.asarray(f), w, uv)); return s
    # a rounded cord along a line of points; w: weights for each point
    def cord(s, mat, P, r, W, closed=False, n=6, flat=1.):
        P = np.asarray(P); m = len(P); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); up = np.array([0, 1., 0]) if abs(T[:, 1]).mean() < .8 else np.array([0, 0, 1.]); A = unit(np.cross(T, up)); B = np.cross(T, A); a = np.arange(n) / n * 2 * pi; V = (P[:, None] + r * (cos(a)[None, :, None] * A[:, None] + flat * sin(a)[None, :, None] * B[:, None])).reshape(-1, 3); F = []
        for i in range(m if closed else m - 1):
            for k in range(n): F.append([i * n + k, i * n + (k + 1) % n, ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k])
        s.add(mat, V, F, np.repeat(W, n, 0))
    # a bent plate that follows the body: rays leave an axis, find the skin, and stop a little above it
    def plate(s, mat, tree, a, up, fwd, u, lo, hi, off, W, *, nv=14, R0=.14, shape=None, thick=.004, rim=None, rimr=.0035, soft=(2, 2), wrap=False, grow=0, inside=True, fill=.1, skin=None, swell=True, rims='uvUV', post=None, far=.42):
        up = unit(np.asarray(up, float)); fwd = np.asarray(fwd, float); fwd = unit(fwd - up * (fwd @ up)); side = np.cross(fwd, up); a = np.asarray(a, float); u = np.asarray(u); nu = len(u); lo = np.broadcast_to(lo, nu).astype(float); hi = np.broadcast_to(hi, nu).astype(float); v = np.linspace(0, 1, nv); S = lo[:, None] + (hi - lo)[:, None] * v; U = np.broadcast_to(u[:, None], S.shape); e = np.maximum(S, 0) / R0
        O = a + up * np.minimum(S, 0)[..., None]; D = cos(e)[..., None] * (cos(U)[..., None] * fwd + sin(U)[..., None] * side) + sin(e)[..., None] * up; R = np.full(S.shape, np.nan)
        for i in range(nu):
            for k in range(nv):
                R[i, k] = reach(tree, O[i, k], D[i, k], far)
        for k in range(nv):
            g = ~np.isnan(R[:, k])
            if g.sum() > 1 and not g.all(): R[~g, k] = np.interp(np.flatnonzero(~g), np.flatnonzero(g), R[g, k])
        R = np.where(np.isnan(R), np.nanmedian(R) if not np.isnan(R).all() else fill, R)
        if swell: M = R.copy(); [np.maximum(M, np.roll(R, (i, k), (0, 1)), out=M) for i in ((-1, 0, 1) if wrap else (0,)) for k in (0,)]; R = M
        R = post(R, U, S) if post else R
        R = blur(R, *soft, wrap) + off + (shape(U, np.broadcast_to(v, S.shape), S) if shape else 0); P = O + D * R[..., None]; W = np.asarray(W); W = W if W.ndim == 3 else np.broadcast_to(W, (nu, nv, len(BONES))); idx = np.arange(nu * nv).reshape(nu, nv); q = []
        for i in range(nu if wrap else nu - 1): i2 = (i + 1) % nu; q.append(np.stack([idx[i, :-1], idx[i, 1:], idx[i2, 1:], idx[i2, :-1]], 1))
        q = np.concatenate(q); s.add(mat, P.reshape(-1, 3), q, W.reshape(-1, len(BONES)))
        if inside:
            Q = P - D * thick; near = np.zeros((nu, nv), bool); near[:, :2] = near[:, -2:] = True   # only the edge of the inside is ever seen
            if not wrap: near[:2] = near[-2:] = True
            qi = q[near.ravel()[q].any(1)]; ids, inv = np.unique(qi, return_inverse=True); s.add(skin or mat, Q.reshape(-1, 3)[ids], inv.reshape(-1, 4)[:, ::-1], W.reshape(-1, len(BONES))[ids])
            for e_ in rims:
                line = {'v': (P[:, 0], Q[:, 0], W[:, 0]), 'V': (P[:, -1], Q[:, -1], W[:, -1]), 'u': (P[0], Q[0], W[0]), 'U': (P[-1], Q[-1], W[-1])}[e_]
                if wrap and e_ in 'uU': continue
                s.cord(rim or mat, (line[0] + line[1]) / 2, rimr, line[2], closed=wrap)
        return P, D

def trim(M):
    hard = [q for q in M.parts if q[0] in ('plate', 'iron', 'leather')]; n, V, F = 0, [], []
    for mat, v, f, w, uv in hard: V.append(v); F += (np.asarray(f) + n).tolist(); n += len(v)
    t = BVHTree.FromPolygons(np.concatenate(V).tolist(), F); gone = 0
    for i, (mat, v, f, w, uv) in enumerate(M.parts):
        if mat not in ('mail', 'cloth', 'wool') or len(v) < 1500: continue
        f = np.asarray(f); nn = normals(v, f); hid = np.array([t.ray_cast(Vector(p), Vector(d), .030)[0] is not None or t.ray_cast(Vector(p), Vector(-d), .009)[0] is not None for p, d in zip(v, nn)]); near = hid.copy()
        for _ in range(2): bad = ~near[f].all(1); near[np.unique(f[bad])] = False      # keep a border
        keep = ~near[f].all(1); ids, inv = np.unique(f[keep], return_inverse=True); gone += len(v) - len(ids); M.parts[i] = (mat, v[ids], inv.reshape(-1, f.shape[1]), w[ids], None)
    print('  trimmed', gone, 'hidden points')

def save(models):
    head, blob = {'bones': BONES, 'people': {}}, []; pos = 0
    def put(a):
        nonlocal pos; a = np.ascontiguousarray(a); b = a.view('u%d' % a.itemsize); d = np.diff(b, axis=0, prepend=np.zeros_like(b[:1])); raw = b''.join(d[:, c].copy().view('u1').reshape(-1, a.itemsize)[:, k].tobytes() for c in range(a.shape[1]) for k in range(a.itemsize)); blob.append(raw); p = pos; pos += len(raw); return p   # differences, one byte column at a time, squeeze far better
    for name, M in models.items():
        B = M.b; tris = []; base = 0; allv = [p[1] for p in M.parts]; F = [np.asarray(p[2]) for p in M.parts]; faces = []
        for v, f in zip(allv, F): faces += (f + base).tolist(); base += len(v)
        tree = BVHTree.FromPolygons(np.concatenate(allv).tolist(), faces); rng = np.random.default_rng(3); H = unit(rng.normal(size=(20, 3))); groups = {}
        for mat, v, f, w, uv in M.parts:
            n = normals(v, f); ao = np.empty(len(v))
            for i in range(len(v)):
                p = Vector(v[i] + n[i] * .0025); d = H * np.sign(H @ n[i])[:, None]; g = d @ n[i]; ao[i] = 1 - sum(k for q, k in zip(d, g) if tree.ray_cast(p, q, .16)[0] is not None) / g.sum()
            t = f if f.shape[1] == 3 else np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
            if uv is not None: n, ao = uv[0], uv[1]      # fur brings its own shading
            groups.setdefault(mat, []).append((v, n, t, w, ao))
        out = {}
        for mat, G in groups.items():
            v, n, w, ao = [np.concatenate([g[i] for g in G]) for i in (0, 1, 3, 4)]; o = np.cumsum([0] + [len(g[0]) for g in G]); t = np.concatenate([g[2] + o[i] for i, g in enumerate(G)]); order = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, order, 1); ww /= ww.sum(1, keepdims=True); wq = np.round(ww * 255).astype(int); wq[:, 0] += 255 - wq.sum(1); lo, hi = v.min(0), v.max(0); sc = float((hi - lo).max())
            out[mat] = dict(n=len(v), t=len(t), lo=lo.round(5).tolist(), sc=round(sc, 6), p=put(np.round((v - lo) / sc * 65535).astype('<u2')), nor=put(np.round(np.c_[n, ao * 2 - 1] * 127).astype('i1')), si=put(np.where(wq > 0, order, 0).astype('u1')), sw=put(wq.astype('u1')), i=put(t.astype('<u4' if len(v) > 65535 else '<u2')))
            print(f'  {name} {mat}: {len(v)} points, {len(t)} triangles')
        J = B.j; rest = {'hips': B.hips, 'neck': J['neck_01'], 'head': J['head']}
        for q, S in (('r', 'R'), ('l', 'L')): rest.update({'sh' + S: J['upperarm_' + q], 'el' + S: J['lowerarm_' + q], 'wr' + S: J['hand_' + q], 'gr' + S: J['grip_' + q], 'grAx' + S: B.t['grip_' + q], 'grFw' + S: B.t['fwd_' + q], 'hip' + S: J['thigh_' + q], 'kn' + S: J['calf_' + q], 'an' + S: J['foot_' + q], 'to' + S: J['ball_' + q]})
        head['people'][name] = dict(rest={k: np.round(v, 5).tolist() for k, v in rest.items()}, mats=out)
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); raw = struct.pack('<I', len(h)) + h + b''.join(blob); z = zlib.compress(raw, 9); (ROOT / 'src/people.bin').write_bytes(z); print(f'src/people.bin {len(z)/1e6:.2f} MB (unpacked {len(raw)/1e6:.2f} MB)')

COL = dict(skin=(.62, .42, .33), plate=(.30, .28, .26), fur=(.20, .16, .13), gold=(.85, .58, .2), steel=(.7, .72, .76), iron=(.28, .3, .34), leather=(.2, .12, .07), wool=(.12, .16, .24), cloth=(.10, .10, .12), mail=(.35, .36, .4), mask=(.72, .52, .26), eye=(.05, .04, .04))
def preview(models, path):
    sc = bpy.context.scene; [bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects)]
    for i, (name, M) in enumerate(models.items()):
        for a, dx in ((0, 0), (pi, 1)):
            for mat, v, f, w, uv in M.parts:
                c, s_ = cos(a + .45), sin(a + .45); R = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]); q = flip(v @ R.T + [(i * 2 + dx) * 1.15, 0, 0]); me = bpy.data.meshes.new(mat); me.from_pydata(q.tolist(), [], np.asarray(f).tolist()); me.shade_smooth(); ob = bpy.data.objects.new(mat, me); sc.collection.objects.link(ob); ob.color = (*COL[mat], 1)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cd.type = 'ORTHO'; n = len(models) * 2; cd.ortho_scale = max(1.15 * n, 2.1 * 1.0); cam.location = (-(n - 1) * .575, -6, .98); cam.rotation_euler = (pi / 2, 0, 0); sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sc.render.resolution_x = 520 * n; sc.render.resolution_y = 1000; cd.ortho_scale = max(1.15 * n, 2.12); sc.render.filepath = str(path); sc.view_settings.view_transform = 'Standard'; bpy.ops.render.render(write_still=True)

# ---- cloth: a copy of the skin, let out a little and dropped on the body, so it creases by itself
def drape(key, body, V, F, pin, on=None, let=.12, frames=28, thick=.004, keep=.5, stiff=8, bend=.6, sub=1, gravity=1.):
    f = CACHE / f'{key}.npz'; sig = str((len(V), round(float(V.sum()), 4), float(pin.sum().round(3)), let, frames, thick, keep, stiff, bend, sub, gravity))
    if f.exists() and '--fresh' not in sys.argv:
        z = np.load(f)
        if str(z['sig']) == sig: return z['v'], z['f']
    t = time.time(); sc = bpy.context.scene; sc.gravity = (0, 0, -9.8 * gravity); sc.frame_start = 1; sc.frame_end = frames + 2
    def ob(n, v, f): me = bpy.data.meshes.new(n); me.from_pydata(flip(v).tolist(), [], np.asarray(f).tolist()); me.update(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
    hard = ob('hard', *(on or (body.v, body.f))); hard.modifiers.new('c', 'COLLISION'); hard.collision.thickness_outer = thick * .6; hard.collision.cloth_friction = 12; soft = ob('soft', V, F); g = soft.vertex_groups.new(name='pin')
    for i, w in enumerate(pin):
        if w > 0: g.add([i], float(w), 'REPLACE')
    bpy.context.view_layer.objects.active = soft
    if sub: m = soft.modifiers.new('s', 'SUBSURF'); m.levels = sub; bpy.ops.object.modifier_apply(modifier='s')
    c = soft.modifiers.new('cloth', 'CLOTH'); q = c.settings; q.quality = 6; q.mass = .25; q.tension_stiffness = q.compression_stiffness = stiff; q.shear_stiffness = stiff * .5; q.bending_stiffness = bend; q.vertex_group_mass = 'pin'; q.pin_stiffness = 1; q.shrink_min = q.shrink_max = -let; q.air_damping = 4; q.tension_damping = q.compression_damping = 12; c.collision_settings.distance_min = thick; c.collision_settings.collision_quality = 3; c.point_cache.frame_end = frames + 2
    for i in range(1, frames + 1): sc.frame_set(i)
    bpy.ops.object.modifier_apply(modifier='cloth'); m = soft.modifiers.new('smooth', 'SMOOTH'); m.iterations = 1; m.factor = .4; bpy.ops.object.modifier_apply(modifier='smooth')
    if keep < 1: m = soft.modifiers.new('d', 'DECIMATE'); m.ratio = keep; bpy.ops.object.modifier_apply(modifier='d')
    me = soft.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = flip(v.reshape(-1, 3)).astype(float); f3 = np.array([list(x.vertices) for x in me.loop_triangles]); [bpy.data.objects.remove(o, do_unlink=True) for o in (hard, soft)]; np.savez(f, v=v, f=f3, sig=sig); print(f'  draped {key}: {len(v)} points, {time.time() - t:.1f}s'); return v, f3
def cut(body, mask, off):   # a piece of the skin as its own mesh, lifted by `off`
    f = body.f[mask[body.f].all(1)]; ids, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 4); e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]), 1); q, c = np.unique(e, axis=0, return_counts=True); edge = np.zeros(len(ids), bool); edge[q[c == 1].ravel()] = True; return body.v[ids] + body.nor[ids] * off, f, edge, ids
def relax(v, f, n, k=.5, hold=None):
    e = np.unique(np.sort(np.concatenate([f[:, [i, (i + 1) % f.shape[1]]] for i in range(f.shape[1])]), 1), axis=0); v = v.copy(); d = np.zeros(len(v)); np.add.at(d, e.ravel(), 1)
    for _ in range(n):
        a = np.zeros_like(v); np.add.at(a, e[:, 0], v[e[:, 1]]); np.add.at(a, e[:, 1], v[e[:, 0]]); w = v + (a / np.maximum(d, 1)[:, None] - v) * k; v = w if hold is None else np.where(hold[:, None], v, w)
    return v
deg = lambda a, b, n: rad(np.linspace(a, b, n))

class Kit:
    """Pieces both fighters share."""
    def __init__(s, body):
        s.b = body; s.M = Model(body); W, J = body.w, body.j; s.k = body.k; col = lambda *n: W[:, [BI[x] for x in n]].sum(1); s.col = col; arms = sum(col(n + S) for S in 'RL' for n in ('ua0', 'ua1', 'fa0', 'fa1', 'hand'))
        s.torso = body.tree((arms < .5) & (W[:, BI['head']] < .5)); s.arm = {S: body.tree(col('clav' + S, 'ua0' + S, 'ua1' + S, 'fa0' + S, 'fa1' + S) > .35) for S in 'RL'}; s.hand = {S: body.tree(col('hand' + S, 'fa1' + S) > .4) for S in 'RL'}; s.leg = {S: body.tree(col('th' + S, 'sh' + S) > .3) for S in 'RL'}; s.foot = {S: body.tree(col('ft' + S, 'toe' + S, 'sh' + S) > .4) for S in 'RL'}; s.headt = body.tree(col('head', 'neck') > .3); s.arms = arms
        s.shy = J['upperarm_r'][1]; s.yc = s.shy - .10 * s.k; t = np.abs(body.v[:, 1] - s.yc) < .04; t &= arms < .3; s.zc = (body.v[t, 2].min() + body.v[t, 2].max()) / 2; s.waist = body.hips[1] + .13 * s.k
        s.J = {n + S: J[m + q] for S, q in (('R', 'r'), ('L', 'l')) for n, m in (('sh', 'upperarm_'), ('el', 'lowerarm_'), ('wr', 'hand_'), ('hip', 'thigh_'), ('kn', 'calf_'), ('an', 'foot_'), ('to', 'ball_'), ('gr', 'grip_'))}
    def wear(s, *layers):   # from here on, armour also has to clear these clothes
        V, F, W, n = [s.b.v], [np.concatenate([s.b.f[:, :3], s.b.f[:, [0, 2, 3]]])], [s.b.w], len(s.b.v)
        for v, f, w in layers: V.append(v); F.append(np.asarray(f) + n); W.append(w); n += len(v)
        V, F, W = map(np.concatenate, (V, F, W)); col = lambda *n: W[:, [BI[x] for x in n]].sum(1); arms = sum(col(n + S) for S in 'RL' for n in ('ua0', 'ua1', 'fa0', 'fa1', 'hand')); T = lambda m: BVHTree.FromPolygons(V.tolist(), F[m[F].all(1)].tolist()); s.V, s.F = V, F
        s.torso = T((arms < .5) & (W[:, BI['head']] < .5)); s.arm = {S: T(col('clav' + S, 'ua0' + S, 'ua1' + S, 'fa0' + S, 'fa1' + S) > .35) for S in 'RL'}; s.leg = {S: T(col('th' + S, 'sh' + S) > .3) for S in 'RL'}; s.full = T(arms < .75)
    def shoes(s, mat, off=.006, up=.055):   # a last: the hull of the foot, rounded off
        for S in 'RL':
            m = (s.col('ft' + S, 'toe' + S, 'sh' + S) > .4) & (s.b.v[:, 1] < s.J['an' + S][1] + up * s.k); v = s.b.v[m] + s.b.nor[m] * off * s.k; me = bpy.data.meshes.new('s'); import bmesh; bm = bmesh.new(); [bm.verts.new(x) for x in flip(v)]; h = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list({x for x in h['geom_interior'] + h['geom_unused'] if isinstance(x, bmesh.types.BMVert)}), context='VERTS'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
            q = o.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .009 * s.k; bpy.ops.object.modifier_apply(modifier='r'); q = o.modifiers.new('m', 'SMOOTH'); q.iterations = 7; bpy.ops.object.modifier_apply(modifier='m'); me = o.data; me.calc_loop_triangles(); v = flip(np.array([list(x.co) for x in me.vertices])); f = np.array([list(x.vertices) for x in me.loop_triangles]); bpy.data.objects.remove(o, do_unlink=True)
            v[:, 1] = np.maximum(v[:, 1], .002); s.M.add(mat, v, f, s.b.nearest(v)); s.foot[S] = BVHTree.FromPolygons(v.tolist(), f.tolist())
    def limb(s, mat, tree, top, bot, fwd, u, s0, s1, off, w, **o):   # s0..s1: metres down from the top joint
        nv = o.get('nv', 14); W = w if not isinstance(w, dict) else s.M.w(1, **w)[0]; L = len(u); return s.M.plate(mat, tree, top, top - bot, fwd, u, -np.asarray(s1, float), -np.asarray(s0, float), off, W, **o)
    def along(s, nu, nv, a, b): k = np.linspace(0, 1, nv)[None, :, None]; return np.broadcast_to(s.M.w(1, **a)[0] * (1 - k) + s.M.w(1, **b)[0] * k, (nu, nv, len(BONES)))
    def dome(s, mat, tree, at, out, up, w, off, R0=.10, lo=22, hi=88, nu=26, nv=9, peak=.012, wing=0, **o):
        u = np.linspace(0, 2 * pi, nu, endpoint=False); return s.M.plate(mat, tree, at, out, up, u, R0 * rad(lo - wing * bump(np.abs(np.angle(np.exp(1j * (u - pi / 2)))), 0, .7)), R0 * rad(hi), off, s.M.w(1, **w)[0], R0=R0, nv=nv, far=.125 * s.k, wrap=True, shape=lambda U, v, S: peak * v ** 3 + .004 * np.abs(cos(U * 1)) ** 40, rims='v', soft=(1.2, 1), **o)
    def gloves(s, mat, off=.0022):
        for S in 'RL':
            v, f, e, ids = cut(s.b, s.col('hand' + S, 'fa1' + S) > .35, off * s.k); s.M.add(mat, v, f, s.b.w[ids])
    def feet(s, mat, off=.007, n=26):
        for S in 'RL':
            v, f, e, ids = cut(s.b, s.col('ft' + S, 'toe' + S, 'sh' + S) * (s.b.v[:, 1] < s.J['an' + S][1] + .13 * s.k) > .5, 0); toe = s.b.w[ids, BI['toe' + S]] > .3; w = relax(v, f, n, .6, e); v = np.where(toe[:, None], w, relax(v, f, 5, .5, e)); v = relax(v, f, 3, .4, e) + normals(v, f) * off * s.k; v[:, 1] = np.maximum(v[:, 1], .003); s.M.add(mat, v, f, s.b.w[ids])
    def cop(s, a, b): return unit(a - b)

def boss(b):
    K = Kit(b); M, J, k = K.M, K.J, K.k; g = 'gold'; W = M.w; A = lambda y=0: np.array([0, K.yc + y, K.zc]); F = np.array([0, 0, -1.])
    # padding and mail underneath
    legs = K.col('hips', 'thR', 'thL', 'shR', 'shL', 'ftR', 'ftL') > .45; legs &= (b.v[:, 1] > J['anR'][1] + .02) & (b.v[:, 1] < K.waist + .03); v, f, e, ids = cut(b, legs, .006 * k); v, f = drape('boss_legs', b, v, f, np.where(e, 1., 0.), let=.10, keep=.4); lw = b.nearest(v, K.arms < .5); M.add('cloth', v, f, lw); A1 = (v, f, lw)
    top = (b.v[:, 1] > b.hips[1] - .02) & (b.w[:, BI['head']] < .4) & (K.col('handR', 'handL') < .5); v, f, e, ids = cut(b, top, .007 * k); v, f = drape('boss_top', b, v, f, np.where(e, 1., 0.), let=.07, keep=.45); tw = b.nearest(v, K.col('thR', 'thL') < .5); M.add('mail', v, f, tw); K.wear(A1, (v, f, tw)); K.gloves('leather'); K.shoes('leather')
    u = np.linspace(0, 2 * pi, 72, endpoint=False); wsk = np.zeros((72, 15, len(BONES))); t = np.linspace(1, 0, 15)
    for i, a in enumerate(u):
        x = sin(a)
        for q, d in enumerate(t): h = d * .72; r = ss(-.35, .35, x); wsk[i, q] = W(1, hips=1 - h, thR=h * r, thL=h * (1 - r))[0]
    M.plate('mail', K.torso, A(), [0, 1, 0], F, u, b.hips[1] - .29 * k - K.yc, b.hips[1] + .06 * k - K.yc, .008, wsk, nv=15, wrap=True, soft=(5, 2), shape=lambda U, v, S: (1 - v) * (.030 + .010 * sin(U * 11)), rim='mail', rimr=.004)
    # breast and back
    def cuirass(n, fwd, off, keel):
        u = deg(-97, 97, n); a = np.abs(np.degrees(u)); hi = rad((44 + 15 * ss(12, 42, a)) * (1 - ss(60, 82, a)) + 5) * .16 * k; lo = K.waist - K.yc - .02 * k - .035 * k * np.exp(-(a / 34) ** 2); pin = lambda S: -.003 * k * bump(S, K.waist - K.yc + .015 * k, .075 * k); fl = lambda U, v, S: pin(S) + keel * bump(U, 0, .09) * ss(.0, .25, v) * (1 - ss(.72, .95, v)) + .0035 * k * (.5 + .5 * cos(U * 20)) ** 2 * (1 - ss(.05, .42, v)) + .006 * bump(np.abs(U), .62, .32) * bump(v, .60, .2); return M.plate('plate', K.torso, A(), [0, 1, 0], fwd, u, lo, hi, off, W(1, chest=.88, mid=.12)[0], nv=44, R0=.16 * k, shape=fl, soft=(2.6, 2.2), rim=g, rimr=.0048 * k, thick=.005)
    cuirass(73, F, .013 * k, .013 * k); cuirass(65, -F, .009 * k, .004)
    u = deg(-88, 88, 61); a = np.abs(u); M.plate('plate', K.torso, A(), [0, 1, 0], F, u, K.waist - K.yc - .045 * k - .03 * k * np.exp(-(a / .5) ** 2), K.waist - K.yc + (.055 + .115 * np.exp(-(a / .38) ** 2)) * k, .021 * k, W(1, chest=.6, mid=.4)[0], nv=20, R0=.16 * k, shape=lambda U, v, S: -.003 * k * bump(S, K.waist - K.yc + .015 * k, .075 * k) + .010 * k * bump(U, 0, .08) + .0042 * k * np.abs(cos(U * 13)) ** 3 * (.25 + .75 * v), soft=(3, 2), rim=g, rimr=.004 * k)
    # hoops round the hips, each over the next
    u = np.linspace(0, 2 * pi, 64, endpoint=False)
    for i in range(5):
        y = K.waist - .030 * k - i * .036 * k; M.plate('plate', K.torso, A(), [0, 1, 0], F, u, y - .050 * k - K.yc - .012 * k * bump(np.abs(np.angle(np.exp(1j * u))), 0, .3), y - K.yc, (.012 + i * .0045) * k, W(1, hips=[.45, .7, .9, 1, 1][i], mid=[.55, .3, .1, 0, 0][i])[0], nv=6, wrap=True, soft=(4, 1), shape=lambda U, v, S: (1 - v) ** 2 * .010 * k - .003 * k * bump(S, K.waist - K.yc + .015 * k, .075 * k), rim=g if i == 4 else 'plate', rimr=.003 * k, rims='v')
    for S, q in (('R', 1), ('L', -1)):
        th, kn, an, to, sh, el, wr = [J[n + S] for n in ('hip', 'kn', 'an', 'to', 'sh', 'el', 'wr')]; Lt, Ls, Lu, Lf = [np.linalg.norm(x - y) for x, y in ((th, kn), (kn, an), (sh, el), (el, wr))]; out = np.array([q, 0, 0.]); Lg = K.leg[S]; f = unit(F * .92 + out * .39)
        for i in range(4): n = 23; u = deg(-66 + i * 3, 66 - i * 3, n); s0 = (-.015 + i * .052) * k; K.limb('plate', Lg, th, kn, f, u, s0, s0 + (.068 + (.022 * np.exp(-(u / .5) ** 2) if i == 3 else 0)) * k, (.034 - i * .003) * k, {'th' + S: .55 + i * .1, 'hips': .45 - i * .1}, nv=6, soft=(3, 1), shape=lambda U, v, _: (1 - v) ** 2 * .007 * k + .005 * k * bump(U, 0, .07), rim=g if i == 3 else 'plate', rimr=.003 * k, rims='uvU')
        u = deg(-128, 128, 39); K.limb('plate', Lg, th, kn, f, u, .11 * k, Lt - .055 * k, .007 * k, {'th' + S: 1}, nv=20, soft=(2, 2), shape=lambda U, v, _: .006 * k * bump(U, 0, .07) + .0025 * np.abs(cos(U * 6)) ** 6 * v, rim=g, rimr=.0032 * k)
        for i, (d0, d1, oo) in enumerate(((.075, .028, .016), (-.024, -.070, .015))): u = deg(-105, 105, 27); K.limb('plate', Lg, th, kn, F, u, Lt - d0 * k, Lt - d1 * k, oo * k, {'th' + S: .75 - i * .5, 'sh' + S: .25 + i * .5}, nv=5, soft=(2, 1), rims='v', rimr=.0025 * k)
        K.dome('plate', Lg, kn + [0, 0, .010], F, [0, 1, 0], {'th' + S: .5, 'sh' + S: .5}, .024 * k, R0=.10 * k, lo=30, peak=.016 * k, wing=0, rim=g, rimr=.0032 * k); u = np.linspace(0, 2 * pi, 22, endpoint=False); M.plate('plate', Lg, kn + out * .012 * k, out, [0, 1, 0], u, .10 * k * rad(48), .10 * k * rad(88), .014 * k, W(1, **{'th' + S: .5, 'sh' + S: .5})[0], R0=.10 * k, nv=7, far=.12 * k, wrap=True, shape=lambda U, v, _: .003 * cos(U * 7) * (1 - v) + (1 - v) ** 2 * .012 * k, rims='v', rim=g, rimr=.003 * k)
        for fw, off in ((F, .008), (-F, .006)): u = deg(-96, 96, 33); K.limb('plate', Lg, kn, an, fw, u, .045 * k, Ls - (.012 + .02 * (1 - np.cos(u)) ** 2 * .2) * k, off * k, {'sh' + S: 1}, nv=26, soft=(1.6, 2), shape=lambda U, v, _, z=(fw is F): (.011 * k * bump(U, 0, .10) if z else 0) + (1 - ss(0, .12, v)) * .006 * k, rim=g if fw is F else 'plate', rimr=.0032 * k)
        toe = to + unit(to - an) * np.array([1, 0, 1]) * .085 * k; toe[1] = .022; heel = an * [1, 0, 1] + [0, .045 * k, 0]; heel = heel - unit(toe - heel) * .02; Lft = np.linalg.norm(toe - heel)
        for i in range(6): u = deg(-104, 104, 23); s0 = Lft * (.12 + i * .135); K.limb('plate', K.foot[S], heel, toe, [0, 1, 0], u, s0, s0 + Lft * .185, (.006 - i * .0004) * k, {'ft' + S: 1} if i < 4 else {'toe' + S: 1}, nv=5, soft=(2, 1), shape=lambda U, v, _: .005 * k * bump(U, 0, .12) + v ** 2 * .003, rims='V', rimr=.0024 * k)
        # shoulder: a domed cap and five sliding bands
        ax = unit(unit(sh - el) * .8 + np.array([-q * .25, .75, 0])); o = unit(out + [0, .55, 0]); at = sh + np.array([-q * .012, -.012, 0]) * k
        u = deg(-128, 128, 45); M.plate('plate', K.arm[S], at, ax, o, u, -.012 * k, .11 * k * rad(58 + 14 * cos(u)), .030 * k, W(1, **{'clav' + S: .62, 'ua0' + S: .38})[0], R0=.11 * k, nv=16, soft=(3, 2), shape=lambda U, v, _: .007 * k * bump(U, 0, .09) + .003 * k * np.abs(cos(U * 5)) ** 5 * v + (1 - v) ** 4 * .008 * k, rim=g, rimr=.0042 * k)
        for i in range(5): s0 = (.004 + i * .027) * k; m = i / 4; u = deg(-122 + i * 5, 122 - i * 5, 39); M.plate('plate', K.arm[S], at, ax * (1 - m * .8) + unit(sh - el) * m * .8, o, u, -s0 - (.040 + .008 * np.exp(-(u / .4) ** 2)) * k, -s0, (.026 - i * .0022) * k, W(1, **{'clav' + S: .5 - m * .5, 'ua0' + S: .5, 'ua1' + S: m * .5})[0], nv=6, soft=(3, 1), shape=lambda U, v, _: (1 - v) ** 2 * .009 * k + .005 * k * bump(U, 0, .08), rims='uvU', rim=g if i == 4 else 'plate', rimr=.003 * k)
        u = deg(-140, 140, 35); K.limb('plate', K.arm[S], sh, el, out, u, .15 * k, Lu - .045 * k, .006 * k, {'ua1' + S: 1}, nv=10, soft=(2, 1.5), rimr=.0028 * k)
        eo = unit(el - (sh + wr) / 2); K.dome('plate', K.arm[S], el - eo * .02 * k, eo, unit(sh - el), {'ua1' + S: .5, 'fa0' + S: .5}, .017 * k, R0=.08 * k, lo=20, peak=.016 * k, rim=g, rimr=.0030 * k)
        u = np.linspace(0, 2 * pi, 34, endpoint=False); K.limb('plate', K.arm[S], el, wr, eo, u, .055 * k, Lf - .050 * k, .005 * k, K.along(34, 18, {'fa1' + S: 1}, {'fa0' + S: 1}), nv=18, wrap=True, soft=(1.6, 2), shape=lambda U, v, _: .007 * k * bump(np.angle(np.exp(1j * U)), 0, .13) + .002 * np.abs(cos(U * 4)) ** 8, rimr=.0032 * k, rim=g)
        K.limb('plate', K.arm[S], el, wr, eo, u, Lf - .105 * k, Lf + .004 * k, .009 * k, {'fa1' + S: .75, 'hand' + S: .25}, nv=11, wrap=True, soft=(2, 1), shape=lambda U, v, _: v ** 2 * .020 * k + .0022 * k * cos(U * 9) * v, rimr=.0034 * k, rim=g)
        z = 'r' if S == 'R' else 'l'; fw, pl, ac = b.t['fwd_' + z], b.t['palm_' + z], b.t['grip_' + z]; back = -pl; c = wr * .45 + (b.j[f'middle_01_{z}'] + b.j[f'ring_01_{z}']) / 2 * .55; u = deg(-74, 74, 17)
        for i in range(3): M.plate('plate', K.hand[S], c + pl * .004, -fw, back, u, (-.040 + (2 - i) * .024) * k, (-.010 + (2 - i) * .024) * k, (.0065 + i * .0012) * k, W(1, **{'hand' + S: 1})[0], nv=4, soft=(2, 1), rims='v', rimr=.0018 * k, R0=1.)
        for n in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            for i in range(1 if n == 'thumb' else 0, 3):
                p0, p1 = b.ph[z, n, i]; d = unit(p1 - p0); bk = unit(np.cross(d, ac) * (1 if S == 'R' else -1)) if n != 'thumb' else unit(np.cross(d, back)); bk = bk if n == 'thumb' or bk @ (p0 + p1 - 2 * b.j['grip_' + z]) > 0 else -bk; L_ = np.linalg.norm(p1 - p0); M.plate('plate', K.hand[S], p0, -d, bk, deg(-78, 78, 7), -L_ * 1.02, L_ * .06, .0028 * k, W(1, **{'hand' + S: 1})[0], nv=5, soft=(1, .8), shape=lambda U, v, _: .0022 * k * v ** 2, rims='V', rimr=.0012, R0=1., thick=.0015)
    # neck
    nk = b.j['neck_01']; hd = b.j['head']; ax = unit(hd - nk); u = np.linspace(0, 2 * pi, 44, endpoint=False)
    for i in range(5): s0 = (-.055 + i * .026) * k; M.plate('plate', K.headt, nk + [0, .0, 0], ax, F, u, s0 - .008 * k, s0 + .028 * k, (.050 - i * .010) * k if i < 2 else (.034 - (i - 2) * .003) * k, W(1, chest=[1, .8, .4, .15, 0][i], neck=[0, .2, .6, .85, 1][i])[0], nv=5, wrap=True, soft=(5, 1), shape=lambda U, v, _: (1 - v) ** 2 * .008 * k, rim=g if i in (0, 4) else 'plate', rims='V' if i == 4 else 'v', rimr=.003 * k, R0=1.)
    # hood of mail, then the porcelain face
    m = K.col('head', 'neck') > .3; v, f, e, ids = cut(b, m, 0); v = relax(v, f, 40, .6, e); v += normals(v, f) * (.012 + .016 * ss(.2, .8, b.w[ids, BI['neck']]))[:, None] * k; shut = ~((v[:, 2] < hd[2] - .035 * k) & (v[:, 1] > hd[1] - .055 * k)); f = f[shut[f].any(1)]; v[~shut, 2] += .02 * k; M.add('mail', v, f, b.w[ids])
    face(M, b, K)
    u = np.linspace(0, 2 * pi, 60, endpoint=False); wb = W(1, hips=.6, mid=.4)[0]; M.plate('leather', K.torso, A(), [0, 1, 0], F, u, K.waist - K.yc - .070 * k, K.waist - K.yc + .012 * k, .040 * k, wb, nv=9, wrap=True, soft=(6, 1), shape=lambda U, v, S: .004 * k * np.abs(sin(v * pi * 2)), rim=g, rimr=.0042 * k)
    M.plate(g, K.torso, A(), [0, 1, 0], F, deg(-24, 24, 25), K.waist - K.yc - .075 * k - .045 * k * np.exp(-(deg(-24, 24, 25) / .2) ** 2), K.waist - K.yc + .025 * k + .02 * k * np.exp(-(deg(-24, 24, 25) / .15) ** 2), .052 * k, wb, nv=9, soft=(3, 2), shape=lambda U, v, S: .010 * k * bump(U, 0, .12) * bump(v, .55, .3), rimr=.004 * k)
    # the left shoulder carries more: two stacked wings turned up towards the neck
    sh, el = J['shL'], J['elL']; ax = unit(unit(sh - el) * .6 + np.array([.35, .85, 0])); o = unit(np.array([-1, .45, 0.])); at = sh + np.array([.016, -.004, 0]) * k
    for i in range(3): n = 41; u = deg(-104 + i * 8, 104 - i * 8, n); M.plate('plate', K.arm['L'], at, ax, o, u, (-.050 - i * .034) * k - .030 * k * np.exp(-(u / .35) ** 2), (.085 - i * .045) * k + .035 * k * np.abs(np.sin(u)) ** 2, (.060 - i * .008) * k, W(1, clavL=.66 - i * .22, ua0L=.34 + i * .22)[0], R0=.13 * k, nv=11, soft=(4, 2), shape=lambda U, v, _: .012 * k * bump(U, 0, .10) + (1 - v) ** 3 * .016 * k, rim=g, rimr=.0046 * k)
    helm(M, b, K); crown(M, b); mantle(M, b, K); return M

def loft(M, mat, P, w, wrap=False, two=.0035, rim=None, rimr=.003, ends=(0, -1)):   # a sheet of points (nu, nv, 3) with a thickness
    nu, nv = P.shape[:2]; idx = np.arange(nu * nv).reshape(nu, nv); q = np.concatenate([np.stack([idx[i, :-1], idx[i, 1:], idx[(i + 1) % nu, 1:], idx[(i + 1) % nu, :-1]], 1) for i in range(nu if wrap else nu - 1)]); V = P.reshape(-1, 3); n = normals(V, q); wv = np.repeat(w[None], len(V), 0); M.add(mat, V, q, wv); M.add(mat, V - n * two, q[:, ::-1], wv)
    for e in ends: M.cord(rim or mat, P[:, e] - n.reshape(nu, nv, 3)[:, e] * two / 2, rimr, np.repeat(w[None], nu, 0), closed=wrap)
FACE = .88      # the gold face is a little smaller than it was drawn
def helm(M, b, K):
    k = b.k; hd = b.j['head']; w = M.w(1, head=1)[0]; m = np.concatenate([p[1] for p in M.parts if p[0] == 'mask']) - hd; print('  face', m.min(0).round(3), m.max(0).round(3))
    X, Z0, top = np.abs(m[:, 0]).max() + .012, m[:, 2].min(), m[:, 1].max(); c = np.array([0, .035, .020]); rx, rf, rb, ry = X, -Z0 + .024, .118, top - .035 + .026
    a = np.r_[np.linspace(0, 36, 13), np.linspace(38, 66, 20), np.linspace(70, 180, 24)]; a = rad(np.r_[-a[::-1][:-1], a][:-1]); nu, nv = len(a), 34; A = np.abs(np.degrees(a)); P = np.zeros((nu, nv, 3))
    low = top - .010 - .016 * np.exp(-(A / 9) ** 2) + .010 * ss(8, 30, A); low = low * (1 - ss(40, 58, A)) + (-.112 - .020 * np.exp(-((A - 66) / 12) ** 2) + .025 * ss(80, 120, A) - .035 * ss(130, 180, A)) * ss(40, 58, A)
    for i, t in enumerate(a):
        for q in range(nv):
            v = q / (nv - 1); y = c[1] + ry - (c[1] + ry - low[i]) * v ** 1.35; h = np.clip((y - c[1]) / ry, 0, 1); r = (1 - h ** 2.2) ** .5; r = max(r, .0); d = max(0, c[1] - y); fl = 1 + .10 * ss(0, .16, d) * ss(100, 180, A[i]) + .7 * d * ss(110, 180, A[i]) - .55 * d * ss(100, 60, A[i]) * ss(40, 60, A[i]); rz = rf if A[i] < 90 else rb
            ridge = 1 + .030 * bump(A[i], 34, 7) * ss(.1, .5, v) + .022 * bump(A[i], 118, 16) * ss(.2, .6, v) + .05 * bump(y, low[i] + .006, .012) * (A[i] < 44)
            P[i, q] = hd + [sin(t) * rx * r * fl * ridge, y, c[2] - cos(t) * rz * r * fl * ridge]
    loft(M, 'plate', P, w, wrap=True, rim='gold', rimr=.0036, ends=(-1,))
    # crest: a blade of plate from the brow over to the neck
    n = 40; t = np.linspace(-1.02, 2.0, n); H = .036 * np.sin(np.clip((t + 1.02) / 3.02, 0, 1) * pi) ** .7 * (1 + .5 * ss(0, 1.6, t)); mid = np.stack([0 * t, c[1] + ry * np.clip(cos(t), -.2, 1), c[2] + np.where(t < 0, rf, rb) * sin(t)], 1); out = unit(np.stack([0 * t, cos(t) / ry, sin(t) / np.where(t < 0, rf, rb)], 1)); C = np.stack([mid + out * -.006 + [.011, 0, 0], mid + out * H[:, None] * .5 + [.0045, 0, 0], mid + out * H[:, None], mid + out * H[:, None] * .5 - [.0045, 0, 0], mid - out * .006 - [.011, 0, 0]], 1) + hd; loft(M, 'plate', C, w, two=.0005, ends=()); M.cord('gold', hd + mid + out * H[:, None], .0030, np.repeat(w[None], n, 0))
    for q in (1, -1): M.cord('gold', [hd + [q * rx * sin(x) * 1.035 * (1 - max(0, (y - .035) / ry) ** 2.2) ** .5, y, c[2] - cos(x) * rf * 1.035 * (1 - max(0, (y - .035) / ry) ** 2.2) ** .5] for x, y in zip(rad(np.linspace(34, 96, 16)), np.linspace(top - .004, .030, 16))], .0030, np.repeat(w[None], 16, 0))
def twig(M, P, r0, r1, w, rng, mat='gold', n=7):     # a tapered, knotty branch
    P = np.asarray(P, float); m = len(P); T = unit(np.gradient(P, axis=0)); A = unit(np.cross(T, [.31, .22, .92])); B = np.cross(T, A); a = np.arange(n) / n * 2 * pi; t = np.linspace(0, 1, m); r = r0 + (r1 - r0) * t ** .8; V = np.zeros((m, n, 3))
    for i in range(m): z = r[i] * (1 + .20 * rng.normal(size=n).clip(-1, 1)) * (1 + .22 * sin(i * 1.9)); aa = a + i * .28; V[i] = P[i] + z[:, None] * (cos(aa)[:, None] * A[i] + sin(aa)[:, None] * B[i])
    F = [[i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q] for i in range(m - 1) for q in range(n)]; M.add(mat, V.reshape(-1, 3), F, np.repeat(w[None], m * n, 0))
def curve(C, n):    # smooth line through points
    C = np.asarray(C, float); C = np.vstack([2 * C[0] - C[1], C, 2 * C[-1] - C[-2]]); o = []; N = len(C) - 3
    for x in np.linspace(0, N - 1e-6, n): i = int(x); t = x - i; p0, p1, p2, p3 = C[i:i + 4]; o.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.array(o)
def crown(M, b):    # golden branches that nearly close into a ring behind the helm. The right one snapped off long ago
    hd = b.j['head']; w = M.w(1, head=1)[0]; rng = np.random.default_rng(12)
    for q, end in ((-1, 1.), (1, .47)):
        for strand in range(3):
            off = np.array([0, .012, .014]) * (strand - 1); C = np.array([[.080, .085, .010], [.135, .115, .060], [.205, .185, .085], [.232, .300, .085], [.185, .405, .070], [.095, .462, .055], [.010, .470, .050]]) * [q, 1, 1] + off; P = curve(C, 46)[:int(46 * end * [1, .93, .80][strand])]; s = np.arange(len(P)); P = P + np.stack([sin(s * .55 + strand * 2.1), cos(s * .48 + strand * 2.1), sin(s * .4 + strand)], 1) * .0075; twig(M, hd + P, .0125 - strand * .002, (.004 if end == 1 else .009) - strand * .001, w, rng)
            for i in range(5, len(P) - 2, 5 if strand else 4):
                T = unit(P[i + 1] - P[i]); o = unit(P[i] - [0, .285, .06]); d = unit(o * 1.0 + T * rng.uniform(.2, .9) + rng.normal(size=3) * .22); L = rng.uniform(.035, .075) * (1.9 if rng.random() < .28 else 1); bend = unit(np.cross(d, rng.normal(size=3))) * L * .22; twig(M, hd + curve([P[i], P[i] + d * L * .5 + bend, P[i] + d * L], 7), .0050, .0008, w, rng, n=5)
def mantle(M, b, K):    # a heavy pelt over the shoulders, thousands of small tufts
    rng = np.random.default_rng(5); V, F, n = [], [], 0
    for mat, v, f, w, uv in M.parts:
        if mat in ('plate', 'mail', 'leather') : V.append(v); f = np.asarray(f); F += (f + n).tolist(); n += len(v)
    V.append(b.v); F += (b.f + n).tolist(); tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), F); k = b.k; C = np.array([0, K.shy - .045 * k, K.zc + .01]); nk = b.j['neck_01']; O, D, L = [], [], []
    for i in range(9000):
        if len(O) >= 3400: break
        a = rng.uniform(-pi, pi); back = (1 - cos(a)) / 2; e = np.arcsin(rng.uniform(sin(rad(6 - 42 * back)), sin(rad(82)))); d = np.array([sin(a) * cos(e), sin(e), -cos(a) * cos(e)]); h = reach(tree, C, d, far=.36, none=np.nan)
        if np.isnan(h): continue
        p = C + d * h; rr = np.hypot(p[0] * .80, (p[2] - C[2]))
        if rr > (.205 + .02 * back) * k + rng.normal() * .012 or p[1] > b.j['head'][1] - (.030 + .085 * ss(-.05, .75, cos(a))) * k or np.hypot(p[0], p[2] - nk[2]) < .050: continue
        out = unit(np.array([p[0], 0, p[2] - C[2]]) + 1e-6); O.append(p + d * .004); D.append(unit(out * .75 + d * .55 + np.array([0, -.55, 0]) + rng.normal(size=3) * .20)); L.append(rng.uniform(.055, .115) * k * (1 - .35 * ss(.3, .9, cos(a))) * (1.25 if rr > .17 * k else 1))
    O, D, L = map(np.array, (O, D, L)); print('  tufts', len(O)); W0 = b.nearest(O, (K.arms < .8) & (b.w[:, BI['head']] < .3)); vs, fs, ns, ao, ws = [], [], [], [], []; up = np.array([0, 1., 0])
    for i in range(len(O)):
        s = unit(np.cross(D[i], unit(O[i] - C) + rng.normal(size=3) * .55)); nn = unit(O[i] - C); wd = rng.uniform(.0065, .013) * k; base = len(vs)
        for q, (t, x) in enumerate(((0, .8), (.35, 1.), (.7, .62))): p = O[i] + D[i] * L[i] * t - up * L[i] * .42 * t * t; vs += [p - s * wd * x, p + s * wd * x]; ns += [unit(nn - s * .55 + D[i] * .3), unit(nn + s * .55 + D[i] * .3)]; ao += [.18 + .75 * t] * 2; ws += [W0[i]] * 2
        vs.append(O[i] + D[i] * L[i] - up * L[i] * .42); ns.append(unit(nn + D[i] * .4)); ao.append(1.); ws.append(W0[i])
        for q in (0, 2): fs += [[base + q, base + q + 1, base + q + 3], [base + q, base + q + 3, base + q + 2]]
        fs.append([base + 4, base + 5, base + 6])
    M.add('fur', np.array(vs), np.array(fs), np.array(ws), (np.array(ns), np.array(ao)))

def face(M, b, K):
    k = b.k; ey = b.eyes; ex, eyy = np.abs(ey[:, 0]).mean(), ey[:, 1].mean(); hd = b.j['head']; at = np.array([0, eyy - .004 * k, hd[2] + .005 * k]); u = deg(-74, 74, 77); a = np.abs(np.degrees(u)); hi = .10 * k * rad(74 - 22 * ss(30, 74, a)); lo = -(.126 - .062 * ss(20, 74, a)) * k; noear = b.tree((K.col('head', 'neck') > .3) & (b.groups['ears'] < .01)); sx = .042 / ex; sy = 1.16
    lid = lambda U, v, S: .0045 * k * bump(np.abs(U), np.arctan2(ex, .085 * k), .16) * bump(S, .004 * k, .011 * k)
    def closed(R, U, S): w = np.clip(bump(np.abs(U), np.arctan2(ex, .085 * k), .20) * bump(S, .006 * k, .017 * k) * 1.7, 0, 1); return R * (1 - w) + blur(R, 6, 5) * w
    n0 = len(M.parts); M.plate('mask', noear, at, [0, 1, 0], [0, 0, -1.], u, lo, hi, .011 * k, M.w(1, head=1)[0], nv=74, R0=.10 * k, soft=(.7, .6), shape=lid, swell=False, post=closed, thick=.005, rimr=.0030, rim='mask')
    for i in range(n0, len(M.parts)): mt, v, f, w, uv = M.parts[i]; v = v - at; v = v * [sx, sy, 1.12] + [0, .034, -.004]; M.parts[i] = (mt, v * FACE + hd, f, w, uv)

def you(b):
    K = Kit(b); M, J, k = K.M, K.J, K.k; W = M.w; A = np.array([0, K.yc, K.zc]); F = np.array([0, 0, -1.]); up = [0, 1, 0]
    legs = K.col('hips', 'thR', 'thL', 'shR', 'shL', 'ftR', 'ftL') > .45; legs &= (b.v[:, 1] > J['anR'][1] + .10) & (b.v[:, 1] < K.waist + .03); v, f, e, ids = cut(b, legs, .007); v, f = drape('you_legs', b, v, f, np.where(e, 1., 0.), let=.15, keep=.45); lw = b.nearest(v, K.arms < .5); M.add('cloth', v, f, lw); A1 = (v, f, lw)
    top = (b.v[:, 1] > b.hips[1]) & (b.w[:, BI['head']] < .3) & (K.col('handR', 'handL') < .4); v, f, e, ids = cut(b, top, .008); v, f = drape('you_top', b, v, f, np.where(e, 1., 0.), let=.17, keep=.45); tw = b.nearest(v, K.col('thR', 'thL') < .5); M.add('wool', v, f, tw); K.wear(A1, (v, f, tw)); K.gloves('leather', .003); K.shoes('leather', .009, .07)
    v, f, e, ids = cut(b, b.w[:, BI['head']] + b.w[:, BI['neck']] > .5, 0); M.add('skin', v, f, b.w[ids]); M.add('eye', b.eyes, b.eyef, W(len(b.eyes), head=1)); ey = b.eyes.mean(0); M.plate('cloth', K.headt, [0, ey[1] - .045, b.j['head'][2] + .01], up, F, deg(-100, 100, 41), -.085, .010, .006, W(1, head=1)[0], nv=22, soft=(1.6, 1.2), shape=lambda U, v, S: .0022 * sin(S * 210 + 1.5 * cos(U * 2)) + .004 * (1 - v), rimr=.0018)
    # leather jerkin, laced up the front
    u = np.linspace(-pi, pi, 80, endpoint=False); a = np.abs(np.degrees(u)); arm = np.exp(-((a - 90) / 26) ** 4); hi = .155 * rad(56 * (1 - arm) + 3); P, D = M.plate('leather', K.torso, A, up, F, u, K.waist - K.yc - .055, hi, .008, jw(K, 80, 34), nv=34, R0=.155, wrap=True, soft=(2, 2), shape=lambda U, v, S: -.004 * bump(U, 0, .035) + .0025 * np.abs(cos(U * 4)) ** 30 + .003 * sin(S * 95 + 2 * sin(U * 3)) * (1 - ss(.0, .45, v)), rimr=.0042, rim='leather')
    mid = 40
    for i in range(8): r = 6 + i * 3; q = lambda s_, rr: P[mid + s_ * 2, rr] + D[mid, rr] * .004; M.cord('cloth', [q(-1, r), (q(-1, r) + q(1, r + 2)) / 2 + D[mid, r] * .004, q(1, r + 2)], .0022, W(3, chest=1)); M.cord('cloth', [q(1, r), (q(-1, r + 2) + q(1, r)) / 2 + D[mid, r] * .003, q(-1, r + 2)], .0022, W(3, chest=1))
    # skirt of the coat, open at the front
    nu, nv = 73, 18; u = np.linspace(rad(14), 2 * pi - rad(14), nu); y0, y1 = b.hips[1] + .085, b.hips[1] - .40; t = np.linspace(0, 1, nv); V = np.zeros((nu, nv, 3)); wv = np.zeros((nu, nv, len(BONES)))
    for i, a in enumerate(u):
        h = reach(K.torso, (0, y0, K.zc), (sin(a), 0, -cos(a)), none=.15)
        for q, d in enumerate(t): r = h + .016 + d * .15 * (1 + .25 * abs(sin(a))) + d * .020 * sin(a * 9); V[i, q] = [sin(a) * r, y0 + (y1 - y0) * d, K.zc - cos(a) * r]; m = ss(.05, .9, d) * .80; r_ = ss(-.4, .4, sin(a)); wv[i, q] = W(1, hips=1 - m, thR=m * r_, thL=m * (1 - r_))[0]
    idx = np.arange(nu * nv).reshape(nu, nv); f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); pin = np.zeros((nu, nv)); pin[:, 0] = 1; v, f2 = drape('you_skirt', b, V.reshape(-1, 3), f, pin.ravel(), on=(K.V, K.F), let=.05, frames=34, keep=.7, thick=.007, bend=1.2, gravity=1); near = nearest(V.reshape(-1, 3), wv.reshape(-1, len(BONES)), v); n = normals(v, f2); M.add('wool', v, f2, near); M.add('wool', v - n * .004, f2[:, ::-1], near)
    # belts, pouches, strap across the chest
    def belt(y, tilt, off, r, mat='leather', n=60, flat=.28, w=None): u = np.linspace(0, 2 * pi, n, endpoint=False); pts = []; [pts.append(np.array([sin(a), 0, -cos(a)]) * (reach(K.torso, (0, y + tilt * sin(a), K.zc), (sin(a), 0, -cos(a)), none=.15) + off) + [0, y + tilt * sin(a), K.zc]) for a in u]; ps = np.array(pts); c = ps.mean(0); ps = blur(np.pad(ps, ((8, 8), (0, 0)), mode='wrap'), 2, 0)[8:-8]; band(M, mat, ps, unit((ps - c) * [1, 0, 1]), r, W(n, **(w or dict(hips=1))), True); return ps
    p1 = belt(K.waist - .045, 0, .024, .024, w=dict(hips=.7, mid=.3)); p2 = belt(K.waist - .100, .030, .032, .017)
    for ps, i, s_ in ((p1, 0, .026), (p2, 0, .020)): c = ps[i]; q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [s_ * .8, s_]; M.cord('gold', [c + [x, y, -.007] for x, y in q], .0034, W(4, hips=1), closed=True)
    for a, sc, ps in ((62, 1, p2), (100, .8, p2), (-70, .9, p2), (-128, 1.1, p1)): i = int((a % 360) / 6); c = ps[i]; d = unit((c - ps.mean(0)) * [1, 0, 1]); box(M, 'leather', c + d * .022 - [0, .035 * sc, 0], d, np.array([.040, .050, .022]) * sc, W(1, hips=1)[0])
    pts, nr = [], []
    for t_ in np.linspace(0, 2 * pi, 64, endpoint=False):
        o = A + [0, -.01, 0]; d = unit(np.array([cos(t_) * .16, cos(t_ ) * .21, 0]) + np.array([0, 0, -1]) * sin(t_) * .16); h = reach(K.torso, o, d, none=.2); pts.append(o + d * (h + .030)); nr.append(d)
    ps = blur(np.pad(np.array(pts), ((8, 8), (0, 0)), mode='wrap'), 2, 0)[8:-8]; band(M, 'leather', ps, np.array(nr), .020, W(64, chest=.8, mid=.2), True)
    for S, q in (('R', 1), ('L', -1)):
        th, kn, an, to, sh, el, wr = [J[n + S] for n in ('hip', 'kn', 'an', 'to', 'sh', 'el', 'wr')]; Lt, Ls, Lu, Lf = [np.linalg.norm(x - y) for x, y in ((th, kn), (kn, an), (sh, el), (el, wr))]; out = np.array([q, 0, 0.]); Lg = K.leg[S]
        u = np.linspace(0, 2 * pi, 36, endpoint=False); K.limb('leather', Lg, kn, an, F, u, .085, Ls + .02, .006, {'sh' + S: 1}, nv=30, wrap=True, soft=(2, 1.2), shape=lambda U, v, s_: ss(.80, 1, v) * .012 + .0045 * sin(s_ * 150 + 1.6 * sin(U * 2 + q)) * (1 - ss(.0, .55, v)) + .0015 * sin(s_ * 70 + U * 3), rimr=.0055, rim='leather');
        for y in (.13, .30): u2 = np.linspace(0, 2 * pi, 26, endpoint=False); pp, dd = strap(K, Lg, kn, an, F, u2, y * Ls / .45, .017); band(M, 'leather', pp, dd, .010, W(26, **{'sh' + S: 1}), True); M.cord('gold', [pp[6 if q > 0 else 19] + dd[6 if q > 0 else 19] * .004 + np.array(x) for x in ([0, -.011, -.008], [0, -.011, .008], [0, .011, .008], [0, .011, -.008])], .0022, W(4, **{'sh' + S: 1}), closed=True)
        u = deg(-62, 62, 23); K.limb('iron', Lg, kn, an, F, u, .035, Ls - .05 - .02 * np.exp(-(u / .5) ** 2) * -1, .014, {'sh' + S: 1}, nv=18, soft=(1.5, 2), shape=lambda U, v, _: .009 * bump(U, 0, .09), rimr=.0030, rim='iron'); K.dome('iron', Lg, kn + [0, 0, .012], F, up, {'th' + S: .5, 'sh' + S: .5}, .018, R0=.09, lo=36, peak=.010, rimr=.003, rim='iron')
        eo = unit(el - (sh + wr) / 2); u = np.linspace(0, 2 * pi, 30, endpoint=False); K.limb('leather', K.arm[S], el, wr, eo, u, .06, Lf - .005, .006, K.along(30, 16, {'fa1' + S: 1}, {'fa0' + S: 1}), nv=16, wrap=True, soft=(1.5, 1.5), shape=lambda U, v, s_: .0012 * sin(s_ * 120) + ss(.88, 1, v) * .004, rimr=.0042, rim='leather')
        for i in range(-1, 2): a0 = i * .62; K.limb('iron', K.arm[S], el, wr, eo, a0 + deg(-13, 13, 6), .085, Lf - .035, .0095, K.along(6, 8, {'fa1' + S: 1}, {'fa0' + S: 1}), nv=8, soft=(.6, 1), rimr=.0022, rim='iron')
        for y in (.10, .20): u2 = np.linspace(0, 2 * pi, 24, endpoint=False); pp, dd = strap(K, K.arm[S], el, wr, eo, u2, y, .013); band(M, 'leather', pp, dd, .0065, W(24, **{'fa1' + S: .5, 'fa0' + S: .5}), True)
        o = unit(out + [0, .55, 0]); ax = unit(unit(sh - el) * .8 + np.array([-q * .25, .75, 0])); at = sh + np.array([-q * .012, -.012, 0]); big = S == 'L'
        for i in range(4 if big else 2): s0 = i * .030; m = i / 3; u = deg(-108 + i * 7, 108 - i * 7, 33); M.plate('iron' if big else 'leather', K.arm[S], at, ax * (1 - m * .7) + unit(sh - el) * m * .7, o, u, -s0 - .043, .105 * rad(52 + 10 * cos(u)) if i == 0 else np.full(33, -s0), .022 - i * .003, W(1, **{'clav' + S: .55 - m * .5, 'ua0' + S: .45 + m * .1, 'ua1' + S: m * .4})[0], R0=.105, nv=14 if i == 0 else 6, soft=(3, 1.5), shape=lambda U, v, _: (1 - v) ** 3 * .008 + .004 * bump(U, 0, .08), rimr=.0032, rim='iron' if big else 'leather')
    # hood, with a cowl spread over the shoulders
    hd = b.j['head']; at = np.array([0, hd[1] + .045, hd[2] + .012]); nu, nv = 80, 44; u = np.linspace(-pi, pi, nu, endpoint=False); V = np.zeros((nu, nv, 3)); E = np.zeros((nu, nv)); full = K.full
    for i, a in enumerate(u):
        fr = bump(a, 0, .9); bk = max(0, -cos(a))
        for q in range(nv):
            t_ = q / (nv - 1)
            if t_ < .5: e = rad(88 - t_ / .5 * 92); d = np.array([sin(a) * cos(e), sin(e), -cos(a) * cos(e)]); r = max(reach(K.headt, at, d, .3, .12), .095) + .020 + .030 * fr * cos(e) + .035 * bk * bump(e, .75, .45); V[i, q] = at + d * r; E[i, q] = np.degrees(e)
            else: g_ = (t_ - .5) / .5; y = at[1] - .010 - g_ * .27; wd = np.array([sin(a), 0, -cos(a)]); h = reach(full, (0, y, at[2] - .01), wd, .3, .08); r = max(h + .016, .118 + .030 * fr * (1 - g_) - .022 * sin(min(1, g_ * 1.5) * pi) + .085 * g_ ** 1.6); V[i, q] = [wd[0] * r, y, at[2] - .01 + wd[2] * r]; E[i, q] = -4 - g_ * 70
    for q in range(3): V[:, :, q] = blur(V[:, :, q], 1.2, 1.2, True)
    hole = (np.degrees(u)[:, None] / 47) ** 2 + ((E - 2) / 47) ** 2; idx = np.arange(nu * nv).reshape(nu, nv); i2 = np.roll(idx, -1, 0); f = np.stack([idx[:, :-1], i2[:, :-1], i2[:, 1:], idx[:, 1:]], -1).reshape(-1, 4); f = f[(hole.ravel()[f] > 1).all(1)]; ids, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 4); pin = np.where((hole.ravel()[ids] < 1.30), .8, 0.); pin[E.ravel()[ids] > 84] = 1; v, f2 = drape('you_hood', b, V.reshape(-1, 3)[ids], f, pin, on=(K.V, K.F), let=.09, frames=26, keep=.8, thick=.008, bend=2.5, stiff=12); n = normals(v, f2); y = v[:, 1]; h = ss(b.j['neck_01'][1] - .01, hd[1] + .01, y); wv = np.zeros((len(v), len(BONES))); wv[:, BI['head']] = h; low = b.nearest(v, (K.arms < .8) & (b.w[:, BI['head']] < .5)); wv += low * (1 - h)[:, None]; M.add('wool', v + n * .002, f2, wv); M.add('wool', v - n * .002, f2[:, ::-1], wv); return M
def jw(K, nu, nv):
    W = np.zeros((nu, nv, len(BONES))); 
    for q in range(nv): t = q / (nv - 1); W[:, q] = K.M.w(1, hips=max(0, .8 - t * 3.2), mid=max(0, 1 - abs(t - .28) * 3.4), chest=max(0, min(1, (t - .15) * 2.4)))[0]
    return W
def nearest(P, W, Q):
    from mathutils.kdtree import KDTree
    t = KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance(); return np.array([W[t.find(q)[1]] for q in Q])
def strap(K, tree, top, bot, fwd, u, d, off): up = unit(top - bot); f = unit(np.asarray(fwd, float) - up * (np.asarray(fwd, float) @ up)); s = np.cross(f, up); o = top - up * d; D = cos(u)[:, None] * f + sin(u)[:, None] * s; R = np.array([reach(tree, o, x, .3, .05) for x in D]); return o + D * (R + off)[:, None], D
def band(M, mat, P, N, h, W, closed, th=.0035):   # a flat strap along a line, N points away from the body
    m = len(P); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); B = unit(np.cross(T, N)); sec = [(-1, -.2), (-.92, 1), (.92, 1), (1, -.2)]; V = np.stack([P + B * h * x + N * th * y for x, y in sec], 1).reshape(-1, 3); F = [[i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % m) * 4 + (k + 1) % 4, ((i + 1) % m) * 4 + k] for i in range(m if closed else m - 1) for k in range(4)]; M.add(mat, V, F, np.repeat(W, 4, 0))
def box(M, mat, c, d, s, w):   # a stuffed pouch with a flap
    x = unit(np.cross([0, 1, 0], d)); up = np.array([0, 1., 0]); n = 10; th = np.linspace(0, pi, n); ph = np.linspace(0, 2 * pi, 18, endpoint=False); sg = lambda a, p: np.sign(a) * np.abs(a) ** p
    for g, dy, k in ((1, 0, 1), (1.07, .30, .62)): V = np.array([c + x * s[0] * g * sg(sin(t), .45) * sg(cos(p), .45) + d * s[2] * g * sg(sin(t), .45) * sg(sin(p), .6) + up * s[1] * (k * sg(cos(t), .5) + dy) for t in th for p in ph]); F = [[i * 18 + q, i * 18 + (q + 1) % 18, (i + 1) * 18 + (q + 1) % 18, (i + 1) * 18 + q] for i in range(n - 1) for q in range(18)]; M.add(mat, V, F, np.repeat(w[None], len(V), 0))

if __name__ == '__main__':
    t = time.time(); m = start(); only = [a for a in sys.argv[1:] if a in ('you', 'boss')]; out = {}
    if not only or 'you' in only: out['you'] = you(Body(m, 1., gender='male', age=27, build={'height': .55, 'weight': .42, 'muscle': .72, 'proportions': .75}))
    if not only or 'boss' in only: out['boss'] = boss(Body(m, .86, gender='male', age=40, build={'height': .8, 'weight': .46, 'muscle': .92, 'proportions': .9}))
    print('built in %.1fs' % (time.time() - t))
    for M in out.values():
        trim(M); b = M.b; v, f, e, ids = cut(b, b.w[:, [BI[n] for n in ('hips', 'mid', 'chest', 'thR', 'thL', 'clavR', 'clavL', 'ua0R', 'ua0L')]].sum(1) > .6, -.014); M.add('cloth', v, f, b.w[ids])   # a dark layer under it all, so gaps never show daylight
    if '--preview' in sys.argv: preview(out, CACHE / ('_'.join(only or ['people']) + '.png'))
    if not only: save(out)
    print('done in %.1fs' % (time.time() - t))
