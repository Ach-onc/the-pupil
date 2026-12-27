"""Download what the build needs:  python tools/setup.py [--effects] [--sounds]
--effects adds the Effekseer editor, only for tools/effects.py; --sounds adds the sound packs (300 MB), only for tools/sounds.py.
Everything goes into one folder: ../downloads if you have one next to this project, otherwise vendor/ in here."""
import hashlib, io, json, pathlib, platform, re, shutil, subprocess, sys, tarfile, urllib.parse, urllib.request, zipfile
R = pathlib.Path(__file__).resolve().parent.parent
V = R.parent / 'downloads' if (R.parent / 'downloads').is_dir() else R / 'vendor'
THREE, JOLT, EFK = '0.188.0', '1.1.2', '1.80.8'
FILES = {f'EffekseerForWebGL{EFK}.zip': 'cf52e634f7db0c46d925561341170b0c44cfb33b3299c852ee72018e18fce57e', f'Effekseer{EFK}Win.zip': '99a61cd6dae02a63a2025e615e73f0c8f63683e9c141539bc0ab25b6f0b64c45'}
def get(url): return urllib.request.urlopen(url, timeout=300).read()
def package(name, version='latest', to=None, keep=lambda n: True):
    t = tarfile.open(fileobj=io.BytesIO(get(json.loads(get(f'https://registry.npmjs.org/{name}/{version}'))['dist']['tarball'])))
    if to is None: return t
    for m in t.getmembers():
        if m.isfile() and '..' not in m.name and keep(m.name):
            p = to / m.name.split('/', 1)[1]; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.extractfile(m).read())
    print(name, version)
def effekseer(name, to, keep=lambda n: True):
    b = get(f'https://github.com/effekseer/Effekseer/releases/download/{EFK.replace(".", "")}/{name}')
    if hashlib.sha256(b).hexdigest() != FILES[name]: sys.exit(name + ' is not the file it should be')
    z = zipfile.ZipFile(io.BytesIO(b)); z.extractall(to, [n for n in z.namelist() if keep(n)]); print(name)
def sounds(to):
    for line in (R / 'tools/packs.txt').read_text('utf-8').splitlines():
        if line.startswith('#') or not line: continue
        name, by, files = line.split(' | ')
        for f in files.split():
            p = to / name / re.sub(r'[^\w.-]+', '_', urllib.parse.unquote(f)); x = p.with_name(p.stem + '_x')
            if not p.exists(): p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(urllib.request.urlopen(urllib.request.Request('https://opengameart.org/sites/default/files/' + f, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300).read()); print(name, 'by', by, flush=True)
            if p.suffix in ('.zip', '.7z') and not x.exists():
                x.mkdir(); tar = r'C:\Windows\System32\tar.exe' if platform.system() == 'Windows' else 'bsdtar'   # this one can open 7z too
                zipfile.ZipFile(p).extractall(x) if p.suffix == '.zip' else subprocess.run([tar, '-xf', str(p), '-C', str(x)], check=True)
def main():
    V.mkdir(exist_ok=True)
    if not (V / 'node_modules/three').exists(): package('three', THREE, V / 'node_modules/three')
    if not (V / 'jolt-physics/dist/jolt-physics.wasm.wasm').exists(): package('jolt-physics', JOLT, V / 'jolt-physics', lambda n: 'LICENSE' in n or n.split('/')[-1] in ('jolt-physics.wasm.js', 'jolt-physics.wasm.wasm', 'types.d.ts', 'package.json'))
    if not (V / 'effekseer-web/effekseer.wasm').exists(): effekseer(f'EffekseerForWebGL{EFK}.zip', V / 'effekseer-web', lambda n: 'TypeScript/' not in n)
    if '--effects' in sys.argv and not (V / 'effekseer-editor').exists(): effekseer(f'Effekseer{EFK}Win.zip', V / 'effekseer-editor')
    if '--sounds' in sys.argv: sounds(V / 'sounds')
    win = platform.system() == 'Windows'; exe = V / ('esbuild.exe' if win else 'esbuild')
    if not exe.exists():
        cpu = 'arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'x64'
        t = package(f"@esbuild/{ {'Windows': 'win32', 'Darwin': 'darwin'}.get(platform.system(), 'linux') }-{cpu}")
        exe.write_bytes(t.extractfile('package/' + ('esbuild.exe' if win else 'bin/esbuild')).read()); exe.chmod(0o755); print('esbuild')
if __name__ == '__main__': main()
