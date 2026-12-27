"""Does anything pile up when you try again and again?   python tools/leak.py"""
from pw import *
with Page(960, 540) as p:
    g = p.evaluate; p.wait_for_function('window.ready', timeout=20000); c = p.context.new_cdp_session(p); c.send('HeapProfiler.enable'); rows = []
    for i in range(13):
        g('n=>G.begin(n)', i % 3); p.wait_for_timeout(1000)
        if i % 3 == 0: c.send('HeapProfiler.collectGarbage'); rows.append([i, round(g('performance.memory.usedJSHeapSize') / 1e6), *g("[G.renderer.info.memory.geometries,G.renderer.info.memory.textures,G.renderer.info.programs.length]")]); print('restart %d: %d MB, %d shapes, %d pictures, %d shaders' % tuple(rows[-1]), flush=True)
    a, b = rows[1], rows[-1]; bad = b[1] > a[1] * 1.25 or b[2] > a[2] * 1.1; print('FAIL it piles up' if bad else 'ok   nothing piles up', p.errors[:2])
