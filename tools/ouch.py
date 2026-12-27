"""What a hit on you looks like: right away, a moment later, and nearly gone. Also whether the first one freezes.   python tools/ouch.py -> shots/ouch.jpg"""
import subprocess
from pw import *
with Page(960, 540) as p:
    p.wait_for_function('window.ready'); p.mouse.click(5, 5); p.evaluate('G.begin(0)'); p.wait_for_function('!G.fight.changing&&G.state==="play"', timeout=20000); p.evaluate("()=>{G.fight.you.safe=0;G.fight.boss.opener=null;G.fight.boss.wait=99;G.fight.you.pos.set(0,0,2);G.fight.boss.pos.set(0,0,-2)}"); p.wait_for_timeout(500)
    p.evaluate("()=>{window.F=[];let l=performance.now();const f=()=>{const n=performance.now();F.push(n-l);l=n;requestAnimationFrame(f)};requestAnimationFrame(f);G.fight.swing('sweep',.18);G.fight.boss.chain=0}"); p.wait_for_timeout(2600); print('first hit, live: worst frame', p.evaluate('Math.round(Math.max(...F.slice(2)))'), 'ms, health', p.evaluate('Math.round(G.fight.you.hp)'))
    p.evaluate("()=>{G.manual=true;G.S={x:0,y:0,lookX:0,lookY:0,press:null};for(let i=0;i<240;i++){G.fight.boss.wait=99;G.frame(1/60,G.S)};const f=G.fight;f.you.pos.set(0,0,2);f.boss.pos.set(0,0,-2);f.swing('sweep',.18);f.boss.chain=0;f.boss.hold=0;f.boss.trap=null;const h=f.you.hp;let g=0;while(f.you.hp===h&&g++<300)G.frame(1/120,G.S)}")
    for i, n in enumerate((2, 14, 22, 40)): p.evaluate("n=>{for(let i=0;i<n;i++)G.frame(1/60,G.S)}", n); p.screenshot(path=str(ROOT / f'shots/o{i}.png'))
    print(p.errors[:3])
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/o{i}.png')] for i in range(4)], []), '-filter_complex', '[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack', '-q:v', '3', str(ROOT / 'shots/ouch.jpg')], check=True)
