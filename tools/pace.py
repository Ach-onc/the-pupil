"""Which attacks drop frames, and how often does the game itself hold still (hit stops, slow motion)?  Live in Brave at 1440p.   python tools/pace.py <phase> [seconds] [window]"""
import sys, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; ph = int(sys.argv[1]); sec = int((sys.argv + ['40'])[2])
JS = r"""()=>{ window.D=[]; const f0=G.post.render; let l=0, lb=null; const gl=G.renderer.getContext(), X=gl.getExtension('EXT_disjoint_timer_query_webgl2'), Q=[]; window.GPU={};
  G.post.render=function(...a){ const n=performance.now(), f=G.fight, b=f.boss, id=(b.move&&b.kind==='move'?b.move.id:b.kind); const p=b.rig.j.haR.clone(), y=f.you.rig.j.haR.clone(), c=G.cam.position.clone(); let q=null; if(X&&Q.length<40){ q=gl.createQuery(); gl.beginQuery(X.TIME_ELAPSED_EXT,q); } f0.apply(this,a); if(q){ gl.endQuery(X.TIME_ELAPSED_EXT); Q.push([q,id]); } const e=performance.now()-n;
    while(Q.length&&gl.getQueryParameter(Q[0][0],gl.QUERY_RESULT_AVAILABLE)){ const [q2,i2]=Q.shift(); (GPU[i2]||=[]).push(gl.getQueryParameter(q2,gl.QUERY_RESULT)/1e6); gl.deleteQuery(q2); }
    if(l) D.push([n-l, id, lb?p.distanceTo(lb[0]):0, lb?c.distanceTo(lb[2]):0, f.stop>0?1:0, e, f.shots.length, f.time]); l=n; lb=[p,y,c]; }; }"""
with sync_playwright() as p:
    real = 'window' in sys.argv; b = p.chromium.launch(headless=not real, executable_path=r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe', args=['--start-maximized', '--allow-file-access-from-files', '--mute-audio', '--enable-gpu', '--autoplay-policy=no-user-gesture-required']); g = b.new_page(no_viewport=True) if real else b.new_page(viewport={'width': 2560, 'height': 1300}); g.on('pageerror', lambda e: print('ERR', e))
    g.goto((R / 'index.html').as_uri()); g.wait_for_function('window.ready', timeout=60000); g.mouse.click(5, 5); g.evaluate('n=>{G.begin(n);setInterval(()=>{const y=G.fight.you;y.max=y.hp=1e6;G.fight.boss.hp=G.fight.boss.max*.6},200)}', ph); g.wait_for_timeout(2500); g.evaluate(JS)
    for i in range(sec): g.keyboard.down('KeyW'); g.wait_for_timeout(500); g.keyboard.up('KeyW'); g.keyboard.press('Space') if i % 3 == 0 else g.mouse.click(900, 500); g.wait_for_timeout(450)
    D = g.evaluate('D'); print('screen', g.evaluate('[innerWidth,innerHeight,devicePixelRatio,document.visibilityState,document.hasFocus()].join()'), 'sharpness', g.evaluate('G.scale'), 'lite', g.evaluate('!!G.post.lite')); U = g.evaluate('GPU'); b.close()
t = sum(d[0] for d in D) / 1000; med = sorted(d[0] for d in D)[len(D) // 2]; late = [d for d in D if d[0] > med * 1.25]
print(f'phase {ph + 1}: {len(D) / t:.0f} fps, usual gap {med:.1f} ms, late frames {len(late)} of {len(D)} ({len(late) / t * 60:.0f} a minute), hit stop {sum(d[4] for d in D) / len(D) * 100:.0f}% of frames, {sum(1 for a, c in zip(D, D[1:]) if c[4] and not a[4]) / t * 60:.0f} stops a minute, game time ran {(D[-1][7] - D[0][7]) / t * 100:.0f}%')
big = [(round(sum(x[0] for x in D[:i]) / 1000, 1), round(d[0]), d[1]) for i, d in enumerate(D) if d[0] > 45]; print('  long ones (at s, ms, during):', big[:14]); H = [0] * 8
for d in D: H[min(7, int(d[0] // 6.06))] += 1
print('  screen refreshes per frame:', {i: h for i, h in enumerate(H) if h}); ids = {}
for d in D: ids.setdefault(d[1], []).append(d)
for k, v in sorted(ids.items(), key=lambda x: -sum(d[0] > med * 1.25 for d in x[1]) / len(x[1])):
    if len(v) > 12: w = sorted(U.get(k, [0])); print(f'  {k:10} late {sum(d[0] > med * 1.25 for d in v):3} of {len(v):4} | code to draw {sorted(d[5] for d in v)[int(len(v) * .95)]:.1f} ms | chip {w[len(w) // 2]:.1f}, worst 5% {w[int(len(w) * .95)]:.1f} ms | shots up to {max(d[6] for d in v)}')
