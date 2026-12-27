"""Does anything freeze the first time it appears?  Plays every big attack and both scenes live.   python tools/smooth.py 1|2|scenes [weak]"""
from pw import *
what, weak = sys.argv[1], 'weak' in sys.argv
WATCH = """()=>{window.F=[];let l=performance.now();const f=()=>{const n=performance.now();F.push([n,n-l]);l=n;requestAnimationFrame(f)};requestAnimationFrame(f);
 const S=G.sound,D=S.drop.bind(S);window.M=[];S.drop=async(n,o)=>{const t=performance.now();M.push([n,'asked',t]);await D(n,o);M.push([n,'playing',performance.now(),S.playing?.n])};}"""
with Page(1920, 1080, weak=weak) as p:
    p.wait_for_function('window.ready'); p.wait_for_timeout(1000); p.mouse.click(5, 5); p.evaluate('n=>G.begin(n)', 0 if what == 'scenes' else int(what)); p.wait_for_timeout(2500); p.evaluate(WATCH); worst = lambda t0: p.evaluate('t=>{const x=F.filter(f=>f[0]>t+20).map(f=>f[1]).sort((a,b)=>b-a);return [+(x[0]||0).toFixed(0),+(x[Math.floor(x.length*.02)]||0).toFixed(0)]}', t0); now = lambda: p.evaluate('performance.now()')
    p.evaluate('()=>{const f=G.fight;f.you.max=f.you.hp=1e6;f.boss.opener=null;f.boss.wait=99}')
    if what == 'scenes':
        for i in (1, 2):
            t = now(); p.evaluate('()=>{const f=G.fight;f.boss.wait=99;f.you.safe=99;f.hurtBoss(99999,0,f.boss.rig.j.chest,"light")}'); p.wait_for_timeout(20000); print(f'scene {i}: worst frame, worst 2%', worst(t), 'music', p.evaluate('t=>M.map(m=>[m[0],m[1],Math.round(m[2]-t)])', t), 'phase', p.evaluate('G.fight.phase+1'), flush=True); p.evaluate('()=>{M.length=0;G.fight.boss.opener=null;G.fight.boss.wait=99}')
    else:
        for r in range(2):
            for m in (('gaze', 'halo', 'stares', 'tide', 'cyclone') if what == '1' else ('blackout', 'shades', 'noose', 'nightfall', 'collapse', 'crescents', 'flares', 'echo', 'plunge')):
                t = now(); p.evaluate('m=>{const f=G.fight,b=f.boss;b.free();b.wait=99;b.chain=0;f.shots.length=0;b.pos.set(0,0,-3);f.you.free();f.you.pos.set(0,0,5);f.you.hp=1e6;f.swing(m,.16);b.chain=0}', m)
                for _ in range(10): p.wait_for_timeout(300 if r else 480); p.evaluate('()=>{G.fight.boss.wait=99;G.fight.boss.chain=0}')
                print(['first', 'again'][r], m.ljust(10), 'worst frame, worst 2%', worst(t), flush=True)
    print('errors', p.errors[:3], 'pixels', p.evaluate('G.scale'))
