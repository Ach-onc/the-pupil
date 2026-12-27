"""How hot does playing make the laptop?  Plays live in Brave at 1440p with a frame limit and reads the graphics chip's power.   python tools/watt.py <page> <limit> [phase] [detail]"""
import sys, subprocess, pathlib
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; page, cap, ph, pic = (sys.argv[1:] + ['1', '2'][len(sys.argv) - 3:])[:4]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, executable_path=r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe', args=['--allow-file-access-from-files', '--mute-audio', '--enable-gpu']); g = b.new_page(viewport={'width': 2560, 'height': 1300}); g.add_init_script('localStorage.pupil=JSON.stringify({cap:%s,pic:%s})' % (cap, pic))
    g.goto((R / page).as_uri()); g.wait_for_function('window.ready', timeout=60000); g.evaluate('n=>{G.begin(n);setInterval(()=>{const y=G.fight.you;y.max=y.hp=1e6;G.fight.boss.hp=G.fight.boss.max},200)}', int(ph)); g.wait_for_timeout(6000); n = g.evaluate('G.drawn'); W = []
    for _ in range(10): g.wait_for_timeout(1000); W.append([float(x) for x in subprocess.run('nvidia-smi --query-gpu=power.draw,utilization.gpu,temperature.gpu --format=csv,noheader,nounits', capture_output=True, text=True).stdout.split(',')])
    print(page, 'limit', cap, 'detail', pic, '| fps', round((g.evaluate('G.drawn') - n) / 10.5), '| watts', round(sum(w[0] for w in W) / 10), '| busy', round(sum(w[1] for w in W) / 10), '% |', W[-1][2], 'C', flush=True); b.close()
