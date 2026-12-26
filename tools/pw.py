"""Open the game in real Chrome on the good graphics card, for tests."""
import pathlib, sys
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(__file__).resolve().parent.parent
ARGS = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required', '--mute-audio']
class Page:
    def __init__(s, w=1600, h=900, q='', scale=1, weak=False, touch=False): s.w, s.h, s.q, s.scale, s.weak, s.touch = w, h, q, scale, weak, touch
    def __enter__(s):
        s.p = sync_playwright().start(); s.b = s.p.chromium.launch(channel='chrome', headless=True, args=[a for a in ARGS if not (s.weak and 'high_perf' in a)])
        s.page = s.b.new_context(viewport={'width': s.w, 'height': s.h}, device_scale_factor=s.scale, has_touch=s.touch).new_page(); s.errors = []; s.page.errors = s.errors
        s.page.on('console', lambda m: s.errors.append(m.text) if m.type in ('error', 'warning') and 'GPU stall' not in m.text and 'X3595' not in m.text else None); s.page.on('pageerror', lambda e: s.errors.append('PAGEERROR ' + str(e)))
        s.page.goto((ROOT / 'index.html').as_uri() + s.q); return s.page
    def __exit__(s, *a):
        for e in list(dict.fromkeys(s.errors))[:10]: print('!', e[:1500])
        s.b.close(); s.p.stop()
