"""Bundle everything into one index.html that needs no internet.   python tools/build.py [--dev]"""
import base64, os, pathlib, subprocess, sys, time, zlib
sys.stdout.reconfigure(encoding='utf-8')
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / 'tools')); from setup import V   # where the downloaded libraries are
ESB = V / ('esbuild.exe' if os.name == 'nt' else 'esbuild')
def pack():   # both engines compressed, so the page stays small
    for p in (V / 'effekseer-web/effekseer.wasm', V / 'jolt-physics/dist/jolt-physics.wasm.wasm'):
        z = p.with_suffix('.z')
        if not z.exists() or z.stat().st_mtime < p.stat().st_mtime: z.write_bytes(zlib.compress(p.read_bytes(), 9))
    m = V / 'effekseer-web/effekseer.module.js'
    if not m.exists(): m.write_text((V / 'effekseer-web/effekseer.min.js').read_text('utf-8') + '\nexport default effekseer;\n', 'utf-8')
def b64(p): return base64.b64encode((R / p).read_bytes()).decode()
def bundle(entry, minify=True):
    pack()
    r = subprocess.run([str(ESB), entry, '--bundle', '--format=iife', '--target=es2022', '--log-level=warning', '--loader:.bin=binary', '--loader:.z=binary', '--loader:.efk=binary', '--loader:.png=dataurl', '--loader:.webp=binary', '--external:node:*', '--external:fs', '--external:path', f'--alias:effekseer={V.as_posix()}/effekseer-web', f'--alias:jolt={V.as_posix()}/jolt-physics/dist', '--define:import.meta.url="file:///x.js"', '--log-override:commonjs-variable-in-esm=silent', '--legal-comments=eof'] + (['--minify'] if minify else []),
                       cwd=R, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'NODE_PATH': str(V / 'node_modules')})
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
