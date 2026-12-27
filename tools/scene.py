"""Film strips of his entrance and the scenes between the phases:  python tools/scene.py 0 | 1 | 2 [times…]  -> shots/scene0.png …"""
import subprocess
from pw import *
START = """async o => { const G = window.G; G.manual = true; const idle = { x: 0, y: 0, lookX: 0, lookY: 0, press: null }; if (o.phase < 0) { G.begin(0, true); return; } G.begin(o.phase); await new Promise(r => setTimeout(r, 560)); const f = G.fight; for (let k = 0; k < 100; k++) G.frame(1/60, idle); f.boss.wait = 99; if (!o.phase) for (const k of ['left', 'heal']) { f.learn.n[k] = f.learn.of[k] = 9; } for (let k = 0; k < 60; k++) G.frame(1/60, idle); f.you.safe = 99; f.hurtBoss(99999, 0, f.boss.rig.j.chest, 'light'); }"""
TO = """t => { const G = window.G, idle = { x: 0, y: 0, lookX: 0, lookY: 0, press: null }; let n = 0; while (n++ < 900 && (G.fight.changing ? G.fight.changing.t < t : false)) G.frame(1/60, idle); return [G.fight.changing?.t.toFixed(2), n]; }"""
AT = {0: [.02, .6, 1.2, 1.6, 2.0, 2.2, 2.36, 2.42, 2.7, 3.3, 3.75, 4.0, 4.6, 5.3, 6.0], 1: [.15, .6, 1.0, 1.3, 2.0, 3.1, 3.55, 3.85, 4.05, 4.18, 4.35, 4.62, 4.9, 5.1, 5.4, 6.2, 6.45, 6.9, 7.3, 7.7, 8.2, 8.7, 9.3, 9.85], 2: [.6, 1.3, 1.8, 2.1, 2.2, 2.35, 2.55, 2.8, 3.1, 3.25, 3.6, 3.85, 4.2, 5.0, 6.0, 7.2, 7.5, 8.2, 9.4, 10.2, 11.6]}
which = int(sys.argv[1]) if len(sys.argv) > 1 else 1; times = [float(x) for x in sys.argv[2:]] or AT[which]; fs = []
with Page(800, 450) as p:
    p.wait_for_function('window.ready', timeout=40000); p.evaluate(START, dict(phase=which - 1))
    for i, t in enumerate(times): print(t, p.evaluate(TO, t)); p.wait_for_timeout(40); f = str(ROOT / f'shots/sc{which}_{i}.png'); p.screenshot(path=f); fs.append(f)
    print(p.errors[:4])
n = len(fs); c = 3 if n % 3 == 0 else 1; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', f] for f in fs], []), '-filter_complex', ''.join(''.join(f'[{i + k}]' for k in range(c)) + f'hstack={c}[r{i}];' for i in range(0, n, c)) + ''.join(f'[r{i}]' for i in range(0, n, c)) + f'vstack={n // c}' if n > c > 1 else 'hstack=3' if c == 3 else 'null', str(ROOT / f'shots/scene{which}.png')], check=True)
