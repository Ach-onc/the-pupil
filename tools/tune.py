"""Is the tune really there?  Looks for the notes it should be playing in the finished music.   python tools/tune.py"""
import numpy as np, pathlib
O = pathlib.Path(__file__).resolve().parent.parent / 'shots/music'; D3 = 50
T = [[0,0,2],[2,1,1],[3,3,2],[5,7,1],[6,6,2],[8,7,1],[9,2,3],[12,0,2],[14,3,1],[15,8,3],[18,7,1],[19,5,1],[20,3,1],[21,2,3]]
Q = [[0,0,1.5],[2,3,1],[3,7,1],[4,6,1.5],[6,3,1],[8,1,2],[10,5,1],[11,8,1],[12,7,3],[16,0,1.5],[20,12,2],[24,10,2],[28,1,2],[30,-1,2]]
V = [[0,24,3],[4,27,3],[8,31,3],[12,31,2],[16,27,3],[20,24,2.5],[24,25,3],[28,23,3.6],[32,31,3],[36,34,2.5],[40,34,3],[44,29,3.6],[48,36,3],[52,32,2.5],[56,31,2],[60,35,3.4]]
for name, bpm, off, line, up in (('one.write', 142, 0, T, 12), ('one.write', 142, 48, T, 12), ('two.write', 158, 32, Q, 24), ('three.write', 74, 0, V, -12)):
    x = np.frombuffer((O / f'{name}.raw').read_bytes(), '<i2').reshape(-1, 2).mean(1); ranks = []
    for b, n, l in line:
        t = (b + off) * 60 / bpm; s = x[int((t + .06) * 32000):int((t + l * 60 / bpm - .02) * 32000)]; F = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 17)); f0 = D3 + n + up; e = lambda m: max(F[int(440 * 2 ** ((m + c - 69) / 12) * (1 << 17) / 32000)] for c in np.linspace(-.35, .35, 9)); lv = {m: e(m) for m in range(f0 - 6, f0 + 7)}; ranks.append(sorted(lv, key=lv.get, reverse=True).index(f0) + 1)
    print(f'{name} from beat {off}: tune note is the loudest of the 13 around it {ranks.count(1)}/{len(ranks)}, in the top three {sum(r < 4 for r in ranks)}/{len(ranks)}', ranks)
