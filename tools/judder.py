"""Does the picture move evenly?  Steps the game at a fixed rate and looks for frames that move too far or too little compared to their neighbours.   python tools/judder.py [fps]"""
import sys; from pw import *
fps = float((sys.argv + ['55'])[1])
JS = r"""([ph,fps,mode])=>{ G.manual=true; G.begin(ph); return new Promise(r=>setTimeout(r,520)).then(()=>{ const f=G.fight, V=f.you.pos.constructor, no={x:0,y:0,lookX:0,lookY:0,press:null}, rec={}; G.feel.shake=0; let k=0; const put=(n,v)=>{(rec[n]||=[]).push([v.x,v.y,v.z])}; const N=mode==='walk'?300:700; const tag=[];
  for(let i=0;i<60;i++){f.boss.wait=9;f.boss.opener=null;f.you.safe=9;G.frame(1/fps,no)}
  for(let i=0;i<N;i++){ f.you.safe=9; f.you.st=100; f.you.max=f.you.hp=1e6; if(mode==='walk')f.boss.wait=9; else if(f.boss.kind==='free')f.boss.wait=Math.min(f.boss.wait,.2);
    G.frame(1/fps,{...no,x:mode==='walk'?1:.6,y:mode==='walk'?0:.3,run:false}); const c=G.cam; c.updateMatrixWorld(); const S=v=>v.clone().project(c); put('you, on screen',S(f.you.rig.j.hips)); put('him, on screen',S(f.boss.rig.j.hips)); put('his body',f.boss.rig.j.hips); put('your body',f.you.rig.j.hips); put('his sword hand',f.boss.rig.j.haR); put('camera',c.position); const q=new V(0,0,-1).applyQuaternion(c.quaternion); put('camera turn',q); tag.push((f.boss.move&&f.boss.kind==='move'?f.boss.move.id:f.boss.kind)+(f.stop>0?' stop':'')); }
  const out={}; for(const n in rec){ const P=rec[n], v=[]; for(let i=1;i<P.length;i++)v.push(Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1],n.includes('screen')?0:P[i][2]-P[i-1][2])); const mean=v.reduce((a,b)=>a+b,0)/v.length; let bad=0,rough=0; const at={}; for(let i=1;i<v.length-1;i++){ const m=(v[i-1]+v[i+1])/2, d=Math.abs(v[i]-m); rough+=d; if(tag[i].includes('stop')||tag[i+1].includes('stop')||tag[i-1]?.includes('stop'))continue; if(d>.45*m&&m>mean*.5||d>mean*3){bad++;at[tag[i+1]]=(at[tag[i+1]]||0)+1} } out[n]=[mean,rough/v.length/mean,bad,at]; } return out; }); }"""
with Page(1280, 720) as p:
    p.wait_for_function('window.ready')
    for mode in ('walk', 'fight'):
        for ph in (0, 1, 2):
            r = p.evaluate(JS, [ph, fps, mode]); print(f'{mode}, phase {ph + 1}, {fps:.0f} fps')
            for n, (m, ro, bad, at) in r.items(): print(f'   {n:16} unevenness {ro * 100:5.1f}%   jumps {bad:3}  {dict(sorted(at.items(), key=lambda x: -x[1])[:5]) if bad else ""}')
