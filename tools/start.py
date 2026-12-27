"""What freezes in the first seconds of a phase?   python tools/start.py [phase,phase...]"""
import sys; from pw import *
JS = r"""()=>{ window.D=[]; const R=G.renderer, gl=R.getContext(), T={}; const wrap=(o,k,n)=>{const f=o[k];o[k]=function(...a){const t=performance.now(),v=f.apply(this,a);T[n]=(T[n]||0)+performance.now()-t;return v}};
 wrap(G.post,'render','draw'); wrap(G.world,'bake','bake'); wrap(G.crash,'update','physics'); for(const k of ['linkProgram','getProgramParameter','getShaderParameter','texImage2D','texSubImage2D','texImage3D','bufferData','readPixels','getProgramInfoLog','checkFramebufferStatus','renderbufferStorageMultisample','texStorage2D','drawElements','drawArrays','drawElementsInstanced']) wrap(gl,k,'gl.'+k); for(const k of ['play','drop','tick','keep','muffle']) if(G.sound[k]) wrap(G.sound,k,'sound.'+k);
 let l=performance.now(), pr=0, tx=0; window.T0=l; const f=()=>{const n=performance.now(); const i=R.info; if(n-l>60) D.push([+((l-T0)/1000).toFixed(2),Math.round(n-l),G.fight.phase+1,G.state,(i.programs.length-pr)+' new shaders, '+(i.memory.textures-tx)+' new textures',Object.entries(T).filter(e=>e[1]>6).map(([k,v])=>k+' '+v.toFixed(0)).join(', ')]); for(const k in T)T[k]=0; pr=i.programs.length; tx=i.memory.textures; l=n; requestAnimationFrame(f)}; requestAnimationFrame(f)}"""
for order in (sys.argv[1:] or ['2', '1,2']):
    with Page(1920, 1080) as p:
        p.wait_for_function('window.ready'); p.wait_for_timeout(2500); p.mouse.click(5, 5); p.evaluate(JS); print('order', order)
        for ph in order.split(','):
            p.evaluate('n=>{D.length=0;T0=performance.now();G.begin(n);setTimeout(()=>{G.fight.you.max=G.fight.you.hp=1e6},700)}', int(ph)); p.wait_for_timeout(9000)
            for d in p.evaluate('D'): print('  ', *d)
