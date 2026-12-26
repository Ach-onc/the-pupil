"""Makes the fight's particle effects: draws the textures, writes each effect as an Effekseer project, and has
Effekseer's own editor turn it into the small file the game plays.   python tools/effects.py [name...]
Needs the Effekseer editor (python tools/setup.py --effects). You only need this to change how the effects look."""
import pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from setup import V
R = pathlib.Path(__file__).resolve().parent.parent; OUT = R / 'src/effects'; EDITOR = V / 'effekseer-editor/Effekseer1.80.8Win/Tool/bin/Effekseer.exe'

# ------------------------------------------------------------ textures: white with the shape in the alpha channel
def grid(w, h): y, x = np.mgrid[0:h, 0:w]; return (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1
def noise(n, seed, octaves=5, first=3):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1
    for o in range(octaves):
        k = first * 2 ** o; g = r.random((k + 1, k + 1)); out += amp * np.asarray(Image.fromarray((g * 255).astype('u1')).resize((n, n), Image.BICUBIC), float) / 255; amp *= .55
    return (out - out.min()) / (out.max() - out.min())
def save(name, a, rgb=None):
    a = np.clip(a, 0, 1); im = np.full((*a.shape, 4), 255, 'u1'); im[..., 3] = (a * 255).round()
    if rgb is not None: im[..., :3] = (np.clip(rgb, 0, 1)[..., None] * 255).round()
    Image.fromarray(im).save(OUT / name, optimize=True)
def textures():
    x, y = grid(128, 128); r = np.hypot(x, y); save('glow.png', np.clip(1 - r, 0, 1) ** 2.4)
    x, y = grid(32, 128); save('streak.png', np.exp(-(x * 3.2) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .7 * (.35 + .65 * (1 - y) / 2) * (np.abs(x) < .97))
    x, y = grid(256, 256); r = np.hypot(x, y); arm = lambda a, w: np.exp(-np.abs(-x * np.sin(a) + y * np.cos(a)) * w) * np.clip(1 - r, 0, 1) ** 2
    save('star.png', np.clip(1 - r * 2.2, 0, 1) ** 2 + arm(0, 90) + arm(np.pi / 2, 60) * .8 + (arm(.7, 150) + arm(-.8, 150)) * .45)
    puff, lit = np.zeros((256, 256)), np.zeros((256, 256))
    for i in range(4):   # four different puffs of dust, lit from above
        x, y = grid(128, 128); n = noise(128, 10 + i); d = np.clip(1.05 - np.hypot(x, y) - (n - .35) * .75, 0, 1); s = (slice(i // 2 * 128, i // 2 * 128 + 128), slice(i % 2 * 128, i % 2 * 128 + 128))
        puff[s] = np.clip(d * 1.7, 0, 1) ** 1.3 * np.clip((1 - np.hypot(x, y)) * 5, 0, 1); lit[s] = .42 + .40 * (1 - (y + 1) / 2) + (n - .5) * .5
    save('dust.png', puff, lit)
    x, y = grid(512, 64); n = noise(512, 3, 4, 8)[:64]; edge = np.clip(1 - x * x, 0, 1); save('slash.png', edge ** .7 * (np.exp(-(y / (.10 + .10 * edge)) ** 2) + .35 * np.exp(-(y * 2.2) ** 2) * n))
    chip, shade = np.zeros((128, 128)), np.zeros((128, 128)); g = np.random.default_rng(4)
    for i in range(4):
        x, y = grid(64, 64); a = np.sort(g.random(6)) * 6.283; k = np.ones((64, 64))
        for t in a: k = np.minimum(k, (.42 + g.random() * .4 - (x * np.cos(t) + y * np.sin(t))) * 14)
        s = (slice(i // 2 * 64, i // 2 * 64 + 64), slice(i % 2 * 64, i % 2 * 64 + 64)); chip[s] = np.where(np.hypot(x, y) < .95, k, 0); shade[s] = .45 + .5 * ((x * .5 - y) > .1)
    save('chip.png', chip, shade)

# ------------------------------------------------------------ the project files: sizes in metres, time in frames (60 a second)
T = lambda tag, body: f'<{tag}>{body}</{tag}>'
two = lambda v: v if isinstance(v, tuple) else (v, v)
def rnd(tag, v): lo, hi = two(v); return T(tag, f'<Center>{(lo + hi) / 2:g}</Center><Max>{hi:g}</Max><Min>{lo:g}</Min>')
def xyz(tag, v): return T(tag, ''.join(rnd(a, c) for a, c in zip('XYZ', v)))
def ease(a, b, one=False): f = (lambda t, v: rnd(t, v)) if one else xyz; return f('Start', a) + f('End', b) + T('StartSpeed', 30) + T('EndSpeed', -30)
def colour(tag, lo, hi=None):
    if hi is None: return T(tag + '_Fixed', ''.join(T(k, int(c)) for k, c in zip('RGBA', lo)))
    return T(tag, 1) + T(tag + '_Random', ''.join(rnd(k, (min(a, b), max(a, b))) for k, a, b in zip('RGBA', lo, hi)))
G = -.0027   # gravity, metres per frame per frame
def node(n=1, life=20, every=.001, delay=0, at=(0, 0, 0), vel=None, acc=(0, 0, 0), to=None, turn=None, spin=None, size=1, grow=None, stretch=None, tex=None, rgb=(255, 255, 255, 255), rgb2=None, hdr=1, add=True, fade=None, rise=0, face=0, sheet=False, ring=None, circle=None, follow=True, kids=()):
    """to: ease from `at` to there. grow: ease the size to this. stretch: (x, y) sizes. face: 0 at the camera, 1 upright, 2 fixed, 3 turned, 4 along its flight. ring: (inner, outer, end inner, end outer)"""
    c = T('CommonValues', T('MaxGeneration', T('Value', n if n else 1) + (T('Infinite', 'True') if not n else '')) + rnd('Life', life) + rnd('GenerationTime', every) + rnd('GenerationTimeOffset', delay) + ('' if follow else T('LocationEffectType', 1) + T('RotationEffectType', 1) + T('ScaleEffectType', 1)))
    if to is not None: c += T('LocationValues', T('Type', 2) + T('Easing', ease(at, to)))
    else: c += T('LocationValues', T('Type', 1) + T('PVA', xyz('Location', at) + xyz('Velocity', vel or (0, 0, 0)) + xyz('Acceleration', acc)))
    if turn or spin: c += T('RotationValues', T('Type', 1) + T('PVA', xyz('Rotation', turn or (0, 0, 0)) + xyz('Velocity', spin or (0, 0, 0))))
    if stretch: a, b = stretch[:2]; e = grow or (a, b); c += T('ScalingValues', T('Type', 2) + T('Easing', ease((a, b, 1), (e[0], e[1], 1))))
    elif grow is not None: c += T('ScalingValues', T('Type', 4) + T('SingleEasing', ease(size, grow, True)))
    else: c += T('ScalingValues', T('Type', 3) + T('SinglePVA', rnd('Scale', size)))
    if circle: c += T('GenerationLocationValues', T('EffectsRotation', 'True') + T('Type', 3) + T('Circle', T('AxisDirection', 1) + T('Division', 64) + rnd('Radius', circle)))
    hi = two(life)[1]; fade = hi * .6 if fade is None else fade
    c += T('RendererCommonValues', T('EmissiveScaling', hdr) + (T('ColorTexture', tex) if tex else '') + T('Wrap', 1) + T('AlphaBlend', 2 if add else 1) + (T('FadeInType', 1) + T('FadeIn', T('Frame', rise)) if rise else '') + (T('FadeOutType', 1) + T('FadeOut', T('Frame', fade)) if fade else '')
           + (T('UV', 2) + T('UVAnimation', (T('Size', '<X>%d</X><Y>%d</Y>' % (sheet, sheet)) + T('FrameLength', '<Value>9999</Value>') + T('FrameCountX', 2) + T('FrameCountY', 2) + rnd('StartSheet', (0, 3)))) if sheet else ''))
    if ring:
        a, b, a2, b2 = ring; v = lambda x, y: ''.join(T(s, rnd('X', p) + rnd('Y', 0)) for s, p in (('Start', x), ('End', y))) + T('StartSpeed', 30) + T('EndSpeed', -30); clear = T('A', 0) + ''.join(T(k, int(q)) for k, q in zip('RGB', rgb))
        c += T('DrawingValues', T('Type', 4) + T('Ring', T('VertexCount', 64) + T('Billboard', face) + T('Outer', 2) + T('Outer_Easing', v(b, b2)) + T('Inner', 2) + T('Inner_Easing', v(a, a2)) + T('CenterRatio_Fixed', .75) + T('OuterColor_Fixed', clear) + T('InnerColor_Fixed', clear) + T('CenterColor_Fixed', ''.join(T(k, int(q)) for k, q in zip('RGBA', rgb)))))
    else: c += T('DrawingValues', T('Type', 2) + T('Sprite', T('Billboard', face) + colour('ColorAll', rgb, rgb2)))
    return T('Node', c + T('Name', 'n') + T('Children', ''.join(kids)))
def box(s, up=None): return ((-s, s), up or (-s, s), (-s, s))
FLAT = (90, 0, 0)
def flash(size, rgb, hdr, life=6, **o): return node(1, life, size=size * .55, grow=size, tex='glow.png', rgb=rgb, hdr=hdr, **o)
def sparks(n, speed, up=None, life=(12, 30), hdr=9, w=(.022, .040), l=(.22, .55), rgb=(255, 176, 84, 255), rgb2=(255, 150, 62, 255), **o): return node(n, life, vel=box(speed, up), acc=(0, G, 0), stretch=(w, l), grow=(.004, (l[0] * .3, l[1] * .3)), tex='streak.png', rgb=rgb, rgb2=rgb2, hdr=hdr, face=4, **o)
def dust(n, r0, r1, size, grow, life=(40, 80), rgb=(74, 65, 56, 70), rgb2=(84, 74, 64, 130), up=(.1, .9), **o): return node(n, life, at=box(r0, (0, r0)), to=box(r1, up), turn=(0, 0, (0, 360)), spin=(0, 0, (-.6, .6)), size=size, grow=grow, tex='dust.png', sheet=128, rgb=rgb, rgb2=rgb2, add=False, face=3, rise=3, **o)
def chips(n, speed, up, size=(.02, .07), rgb=(96, 88, 78, 255), rgb2=(112, 104, 92, 255), **o): return node(n, (30, 60), vel=box(speed, up), acc=(0, G, 0), turn=(0, 0, (0, 360)), spin=(0, 0, (-14, 14)), size=size, tex='chip.png', sheet=64, rgb=rgb, rgb2=rgb2, add=False, face=3, fade=8, **o)
def shock(a, b, rgb, hdr, life=16, flat=True, width=.35, **o): return node(1, life, ring=(a * (1 - width), a, b * (.84 if flat else .80), b), rgb=(*rgb[:3], 80 if flat else 38), hdr=hdr * .5, face=2 if flat else 0, turn=FLAT if flat else None, **o)
def slash(l, h, rgb, hdr, life=8, tilt=(-40, 40), n=1): return node(n, life, turn=(0, 0, tilt), stretch=(l * .5, h), grow=(l * 1.25, h * .15), tex='slash.png', rgb=rgb, hdr=hdr, face=3)
def motes(n, r, rise, life=(40, 90), size=(.03, .07), rgb=(255, 160, 60, 255), rgb2=(255, 140, 48, 255), hdr=8, **o): return node(n, life, at=box(r, (0, r)), vel=((-.006, .006), rise, (-.006, .006)), acc=((-.00012, .00012), 0, (-.00012, .00012)), size=size, tex='glow.png', rgb=rgb, rgb2=rgb2, hdr=hdr, rise=6, **o)
GOLD, WHITE, RED, PALE = (255, 178, 84, 255), (255, 232, 200, 255), (255, 40, 18, 255), (255, 214, 160, 255)
EFFECTS = {
    'cut': [flash(.85, PALE, 2.2), slash(1.7, .20, WHITE, 6), sparks(12, .07), chips(8, .05, (0, .09), (.012, .035)), dust(3, .05, .3, .14, .5, (18, 34), up=(0, .3))],
    'heavy': [flash(1.7, PALE, 3), slash(3.0, .32, WHITE, 8, 11), slash(2.2, .16, GOLD, 6, 14), shock(.15, .85, GOLD, 2, 10, False), sparks(34, .11), chips(20, .07, (0, .13), (.015, .05)), dust(7, .1, .6, .25, .9, (24, 50), up=(0, .5))],
    'parry': [flash(1.5, WHITE, 5, 7), node(1, 9, size=1.0, grow=2.1, tex='star.png', turn=(0, 0, (-25, 25)), rgb=WHITE, hdr=7, face=3), shock(.10, 1.1, GOLD, 4, 11, False), sparks(46, .13, life=(10, 26), hdr=9), sparks(24, .045, (.01, .09), (30, 60), w=(.010, .016), l=(.06, .12))],
    'broken': [flash(2.6, GOLD, 4, 12), shock(.3, 3.2, GOLD, 4, 20, False), shock(.2, 2.2, WHITE, 3, 14, False), node(18, (10, 18), turn=(0, 0, (0, 360)), stretch=((.02, .05), (.6, 1.2)), grow=(.005, (2.2, 3.6)), tex='streak.png', rgb=GOLD, hdr=5, face=3), sparks(70, .12, life=(18, 46), hdr=8), chips(18, .06, (.02, .12))],
    'slam': [flash(2.4, GOLD, 2.6, 8, at=(0, .3, 0)), shock(.3, 4.6, PALE, 1.4, 22, at=(0, .05, 0)), sparks(26, .10, (.02, .15)), chips(26, .055, (.05, .17), (.02, .08)), dust(20, .4, 2.8, .5, 2.0, (44, 90), up=(.5, 1.3)), node(46, (24, 44), at=box(.5, (0, .1)), vel=((-.035, .035), (.06, .16), (-.035, .035)), acc=(0, G * 1.4, 0), stretch=((.02, .04), (.18, .40)), tex='streak.png', rgb=(120, 132, 150, 110), rgb2=(190, 200, 215, 170), add=False, face=4)],
    'burst': [flash(5.5, GOLD, 3.5, 14, at=(0, 1.4, 0)), node(1, 22, at=(0, 3.4, 0), stretch=(1.6, 8), grow=(.15, 11), tex='streak.png', rgb=GOLD, hdr=5, face=1), shock(.4, 7.4, GOLD, 3, 28, at=(0, .06, 0)), shock(.3, 5, RED, 3, 34, at=(0, .10, 0), delay=5), sparks(80, .14, (.03, .24), (20, 52), hdr=8), motes(60, 2.2, (.01, .05)), dust(24, .6, 4.4, .7, 2.6, (50, 100), up=(.7, 1.8))],
    'hurt': [flash(1.1, RED, 2, 7), slash(1.9, .26, RED, 6, 10), node(16, (14, 30), vel=box(.05, (-.01, .07)), acc=(0, G, 0), stretch=((.012, .03), (.06, .16)), tex='streak.png', rgb=(110, 4, 6, 230), rgb2=(170, 10, 10, 255), add=False, face=4), dust(4, .05, .35, .16, .55, (16, 30), (60, 4, 6, 120), (90, 8, 10, 160), (0, .3))],
    'heal': [flash(1.5, GOLD, 1.0, 40, rise=12), shock(1.5, .3, GOLD, 2.4, 26, at=(0, -1.05, 0)), node(36, (30, 60), every=.9, at=box(.45, (-1.1, .1)), vel=(0, (.012, .032), 0), size=(.02, .05), tex='glow.png', rgb=GOLD, rgb2=PALE, hdr=5, rise=8)],
    'wave': [node(0, (14, 26), every=.35, at=((-.12, .12), (.05, 2.2), (-.15, .15)), vel=((-.012, .012), (.004, .03), (-.012, .012)), turn=(0, 0, (0, 360)), size=(.20, .46), tex='dust.png', sheet=128, rgb=(255, 86, 26, 150), rgb2=(255, 40, 14, 210), hdr=2.4, face=3, follow=False), motes(0, .3, (.004, .03), (20, 44), every=1, follow=False), node(0, (24, 44), every=1.2, vel=((-.03, .03), (.03, .09), (-.03, .03)), acc=(0, G * 1.3, 0), stretch=((.015, .03), (.12, .26)), tex='streak.png', rgb=(150, 160, 178, 130), add=False, face=4, follow=False)],
    'red': [flash(1.2, RED, 3, 18), node(1, 20, size=2.0, grow=.5, tex='star.png', turn=(0, 0, (-15, 15)), rgb=RED, hdr=9, face=3), shock(1.2, .1, RED, 4, 14, False)],
    'smash': [dust(26, .5, 2.4, .8, 2.4, (60, 130), up=(.2, 4.6)), dust(12, .4, 3.0, .5, 2.0, (50, 100), up=(.6, 1.2)), chips(60, .075, (.02, .16), (.02, .10)), sparks(16, .10, (0, .14)), flash(1.6, PALE, 1.4, 6, at=(0, 1.8, 0))],
    'last': [flash(1.9, GOLD, .9, 60, rise=20, at=(0, .95, 0)), node(1, 150, at=(0, 4, 0), stretch=(.05, 10), grow=(1.0, 12), tex='streak.png', rgb=GOLD, hdr=1.6, face=1, rise=50, fade=90), motes(190, 1.0, (.008, .034), (60, 130), every=1.0), node(50, (60, 120), every=3.0, at=box(.8, (0, .5)), vel=((-.006, .006), (.006, .020), (-.006, .006)), turn=(0, 0, (0, 360)), spin=(0, 0, (-4, 4)), size=(.02, .05), tex='chip.png', sheet=64, rgb=(150, 8, 14, 255), rgb2=(210, 20, 22, 255), add=False, face=3, rise=8)],
    'eye': [flash(.7, GOLD, 3, 16), node(1, 18, size=.3, grow=1.3, tex='star.png', rgb=GOLD, hdr=6), shock(.04, .5, GOLD, 4, 18, False), motes(12, .1, (.002, .012), (24, 50), (.008, .018))],
}
def make(name):
    with tempfile.TemporaryDirectory() as d:
        src = OUT / f'{name}.efkproj'; src.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + T('EffekseerProject', T('Root', T('Name', 'Root') + T('Children', ''.join(EFFECTS[name]))) + '<ToolVersion>1.30</ToolVersion><Version>3</Version><StartFrame>0</StartFrame><EndFrame>160</EndFrame><IsLoop>True</IsLoop>'), 'utf-8')
        for go in range(4):   # the editor hangs now and then; a second try works
            try: subprocess.run([str(EDITOR), '-cui', '-in', str(src), '-e', str(OUT / f'{name}.efk')], cwd=d, capture_output=True, timeout=10); break
            except subprocess.TimeoutExpired: pass
        src.unlink()
    f = OUT / f'{name}.efk'; return f'{name} {f.stat().st_size if f.exists() else "FAILED"}'
if __name__ == '__main__':
    OUT.mkdir(exist_ok=True); textures()
    with ThreadPoolExecutor(2) as p: print(', '.join(p.map(make, sys.argv[1:] or EFFECTS)))
    print('textures', {f.name: f.stat().st_size for f in OUT.glob('*.png')})
