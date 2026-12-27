"""Film strips of the victory dances, one row each:  python tools/dance.py  -> shots/dance.png"""
import subprocess
from pw import *
with Page(330, 400) as p:
    p.wait_for_function('window.ready', timeout=40000); p.evaluate("() => { G.manual = true; G.begin(2); }"); p.wait_for_timeout(1000); p.add_style_tag(content='body > *:not(canvas) { opacity: 0 !important }')
    F = "n => { for (let i = 0; i < n; i++) G.frame(1/60, { x: 0, y: 0, lookX: 0, lookY: 0, press: null }); }"; p.evaluate(F, 60); p.evaluate('() => { const f = G.fight; f.you.safe = 99; f.hurtBoss(99999, 0, f.boss.rig.j.chest, "light"); }'); p.evaluate(F, 200); p.wait_for_timeout(4400); fs = []
    p.evaluate("""() => { const G = window.G, R = G.post.render.bind(G.post); G.post.render = (s, c, w) => { const y = G.fight.you, a = y.yaw + .25; c.fov = 40; c.position.set(y.pos.x - Math.sin(a) * 3.1, 1.2, y.pos.z - Math.cos(a) * 3.1); c.lookAt(y.pos.x, .95, y.pos.z); c.updateProjectionMatrix(); c.updateMatrixWorld(); R(s, c, w); }; }""")
    for e in range(6):
        for k in range(8): p.evaluate("t => { let n = 0; while (G.fight.dance < t && n++ < 400) G.frame(1/60, { x: 0, y: 0, lookX: 0, lookY: 0, press: null }); }", e * 5 + (1 + k * .125 if k < 5 else 3.25 + (k - 5) * .125)); f = str(ROOT / f'shots/dn{e}{k}.png'); p.screenshot(path=f); fs.append(f)
    print(p.errors[:3])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', f] for f in fs], []), '-filter_complex', ''.join(''.join(f'[{r * 8 + k}]' for k in range(8)) + f'hstack=8[r{r}];' for r in range(6)) + ''.join(f'[r{r}]' for r in range(6)) + 'vstack=6', str(ROOT / 'shots/dance.png')], check=True)
