"""Does a whole fight get heavier as it goes on?  Plays all three phases in one go, live in Brave at 1440p.   python tools/whole.py [seconds per phase]"""
import sys, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; sec = int((sys.argv + ['24'])[1])
JS = r"""()=>{ window.D=[]; let l=0; const f0=G.post.render; G.post.render=function(...a){ const n=performance.now(); f0.apply(this,a); const i=G.info(); if(l) D.push([n-l,performance.now()-n,i.calls,i.triangles]); l=n; }; const F=G.frame; }"""
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path=r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe', args=['--allow-file-access-from-files', '--mute-audio', '--enable-gpu', '--autoplay-policy=no-user-gesture-required', '--enable-precise-memory-info']); g = b.new_page(viewport={'width': 2560, 'height': 1300}); g.on('pageerror', lambda e: print('ERR', e))
    g.goto((R / 'index.html').as_uri()); g.wait_for_function('window.ready', timeout=60000); g.mouse.click(5, 5); g.evaluate('()=>{G.begin(0);window.keepUp=setInterval(()=>{const y=G.fight.you;y.max=y.hp=1e6;y.st=100;if(!window.kill)G.fight.boss.hp=Math.max(G.fight.boss.hp,G.fight.boss.max*.4)},100)}'); g.wait_for_timeout(2500); g.evaluate(JS); c = g.context.new_cdp_session(g); c.send('Performance.enable'); last = [None]
    def tell(name):
        D = g.evaluate('()=>{const d=D;window.D=[];return d}'); m = {x['name']: x['value'] for x in c.send('Performance.getMetrics')['metrics']}; busy = '' if not last[0] else f"{(m['TaskDuration'] - last[0][0]) / (m['Timestamp'] - last[0][1]) * 100:.0f}%"; last[0] = (m['TaskDuration'], m['Timestamp']); t = sum(d[0] for d in D) / 1000
        x = g.evaluate('()=>({p:G.fight.phase+1,loose:G.crash.loose.length,down:G.fight.pillars.filter(q=>!q.up).length,scale:G.scale,geo:G.renderer.info.memory.geometries,tex:G.renderer.info.memory.textures})')
        print(f"{name:9} fps {len(D) / t:.0f} late {sum(d[0] > 23 for d in D):3} | busy {busy:4} draw code {sum(d[1] for d in D) / len(D):.1f} ms, draws {sum(d[2] for d in D) / len(D):.0f}, triangles {sum(d[3] for d in D) / len(D) / 1e6:.2f} M | heap {m['JSHeapUsedSize'] / 1e6:.0f} MB, nodes {m['Nodes']:.0f} | {x}", flush=True)
    for ph in range(3):
        for i in range(sec):
            g.keyboard.down('KeyW'); g.wait_for_timeout(500); g.keyboard.up('KeyW'); g.keyboard.press('Space') if i % 3 == 0 else g.mouse.click(900, 500); g.wait_for_timeout(450)
            if i % 12 == 11: tell(f'phase {ph + 1}')
        if ph < 2: g.evaluate('()=>{window.kill=1;G.fight.you.safe=9;G.fight.hurtBoss(99999,0,G.fight.boss.rig.j.chest,"light")}'); g.wait_for_function('n=>G.fight.phase===n&&!G.fight.changing', arg=ph + 1, timeout=25000); g.evaluate('window.kill=0'); tell('scene')
    b.close()
