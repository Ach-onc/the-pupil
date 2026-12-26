"""Contact sheet of the effects:  python tools/sheet_fx.py  -> shots/effects.png"""
import pw, build
from pw import *
(ROOT / 'shots/fx.html').write_text('<!doctype html><body><script>' + build.bundle('tools/sheet_fx.js', False).replace('</script', '<\\/script') + '</script>', 'utf-8')
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=pw.ARGS); g = b.new_page(viewport={'width': 2080, 'height': 1400}); g.on('console', lambda m: print(m.text[:900])); g.on('pageerror', lambda e: print('ERR', str(e)[:900])); g.goto((ROOT / 'shots/fx.html').as_uri())
    try: g.wait_for_function('window.ready', timeout=25000)
    except Exception as e: print('not ready')
    g.screenshot(path=str(ROOT / 'shots/effects.png')); b.close()
