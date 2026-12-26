"""Download the two things the build needs into vendor/ :  python tools/setup.py"""
import io, json, pathlib, platform, tarfile, urllib.request
V = pathlib.Path(__file__).resolve().parent.parent / 'vendor'
THREE = '0.188.0'
def get(url): return urllib.request.urlopen(url, timeout=120).read()
def package(name, version='latest'):
    info = json.loads(get(f'https://registry.npmjs.org/{name}/{version}'))
    return tarfile.open(fileobj=io.BytesIO(get(info['dist']['tarball'])))
def main():
    if not (V / 'node_modules/three').exists():
        t = package('three', THREE)
        for m in t.getmembers():
            if m.isfile() and '..' not in m.name:
                p = V / 'node_modules/three' / m.name.split('/', 1)[1]
                p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.extractfile(m).read())
        print('three', THREE)
    win = platform.system() == 'Windows'
    exe = V / ('esbuild.exe' if win else 'esbuild')
    if not exe.exists():
        cpu = 'arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'x64'
        t = package(f"@esbuild/{ {'Windows': 'win32', 'Darwin': 'darwin'}.get(platform.system(), 'linux') }-{cpu}")
        V.mkdir(exist_ok=True); exe.write_bytes(t.extractfile('package/' + ('esbuild.exe' if win else 'bin/esbuild')).read()); exe.chmod(0o755)
        print('esbuild')
if __name__ == '__main__': main()
