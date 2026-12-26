"""Bundle everything into one index.html that needs no internet.   python tools/build.py [--dev]"""
import base64, os, pathlib, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8')
R = pathlib.Path(__file__).resolve().parent.parent
ESB = R / 'vendor' / ('esbuild.exe' if os.name == 'nt' else 'esbuild')
def b64(p): return base64.b64encode((R / p).read_bytes()).decode()
def bundle(entry, minify=True):
    r = subprocess.run([str(ESB), entry, '--bundle', '--format=iife', '--target=es2022', '--log-level=warning', '--loader:.bin=binary', '--legal-comments=eof'] + (['--minify'] if minify else []),
                       cwd=R, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'NODE_PATH': str(R / 'vendor/node_modules')})
    if r.stderr: print(r.stderr)
    if r.returncode: sys.exit(1)
    return r.stdout
def songs():
    out = []
    for p in sorted((R / 'music/out').glob('*.mp3')): out.append(f'<script type="text/plain" data-song="{p.stem}">{b64(p)}</script>')
    return '\n'.join(out)
def build(minify=True, out='index.html'):
    t = time.time(); js = bundle('src/main.js', minify).replace('</script', '<\\/script')
    css = (R / 'src/style.css').read_text('utf-8')
    h = (R / 'src/index.html').read_text('utf-8').replace('/*CSS*/', css).replace('/*JS*/', js)
    (R / out).write_text(h, 'utf-8'); print(out, f'{len(h)/1e6:.2f} MB in {time.time()-t:.1f}s')
if __name__ == '__main__': build('--dev' not in sys.argv)
