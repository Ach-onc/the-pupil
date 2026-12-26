"""Contact sheets of moves:  python tools/sheet.py you light1 light2 ...  |  boss sweep ...   -> shots/sheet_<who>.png"""
import subprocess
from pw import *
who, ids = sys.argv[1], sys.argv[2:]
with Page(1800, 280) as p:
    p.wait_for_function('window.ready')
    for i in ids: p.evaluate('([w,i])=>new Promise(r=>requestAnimationFrame(()=>{sheet(w,i);r()}))', [who, i]); p.screenshot(path=str(ROOT / f'shots/m_{i}.png'))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum([['-i', str(ROOT / f'shots/m_{i}.png')] for i in ids], []), '-filter_complex', f'vstack={len(ids)}' if len(ids) > 1 else 'null', str(ROOT / f'shots/sheet_{who}.png')], check=True)
