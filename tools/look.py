"""Pictures of the real game, driven by hand:  python tools/look.py  -> shots/game.png"""
import subprocess
from pw import *
DRIVE = """async o => { const G = window.G; G.manual = true; const step = (n, i = {}) => { for (let k = 0; k < n; k++) G.frame(1/60, { x: 0, y: 0, lookX: 0, lookY: 0, press: null, ...i }); };
 if (o.begin !== undefined) { G.begin(o.begin); if (o.begin) { await new Promise(r => setTimeout(r, 520)); } step(110, { y: o.begin ? 0 : 0 }); }
 if (o.eyes) for (const e of o.eyes) { G.fight.learn.n[e] = 9; G.fight.learn.of[e] = 9; G.fight.learn.open[e] = true; }
 const f = G.fight, b = f.boss, y = f.you; if (o.near) { y.pos.set(b.pos.x, 0, b.pos.z + o.near); step(40); }
 if (o.boss) { b.wait = 99; b.chain = 0; f.swing(o.boss, .1); b.chain = 0; let g = 0; while (b.t < o.t && g++ < 400) step(1); } if (o.press) { step(1, { press: o.press }); step(o.after || 10); } step(o.n || 0); return [G.state, f.phase, Math.round(b.hp), Math.round(y.hp), G.info().calls, G.info().triangles]; }"""
S = [('title', {'n': 60}), ('sweep', {'begin': 0, 'near': 4.4, 'boss': 'sweep', 't': .86}), ('you', {'begin': 0, 'near': 2.5, 'press': 'light', 'after': 17}), ('leap', {'begin': 0, 'near': 9, 'boss': 'leap', 't': .92}), ('two', {'begin': 1, 'near': 5, 'boss': 'scissor', 't': .6}), ('three', {'begin': 2, 'near': 5.5, 'eyes': ['left', 'heal', 'greed'], 'n': 60})]
if len(sys.argv) > 1: S = [s for s in S if s[0] in sys.argv[1:]]
for n, o in S:
    with Page(1280, 720) as p:
        p.wait_for_function('window.ready', timeout=40000); print(n, p.evaluate(DRIVE, o)); p.wait_for_timeout(700); p.screenshot(path=str(ROOT / f'shots/g_{n}.png'))
if len(S) == 6: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/g_{n}.png')] for n, _ in S], []), '-filter_complex', '[0][1]hstack[a];[2][3]hstack[b];[4][5]hstack[c];[a][b][c]vstack=3', str(ROOT / 'shots/game.png')], check=True)
