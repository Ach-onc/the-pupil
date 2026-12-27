"""Where does the processor time go, and where does the picture hitch?  Plays live in Brave at 1440p.   python tools/hot.py [phase]"""
import sys, pathlib, collections, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import build
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; ph = int(sys.argv[1]) if len(sys.argv) > 1 else 1
build.build(False, 'shots/_hot.html')
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path=r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe', args=['--allow-file-access-from-files', '--mute-audio', '--enable-gpu', '--autoplay-policy=no-user-gesture-required']); g = b.new_page(viewport={'width': 2560, 'height': 1300}); g.on('pageerror', lambda e: print('ERR', e))
    g.goto((R / 'shots/_hot.html').as_uri()); g.wait_for_function('window.ready', timeout=60000); g.mouse.click(5, 5)
    g.evaluate('n=>{G.begin(n);setInterval(()=>{const y=G.fight.you;y.max=y.hp=1e6},200)}', ph); g.wait_for_timeout(3000)
    def play(sec):
        for i in range(sec): g.keyboard.down('KeyW'); g.wait_for_timeout(600); g.keyboard.up('KeyW'); g.keyboard.press('Space') if i % 3 == 0 else g.mouse.click(900, 500); g.wait_for_timeout(400)
    g.evaluate("""()=>{window.F=[];const R=G.renderer,o=G.post.render;let l=performance.now();const f=()=>{const n=performance.now();F.push([n-l,(G.fight.boss.move||{}).id,R.info.programs.length,G.drawn]);l=n;requestAnimationFrame(f)};requestAnimationFrame(f)}"""); play(18)
    F = g.evaluate('F'); d = sorted(x[0] for x in F); n = len(d); sm = subprocess.run('nvidia-smi --query-gpu=power.draw,temperature.gpu --format=csv,noheader', capture_output=True, text=True).stdout.strip()
    print(f'live: {n} refreshes, middle {d[n//2]:.1f} ms, worst 1% {d[int(n*.99)]:.1f}, worst {d[-1]:.0f} | over 25 ms: {sum(x > 25 for x in d)}, over 50: {sum(x > 50 for x in d)} | {sm} | drawn per s {(F[-1][3]-F[0][3])/sum(d)*1000:.0f}, sharpness {g.evaluate("G.scale")}')
    for i, x in enumerate(F):
        if x[0] > 40: print('   hitch', round(x[0]), 'ms at', round(sum(y[0] for y in F[:i]) / 1000, 1), 's, move', x[1], 'shaders', F[i-1][2], '->', x[2])
    c = g.context.new_cdp_session(g); c.send('Profiler.enable'); c.send('Profiler.setSamplingInterval', {'interval': 250}); c.send('Profiler.start'); play(8); P = c.send('Profiler.stop')['profile']; N = {x['id']: x for x in P['nodes']}; tot = (P['endTime'] - P['startTime']) / 1000; self_ = collections.Counter(); inc = collections.Counter(); par = {k: x['id'] for x in P['nodes'] for k in x.get('children', [])}
    for s, dt in zip(P['samples'], P['timeDeltas']):
        nm = lambda i: N[i]['callFrame']['functionName'] or '?' + str(N[i]['callFrame']['lineNumber']); self_[nm(s)] += dt / 1000; seen = set(); i = s
        while i: seen.add(nm(i)); i = par.get(i)
        for q in seen: inc[q] += dt / 1000
    print('busy', f'{100 - self_["(idle)"] / tot * 100:.0f}%'); print('own time:', ', '.join(f'{k} {v/tot*100:.1f}%' for k, v in self_.most_common(26))); print('with everything it calls:', ', '.join(f'{k} {v/tot*100:.1f}%' for k, v in inc.most_common(60)))
    b.close()
