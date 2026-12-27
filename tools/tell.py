"""What you see just before each attack lands, through the game's own camera.   python tools/tell.py out=name [phase=0] sweep thrust ...  -> shots/<name>.jpg   (three pictures per attack: early, wound up, just before it hits)"""
import subprocess
from pw import *
ids = [a for a in sys.argv[1:] if '=' not in a]; o = dict(a.split('=') for a in sys.argv[1:] if '=' in a); ph = int(o.get('phase', 0)); out = o.get('out', 'tell')
SET = "async p=>{G.manual=true;G.begin(p);await new Promise(r=>setTimeout(r,560));const s={x:0,y:0,lookX:0,lookY:0,press:null};G.still=s;G.fight.boss.opener=null;for(let i=0;i<130;i++){G.fight.boss.wait=99;G.frame(1/60,s)}}"
GO = "([id,d])=>{const f=G.fight,b=f.boss,y=f.you;b.free(.01);b.wait=99;b.chain=0;f.shots.length=0;b.pos.set(0,0,-3);y.free(.01);y.pos.set(0,0,-3+d);y.hp=y.max=1e6;for(let i=0;i<70;i++){b.wait=99;b.pos.set(0,0,-3);G.frame(1/60,G.still)}f.swing(id,.18);b.chain=0;b.hold=0;b.trap=null;return b.move.hit[0]?b.move.hit[0][0]:1}"
TO = "t=>{const b=G.fight.boss;let g=0;while(b.t<t&&b.kind==='move'&&g++<900){b.wait=99;b.chain=0;G.frame(1/120,G.still)}}"
with Page(560, 400) as p:
    p.wait_for_function('window.ready', timeout=40000); p.add_style_tag(content='#hud,#toast{display:none!important}'); p.evaluate(SET, ph); fs = []
    for i in ids:
        h = p.evaluate(GO, [i, float(o.get('d', 4.6))])
        for k, t in enumerate((h * .45, h - .14, h + .06)): p.evaluate(TO, t); f = ROOT / f'shots/t_{out}_{i}_{k}.png'; p.screenshot(path=str(f)); fs.append(f)
        print(i, 'hits at', round(h, 2), flush=True)
    print(p.errors[:3])
n = len(fs); cols = 6
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(f)] for f in fs], []), '-filter_complex', ''.join(f'[{i}]scale=320:-1[v{i}];' for i in range(n)) + ''.join(f'[v{i}]' for i in range(n)) + f'xstack=inputs={n}:fill=black:layout=' + '|'.join('+'.join(['w0'] * (i % cols) or ['0']) + '_' + ('+'.join(['h0'] * (i // cols)) or '0') for i in range(n)), '-q:v', '3', str(ROOT / f'shots/{out}.jpg')], check=True); [f.unlink() for f in fs]
