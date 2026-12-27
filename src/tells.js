// Reading him. Before every blow he shows it: the weapon goes up where you can see it, hangs there, and then comes fast. Each attack has a shape of its own.
// Also what happens after a blow: nobody stands frozen in the last pose, the weight is already on its way back.
import { YOU, PUPILS } from './moves.js'; import { FOUR } from './moves2.js';
// to: when the first blow lands now. The wait goes in between a and b, just before the swing. pose: changes to the key poses, by number
function wind(m, to, o = {}) {
  const h = m.hit[0][0], P = m.keys.findLastIndex(k => k[0] < h - .01), b = o.b ?? m.keys[P][0], a = o.a ?? Math.max(P > 0 ? m.keys[P - 1][0] : 0, b * .3), by = to - h, T = t => +(t <= a ? t : t >= b ? t + by : a + (t - a) * (b - a + by) / (b - a)).toFixed(4), two = x => x.map(([s, e, ...r]) => [T(o.still ? Math.max(s, b) : s), T(e), ...r]), n = { ...m };
  for (const k of ['t', 'next', 'out', 'track', 'heal', 'land']) if (m[k] !== undefined) n[k] = T(m[k]); for (const k of ['hit', 'go']) if (m[k]) n[k] = two(m[k]); for (const k of ['y', 'casts']) if (m[k]) n[k] = m[k].map(([t, ...r]) => [T(t), ...r]); for (const k of ['seek', 'scrape', 'palm', 'run', 'orbit', 'whirl', 'stare']) if (m[k]) n[k] = [T(m[k][0]), T(m[k][1]), ...m[k].slice(2)]; if (m.hold) n.hold = [T(m.hold[0]), m.hold[1]];
  n.keys = m.keys.map(([t, q, e], i) => [T(t), o.pose?.[i] ? { ...q, ...o.pose[i] } : q, e]); n.raise = Math.min(.2, a); return n;
}
// after the last blow each pose is a little further on the way home than the one before
function settle(m, k = .5) {
  const end = m.hit.at(-1)[1], last = m.keys.at(-1), home = last[1]; m.keys = m.keys.map((key, i) => { const [t, q, e] = key, f = (t - end - .10) / (last[0] - end - .10); if (f <= 0 || i === m.keys.length - 1) return key; const w = Math.min(.75, k * (.35 + f)), r = {}; for (const n in q) r[n] = q[n] && home[n] ? q[n].map((x, c) => x + (home[n][c] - x) * w) : q[n]; return [t, r, e]; });
}
const AIM = (R, y = 1.36) => ({ R, b: [-.10, -.12, 1], L: [-.16, y, .62], gp: [.10, -.06, 0] });      // weapon drawn back beside the head, free hand picking you out
const HIS = {
  // blade up over the right shoulder, for everybody to see: it is coming across
  sweep: [.92, { pose: { 1: { R: [.60, 1.70, -.02], b: [.58, .80, -.14], L: [-.10, 1.30, .42], cr: [0, 62, 0], hr: [2, 44, 0] }, 2: { R: [.70, 1.66, -.24], b: [.78, .56, -.30], L: [-.06, 1.34, .44], cr: [-4, 84, 0], hr: [2, 56, 0] } } }],
  back: [.44, { a: .03, pose: { 1: { R: [-.46, 1.58, .02], b: [-.72, .64, -.26], L: [-.46, 1.24, .16] } } }],
  thrust: [.88, { pose: { 1: AIM([.44, 1.50, -.32]), 2: { ...AIM([.48, 1.56, -.50], 1.40), hip: [.05, .84, -.25] } } }],
  jabs: [.64, { a: .12, pose: { 1: { hip: [.04, .78, -.18], hr: [16, 46, 0], cr: [22, 62, 0] } } }],       // low and coiled: this one is quick
  circle: [1.04, { pose: { 3: AIM([.44, 1.50, -.32]), 4: AIM([.48, 1.56, -.50], 1.40) } }],
  slam: [.98, {}], drag: [1.02, {}],
  spin: [.68, { a: .12, pose: { 1: { hip: [0, .74, 0], hr: [16, -44, 0], cr: [16, -84, 0], R: [-.46, 1.26, .20], b: [-.90, .40, -.16], L: [-.40, 1.10, .3] } } }],
  rise: [.68, { a: .14, pose: { 1: { hip: [.04, .66, -.10], hr: [28, 38, 0], cr: [38, 54, 0] } } }],
  wheel: [.76, { a: .14, pose: { 1: { hip: [.06, .68, -.08], R: [.68, 1.20, -.02], b: [.90, .42, -.16], L: [-.50, 1.3, .20] } } }],
  shove: [.60, { a: .10, pose: { 1: { hip: [-.04, .90, -.18], hr: [-4, -38, 0], cr: [-8, -58, 0], L: [-.52, 1.66, -.06] } } }],
  retreat: [.50, { a: .08, pose: { 1: { R: [.60, 1.54, -.14], b: [.66, .66, -.36], L: [-.10, 1.2, .40] } } }],
  catch: [.29, { a: .04, pose: { 1: { R: [.44, 1.40, -.36], b: [-.04, -.20, .98] } } }],
}, HERS = {
  scissor: [.86, { pose: { 1: { R2: [.92, 1.70, -.06], b2: [.62, .78, -.10], L2: [-.92, 1.70, -.06], c2: [-.62, .78, -.10] } } }], flurry: [.80, { a: .2 }],
};
// in the last phase he uses your swings, but he has to show them to you first
const YOURS = {
  light1: [.66, { a: .12, pose: { 1: { R: [.38, 1.62, .02], b: [.34, .88, -.30] }, 2: { R: [.40, 1.66, -.08], b: [.44, .76, -.48] } } }],
  light2: [.40, { a: .04, still: 1, pose: { 1: { R: [-.46, 1.40, .04], b: [-.72, .58, -.38] } } }], light3: [.42, { a: .04, still: 1, pose: { 1: { R: [.54, 1.34, -.10], b: [.70, .48, -.52] } } }], light4: [.42, { a: .04, still: 1 }], light5: [.62, {}],
  heavy: [.90, { still: 1, pose: { 1: { R: [.36, 1.40, -.24], L: [-.10, 1.34, .46] }, 2: { R: [.38, 1.46, -.36], L: [-.10, 1.36, .48] } } }], heavy2: [.64, { a: .08, still: 1, pose: { 1: { R: [.38, 1.42, -.28], L: [-.10, 1.34, .46] } } }],
  dash: [.68, { a: .04, still: 1, pose: { 1: { hip: [.02, .72, -.08], R: [.54, 1.40, -.20], b: [.60, .66, -.46], L: [-.20, 1.24, .42] } } }], dashheavy: [.78, { a: .06, still: 1, pose: { 1: { R: [.38, 1.42, -.36], L: [-.08, 1.34, .46] } } }], stepcut: [.64, { a: .05, still: 1, pose: { 1: { R: [.38, 1.42, -.32], L: [-.10, 1.34, .46] } } }],
  draw: [.28, { a: 0, b: .01, still: 1 }], fang: [.66, {}],
};
const NAILED = new Set(['slam', 'leap', 'rise', 'riposte', 'airheavy']);
for (const [set, list] of [[PUPILS, HIS], [FOUR, HERS]]) for (const k in list) set[k] = wind(set[k], ...list[k]);
for (const set of [YOU, PUPILS, FOUR]) for (const k in set) if (set[k].hit?.length && set[k].keys.length > 3 && k !== 'riposte' && k !== 'drown') settle(set[k], NAILED.has(k) ? .2 : .5);
// your cuts use the whole back
for (const k in YOU) if (YOU[k].hit && k !== 'riposte') YOU[k].keys = YOU[k].keys.map(([t, q, e], i, all) => i && i < all.length - 1 ? [t, { ...q, cr: [q.cr[0] * 1.1, q.cr[1] * 1.16, q.cr[2] * 1.2], hr: [q.hr[0], q.hr[1] * 1.12, q.hr[2]] }, e] : [t, q, e]);
// he knew which way you would roll: no showing off this time
export const SNAP = wind(YOU.dash, .29, YOURS.dash[1]);
export const MINE = Object.fromEntries(Object.entries(YOURS).map(([k, w]) => [k, wind(YOU[k], ...w)]));
