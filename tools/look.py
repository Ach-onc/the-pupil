"""Pictures of the real game, driven by hand:  python tools/look.py  -> shots/game.png"""
import subprocess
from pw import *
DRIVE = """async o => { const G = window.G; G.manual = true; const step = (n, i = {}) => { for (let k = 0; k < n; k++) G.frame(1/60, { x: 0, y: 0, lookX: 0, lookY: 0, press: null, ...i }); };
 if (o.begin !== undefined) { G.begin(o.begin); if (o.begin) { await new Promise(r => setTimeout(r, 520)); } step(110, { y: o.begin ? 0 : 0 }); }
 if (o.eyes) for (const e of o.eyes) { G.fight.learn.n[e] = 9; G.fight.learn.of[e] = 9; G.fight.learn.open[e] = true; }
 const f = G.fight, b = f.boss, y = f.you; if (o.near) { y.pos.set(b.pos.x, 0, b.pos.z + o.near); step(40); }
 if (o.boss) { b.wait = 99; b.chain = 0; f.swing(o.boss, .1); b.chain = 0; let g = 0; while (b.t < o.t && g++ < 400) step(1); } if (o.do) { b.wait = 99; (0, eval)(o.do); } if (o.press) { step(1, { press: o.press }); step(o.after || 10); } step(o.n || 0); return [G.state, f.phase, Math.round(b.hp), Math.round(y.hp), G.info().calls, G.info().triangles]; }"""
CLOSE = "(()=>{const b=G.fight.boss,y=G.fight.you;y.pos.set(b.pos.x,0,b.pos.z+3);b.wait=99})();"
S = [('title', {'n': 60}), ('sweep', {'begin': 0, 'near': 4.4, 'boss': 'sweep', 't': .72}), ('you', {'begin': 0, 'near': 2.5, 'press': 'light', 'after': 17}), ('leap', {'begin': 0, 'near': 9, 'boss': 'leap', 't': .92}), ('two', {'begin': 1, 'near': 5, 'boss': 'scissor', 't': .6}), ('three', {'begin': 2, 'near': 5.5, 'eyes': ['left', 'heal', 'greed'], 'n': 60})]
MORE = [('drown', {'begin': 1, 'near': 8, 'boss': 'drown', 't': 1.75}), ('garden', {'begin': 0, 'near': 5, 'boss': 'rise', 't': 2.1}), ('orb', {'begin': 0, 'near': 11, 'boss': 'orb', 't': 1.0}), ('run', {'begin': 0, 'near': 12, 'do': 'G.setLock(false);for(let k=0;k<70;k++)G.frame(1/60,{x:-.5,y:1,lookX:0,lookY:0,press:null,run:true})'}), ('smash', {'begin': 0, 'do': "G.fight.boss.pos.set(8,0,-11);G.fight.you.pos.set(5,0,-6);G.fight.smash(G.fight.pillars[1],.7,-.7,2)", 'n': 22}), ('rubble', {'begin': 0, 'do': "G.fight.boss.pos.set(8,0,-11);G.fight.you.pos.set(5,0,-6);G.fight.smash(G.fight.pillars[1],.7,-.7,2)", 'n': 150}),
 ('parry', {'begin': 0, 'near': 3, 'do': CLOSE + "G.fight.say('parry',{at:G.fight.boss.rig.j.tip.clone().setY(1.5)})", 'n': 4}), ('slam', {'begin': 0, 'near': 5, 'do': "G.fight.say('slam',{at:{x:1,y:0,z:0}})", 'n': 12}), ('burst', {'begin': 1, 'near': 7, 'do': "G.fight.say('burst',{at:G.fight.boss.pos.clone()})", 'n': 9}), ('wave', {'begin': 1, 'near': 9, 'boss': 'wave', 't': 1.1, 'n': 14}),
 ('gaze', {'begin': 1, 'near': 9, 'boss': 'gaze', 't': 1.55}), ('gaze2', {'begin': 1, 'near': 9, 'boss': 'gaze', 't': 2.72}), ('halo', {'begin': 1, 'near': 9, 'boss': 'halo', 't': 1.25}), ('stares', {'begin': 1, 'near': 8, 'boss': 'stares', 't': 1.95}), ('cyclone', {'begin': 1, 'near': 7, 'boss': 'cyclone', 't': 1.5}), ('blackout', {'begin': 2, 'near': 6, 'boss': 'blackout', 't': 1.40}), ('shades', {'begin': 2, 'near': 6, 'boss': 'shades', 't': 1.40}), ('moon', {'begin': 2, 'near': 9, 'boss': 'nightfall', 't': 2.2}), ('moon2', {'begin': 2, 'near': 9, 'boss': 'nightfall', 't': 2.55, 'n': 58}), ('tide', {'begin': 1, 'near': 8, 'boss': 'tide', 't': 1.42}), ('noose', {'begin': 2, 'near': 7, 'boss': 'noose', 't': 1.35}), ('well', {'begin': 2, 'near': 7, 'boss': 'collapse', 't': 1.7}),
 ('death', {'begin': 0, 'near': 3, 'do': 'G.fight.you.hp=1;G.fight.hurtYou(20,{id:"t"})', 'n': 150}), ('won', {'begin': 2, 'near': 3, 'do': 'G.fight.hurtBoss(99999,0,G.fight.boss.rig.j.chest,"light")', 'n': 190})]
if len(sys.argv) > 1: S = [s for s in S + MORE if s[0] in sys.argv[1:] or ('fx' in sys.argv and s in MORE)]
def film(s):
    n, o = s
    with Page(1280, 720) as p:
        p.wait_for_function('window.ready', timeout=40000); print(n, p.evaluate(DRIVE, o)); p.wait_for_timeout(700); p.screenshot(path=str(ROOT / f'shots/g_{n}.png'))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex: list(ex.map(film, S))
if 'fx' in sys.argv: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/g_{n}.png')] for n, _ in S], []), '-filter_complex', '[0][1]hstack[a];[2][3]hstack[b];[4][5]hstack[c];[6][7]hstack[d];[a][b][c][d]vstack=4', str(ROOT / 'shots/fx.png')], check=True)
elif len(S) == 6: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/g_{n}.png')] for n, _ in S], []), '-filter_complex', '[0][1]hstack[a];[2][3]hstack[b];[4][5]hstack[c];[a][b][c]vstack=3', str(ROOT / 'shots/game.png')], check=True)
