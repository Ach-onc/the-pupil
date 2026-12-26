"""Close-up pictures of both fighters:  python tools/close.py  -> shots/close.png"""
import subprocess
from pw import *
GO = """async o => { const G = window.G; if (!G.closeup) { G.manual = true; const R = G.post.render.bind(G.post); G.post.render = (s, c, w) => { const k = G.closeup; if (k) { const j = G.fight[k.who].rig.j, p = j[k.at || 'chest'], yaw = G.fight[k.who].rig.yaw + k.turn; c.position.set(p.x - Math.sin(yaw) * k.d, p.y + (k.up || 0), p.z - Math.cos(yaw) * k.d); c.fov = k.fov || 38; c.updateProjectionMatrix(); c.lookAt(p.x, p.y + (k.aim || 0), p.z); c.updateMatrixWorld(); } R(s, c, w); }; }
 const step = (n, i = {}) => { for (let k = 0; k < n; k++) G.frame(1/60, { x: 0, y: 0, lookX: 0, lookY: 0, press: null, ...i }); }; G.closeup = null; G.begin(o.begin || 0); await new Promise(r => setTimeout(r, 560)); const f = G.fight, b = f.boss, y = f.you; f.boss.wait = 99; step(100); y.pos.set(b.pos.x, 0, b.pos.z + (o.near || 4)); b.wait = 99; step(130); b.wait = 99;
 if (o.boss) { b.wait = 99; b.chain = 0; f.swing(o.boss, .1); b.chain = 0; let g = 0; while (b.t < o.t && g++ < 400) step(1); } if (o.press) { step(1, { press: o.press }); step(o.after || 10); } G.closeup = o.c; step(1); }"""
S = [('a', dict(c=dict(who='boss', turn=.5, d=3.6, up=.2, aim=-.45))), ('b', dict(boss='sweep', t=.86, c=dict(who='boss', turn=-.5, d=4.2, up=0, aim=-.5))), ('c', dict(c=dict(who='boss', turn=.25, d=1.5, up=.05, at='head'))), ('d', dict(begin=1, boss='scissor', t=.6, near=5, c=dict(who='boss', turn=.3, d=4.6, up=.3, aim=-.4))),
     ('e', dict(c=dict(who='you', turn=2.6, d=2.6, up=.3, aim=-.35))), ('f', dict(c=dict(who='you', turn=.5, d=2.4, up=.1, aim=-.35))), ('g', dict(press='light', after=17, near=2.5, c=dict(who='you', turn=1.9, d=2.8, up=.2, aim=-.3))), ('h', dict(press='dodge', after=14, c=dict(who='you', turn=1.6, d=3.2, up=.3, aim=-.1)))]
if len(sys.argv) > 1: S = [s for s in S if s[0] in sys.argv[1:]]
with Page(700, 760) as p:
    p.wait_for_function('window.ready', timeout=40000); p.add_style_tag(content='body > *:not(canvas) { opacity: 0 !important }')
    for n, o in S: p.evaluate(GO, o); p.wait_for_timeout(250); p.screenshot(path=str(ROOT / f'shots/c_{n}.png'))
if len(S) == 8: subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/c_{n}.png')] for n, _ in S], []), '-filter_complex', '[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack', str(ROOT / 'shots/close.png')], check=True)
