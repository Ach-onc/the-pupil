"""Render the score in src/music.js to src/music/*.opus.  python tools/music.py [one.write two.hot …]   No names: whatever is out of date.
Prints loudness and balance, because whoever runs this may not have ears. shots/music gets an mp3 and a picture of each."""
import base64, hashlib, json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import build
sys.stdout.reconfigure(encoding='utf-8'); O = build.R / 'shots/music'; O.mkdir(parents=True, exist_ok=True); D = build.R / 'src/music'; D.mkdir(exist_ok=True); PAD = .25
ALL = ['two.write', 'three.write', 'two.hot', 'one.hot', 'one.write', 'three.hot', 'title.write']
src = (build.R / 'src/music.js').read_text(encoding='utf-8'); head, rest = src.split('export const PIECES', 1); tail = rest[rest.index('\n};\n'):]
def stamp(n): k, layer = n.split('.'); body = re.split(r'\n  (?=(?:title|one|two|three): )', rest); part = next(b for b in body if b.startswith(k + ':')); return hashlib.sha1((head + tail + part).encode()).hexdigest()[:12]
old = json.loads((O / 'stamps.json').read_text()) if (O / 'stamps.json').exists() else {}
names = sys.argv[1:] or [n for n in ALL if old.get(n) != stamp(n) or not (D / f'{n}.opus').exists()]
RAW = ['-f', 's16le', '-ar', '32000', '-ac', '2', '-i']
def ff(*a):
    r = subprocess.run(['ffmpeg', '-y', '-hide_banner', '-nostats', *a], capture_output=True, text=True, encoding='utf-8', errors='ignore')
    if r.returncode: raise SystemExit(r.stderr[-900:])
    return r.stderr
def keep(name, b): (O / f'{name}.raw').write_bytes(base64.b64decode(b))
def finish(n):
    f = O / f'{n}.raw'; d = f.read_bytes(); k = int(PAD * 32000) * 4; pad = O / f'{n}.pad'; pad.write_bytes(d[-k:] + d + d[:k])   # a bit of the end in front and of the start behind, so the game can loop without a click
    ff(*RAW, str(pad), '-c:a', 'libopus', '-b:a', '80k', str(D / f'{n}.opus')); pad.unlink(); ff(*RAW, str(f), '-b:a', '160k', str(O / f'{n}.mp3')); ff(*RAW, str(f), '-lavfi', 'showspectrumpic=s=900x260:legend=0:scale=log:fscale=log', str(O / f'{n}.png'))
    e = ff(*RAW, str(f), '-filter_complex', '[0]ebur128=peak=true[a]', '-map', '[a]', '-f', 'null', '-').split('Summary:')[-1]; g = lambda k: next((l.split()[1] for l in e.split('\n') if l.strip().startswith(k)), '?')
    v = [ff(*RAW, str(f), '-af', f'highpass=f={a},lowpass=f={b},volumedetect', '-f', 'null', '-').split('mean_volume: ')[1].split()[0] for a, b in ((20, 120), (120, 400), (400, 1500), (1500, 5000), (5000, 15000))]
    return f'{n:12} loudness {g("I:")} range {g("LRA:")} peak {g("Peak:")} | sub/low/mid/high/air {" ".join(v)} | {(D / f"{n}.opus").stat().st_size // 1024} KB'
if names:
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', headless=True); pg = b.new_page(); pg.on('console', lambda m: print(m.text, flush=True)); pg.on('pageerror', lambda e: print('ERR', e)); (build.R / 'shots/blank.html').write_text('<!doctype html>'); pg.goto((build.R / 'shots/blank.html').as_uri())
        pg.expose_function('saveTune', keep); pg.evaluate('a=>{window.args=a}', names); pg.evaluate(build.bundle('tools/music.js', False) + ';\nwindow.done'); b.close()
    with ThreadPoolExecutor(2) as ex: print('\n'.join(ex.map(finish, names)))
    old.update({n: stamp(n) for n in names}); (O / 'stamps.json').write_text(json.dumps(old))
else: print('the score is up to date')
