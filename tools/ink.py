"""Frame by frame pictures of an eye opening and of a heavy blow:  python tools/ink.py  -> shots/ink.png"""
import subprocess
from pw import *
GO = """async o => { const G = window.G; G.manual = true; const idle = { x: 0, y: 0, lookX: 0, lookY: 0, press: null }, step = n => { for (let k = 0; k < n; k++) G.frame(1/60, idle); }; if (o.start) { G.begin(o.begin || 0); await new Promise(r => setTimeout(r, 560)); const f = G.fight, b = f.boss, y = f.you; step(110); y.pos.set(b.pos.x, 0, b.pos.z + (o.near || 5)); b.wait = 99; step(60); b.wait = 99; if (o.swing) { f.swing(o.swing, .1); b.chain = 0; while (b.t < o.t) step(1); } if (o.eye) for (const k of o.eye) f.learn.n[k] = f.learn.of[k] = 9; if (o.do) (0, eval)(o.do); } step(o.n); }"""
RUN = [('eye', dict(eye=['left'], near=5), (1, 5, 5, 8, 14, 60)), ('blow', dict(near=2.6, swing='sweep', t=.3, do="G.fight.say('cut',{at:G.fight.boss.rig.j.chest.clone(),id:'riposte',strong:true})"), (1, 2, 1, 3, 4, 20))]
RUN = [r for r in RUN if len(sys.argv) < 2 or r[0] in sys.argv]; rows = []
with Page(960, 540) as p:
    p.wait_for_function('window.ready', timeout=40000)
    for name, o, ns in RUN:
        for i, n in enumerate(ns): p.evaluate(GO, dict(o, start=i == 0, n=n)); p.wait_for_timeout(60); f = str(ROOT / f'shots/i_{name}{i}.png'); p.screenshot(path=f); rows.append(f)
n = len(rows); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', f] for f in rows], []), '-filter_complex', ''.join(f'[{i}][{i+1}]hstack[r{i}];' for i in range(0, n, 2)) + ''.join(f'[r{i}]' for i in range(0, n, 2)) + f'vstack={n//2}', str(ROOT / 'shots/ink.png')], check=True)
