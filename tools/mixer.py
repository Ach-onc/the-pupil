"""Small sound workshop: load recordings, cut, bend and layer them. Used by tools/sounds.py"""
import functools, pathlib, subprocess, sys
import numpy as np
from scipy import signal
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from setup import V
SR = 48000; PACKS = V / 'sounds'; rng = np.random.default_rng(7)
@functools.lru_cache(600)
def raw(path):   # stereo, 48 kHz
    b = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if not b.stdout: raise SystemExit(f'cannot read {path}: {b.stderr.decode()[:200]}')
    return np.frombuffer(b.stdout, np.float32).reshape(-1, 2).astype(np.float64)
@functools.lru_cache(None)
def pack(name): return sorted((p.relative_to(PACKS / name).as_posix().lower(), p) for p in (PACKS / name).rglob('*') if p.suffix.lower() in ('.wav', '.ogg', '.mp3', '.flac') and '__MACOSX' not in p.parts)
def find(name):   # 'pack/part of the file name'
    a, _, part = name.partition('/'); hit = [p for q, p in pack(a) if part.lower() in q]
    if not hit: raise SystemExit('no such sound: ' + name)
    return hit[0]
class S:
    """a piece of sound; every step gives a new one"""
    def __init__(s, x): s.x = x if x.ndim == 2 else np.repeat(x[:, None], 2, 1)
    @property
    def d(s): return len(s.x) / SR
    def cut(s, a=0, d=None): i = int(a * SR); return S(s.x[i:None if d is None else i + int(d * SR)].copy())
    def trim(s, db=-42):   # start right on the sound
        e = np.abs(s.x).max(1); k = np.flatnonzero(e > e.max() * 10 ** (db / 20)); return S(s.x[max(0, k[0] - 48):k[-1] + 1].copy()) if len(k) else s
    def pitch(s, r):   # lower than 1: deeper and slower
        n = int(len(s.x) / r); t = np.arange(n) * r; i = np.arange(len(s.x)); return S(np.stack([np.interp(t, i, s.x[:, c]) for c in (0, 1)], 1))
    def fade(s, a=.002, z=.03):
        x = s.x.copy(); n, m = min(len(x), max(1, int(a * SR))), min(len(x), max(1, int(z * SR))); x[:n] *= np.sin(np.linspace(0, np.pi / 2, n))[:, None] ** 2; x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))[:, None] ** 2; return S(x)
    def die(s, t):   # fade away exponentially, 60 dB after t seconds
        return S(s.x * np.exp(-6.9 * np.arange(len(s.x)) / SR / t)[:, None])
    def _f(s, kind, f, o): return S(signal.sosfilt(signal.butter(o, f, kind, fs=SR, output='sos'), s.x, axis=0))
    def low(s, f, o=2): return s._f('low', f, o)
    def high(s, f, o=2): return s._f('high', f, o)
    def band(s, a, b, o=2): return s._f('band', [a, b], o)
    def peak(s, v=1): return S(s.x * (v / max(1e-9, np.abs(s.x).max())))
    def g(s, v): return S(s.x * v)
    def back(s): return S(s.x[::-1].copy())
    def hot(s, k=2): x = s.peak().x; return S(np.tanh(x * k) / np.tanh(k))   # driven hard, gets thicker
    def env(s, pts):   # volume by [(seconds, volume)]
        t = np.arange(len(s.x)) / SR; return S(s.x * np.interp(t, *zip(*pts))[:, None])
    def mono(s): return S(s.x.mean(1))
    def wide(s, ms=11): n = int(ms / 1000 * SR); x = s.x.copy(); x[n:, 1] = x[:len(x) - n, 1]; x[:n, 1] *= .3; return S(x)
    def room(s, t=1.6, wet=.3, dark=3500, pre=.012):   # a big stone hall
        n = int(t * SR); r = np.random.default_rng(3).standard_normal((n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]; r = signal.sosfilt(signal.butter(1, dark, 'low', fs=SR, output='sos'), r, axis=0); r /= np.sqrt((r ** 2).sum(0)); p = int(pre * SR)
        x = np.concatenate([s.x, np.zeros((n + p, 2))]); w = np.stack([signal.fftconvolve(s.x[:, c], r[:, c]) for c in (0, 1)], 1); x[p:p + len(w)] += w * wet; return S(x)
    def loop(s, d, over=1.5):   # the end melts into the start
        n, k = int(d * SR), int(over * SR); x = s.x[:n + k]; assert len(x) == n + k, f'only {s.d:.1f} s long'; u = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = x[:n].copy(); y[:k] = y[:k] * u + x[n:] * u[::-1]; return S(y)
def load(name): return S(raw(find(name)))
def mix(*parts):   # (seconds, sound) or (seconds, sound, volume)
    n = max(int(p[0] * SR) + len(p[1].x) for p in parts); x = np.zeros((n, 2))
    for p in parts: i = int(p[0] * SR); x[i:i + len(p[1].x)] += p[1].x * (p[2] if len(p) > 2 else 1)
    return S(x)
def sub(f, f2, d, punch=0):   # the part you feel more than hear: a falling low note
    t = np.arange(int(d * SR)) / SR; k = f2 + (f - f2) * np.exp(-t * 5 / d); w = 2 * np.pi * np.cumsum(k) / SR; e = np.exp(-4.5 * t / d); x = (np.sin(w) + .55 * np.sin(2 * w + .4) * e + .35 * np.sin(3 * w) * e) * e; q = 1.6 + punch; return S(np.tanh(x * q) / np.tanh(q) * .62).fade(.002, .03)   # the overtones let small speakers play it too
def rise(f, f2, d):   # a low note that climbs
    t = np.arange(int(d * SR)) / SR; k = f * (f2 / f) ** (t / d) ; x = signal.sawtooth(2 * np.pi * np.cumsum(k) / SR) + signal.sawtooth(2 * np.pi * np.cumsum(k * 1.011) / SR); return S(x * .4 * (t / d) ** 2).low(700).fade(.02, .02)
def loud(x):   # how loud it feels: the strongest 50 ms, with less weight on deep bass
    y = signal.sosfilt(signal.butter(1, 180, 'high', fs=SR, output='sos'), x, axis=0).mean(1) ** 2; n = int(.05 * SR); c = np.cumsum(np.pad(y, (n, n))); return 10 * np.log10(max(1e-12, (c[n:] - c[:-n]).max() / n))
