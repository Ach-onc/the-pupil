"""Bot fights, two at a time, at low priority, waiting whenever the processor is hot, so a laptop stays cool:  python tools/bots.py [seconds each] [first seed] [bot...]"""
import pathlib, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf8')
R = pathlib.Path(__file__).resolve().parent.parent; a = sys.argv[1:]; secs, seed = (a + ['20', '1'][len(a):])[:2]; who = a[2:] or ['expert', 'good', 'average', 'newbie', 'lefty', 'lefty:dumb', 'greedy', 'parrier', 'masher']
LOW = getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)
def heat():
    try: return float(subprocess.run(['powershell', '-NoProfile', '-Command', r"(Get-Counter '\Thermal Zone Information(*)\Temperature').CounterSamples[0].CookedValue - 273.15"], capture_output=True, text=True, timeout=15).stdout)
    except Exception: return 0
def run(w):
    for _ in range(20):
        if heat() < 78: break
        time.sleep(3)
    return subprocess.run([sys.executable, str(R / 'tools/js.py'), 'tools/balance.js', secs, seed, w], cwd=R, capture_output=True, text=True, encoding='utf8', creationflags=LOW).stdout
with ThreadPoolExecutor(2) as p:
    for out in p.map(run, who): print(out, end='', flush=True)
