"""Bundle a JS test and run it in headless Chrome, printing its logs:   python tools/js.py tools/check_x.js [args...]"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import build
R = build.R; sys.stdout.reconfigure(encoding='utf-8')
code = build.bundle(sys.argv[1], False)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True, args=['--allow-file-access-from-files']); pg = b.new_page(); bad = []
    pg.on('console', lambda m: print(m.text, flush=True)); pg.on('pageerror', lambda e: (bad.append(1), print('ERR', e)))
    (R / 'shots').mkdir(exist_ok=True); (R / 'shots/blank.html').write_text('<!doctype html>'); pg.goto((R / 'shots/blank.html').as_uri())
    pg.evaluate('a=>{window.args=a}', sys.argv[2:])
    pg.expose_function('readFile', lambda f: __import__('base64').b64encode((R / f).read_bytes()).decode())
    try: pg.evaluate(code + ';\nwindow.done')
    except Exception as e: bad.append(1); print('FAILED', str(e).split('\n')[0])
    b.close(); sys.exit(1 if bad else 0)
