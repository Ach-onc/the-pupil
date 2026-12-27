// What you do once it's dead. Every dance is written for 120 beats a minute, the speed of the music that plays under it.
import { pose } from './rig.js';
const S = .25, wave = (t, f, k = 0) => Math.sin((t * f + k) * Math.PI * 2);   // S: half a beat
const at = o => pose({ hip: [0, .90, 0], hr: [0, 0, 0], cr: [0, 0, 0], hd: [0, 0, 0], R: [.30, .96, .10], b: [0, .2, 1], L: [-.30, .96, .10], fr: [.12, 0, 0], fl: [-.12, 0, 0], ...o });
export const LAST = 5;       // seconds of each
// f(t, i, m): the pose at time t. i counts half beats, m is true in the middle of one, where the body is off the ground
const dance = (name, f) => { const keys = []; for (let i = 0; i <= (LAST + .75) / S; i++) { keys.push([i * S, at(f(i * S, i, false))]); keys.push([(i + .5) * S, at(f((i + .5) * S, i, true))]); } return { name, move: { id: 'emote', raw: 1, slide: 1, t: 99, next: 99, keys } }; };
export const EMOTES = [
  dance('The Griddy', (t, i, m) => { const r = i % 2 === 0, cool = t >= 3, up = m ? .08 : -.02, out = m ? .16 : .40, a = m ? 0 : r ? 1 : -1; return {
    hip: [r ? -.03 : .03, .87 + up, cool ? -.05 : 0], hr: [cool ? -4 : 5, r ? -8 : 8, 0], cr: cool ? [-15, r ? -5 : 5, r ? 4 : -4] : [12 - 5 * a, r ? 9 : -9, 0], hd: cool ? [-8, 0, r ? 7 : -7] : [2, 0, 0],
    R: cool ? [.085, 1.60, .10] : [.29, 1.04 + (a > 0 ? .26 : .06) * Math.abs(a), .04 + .42 * a], L: cool ? [-.085, 1.60, .10] : [-.29, 1.04 + (a > 0 ? .26 : .06) * Math.abs(a), .04 + .42 * a], fr: r ? [.12, m ? .10 : .05, out] : [.11, m ? .05 : 0, -.08], fl: r ? [-.11, m ? .05 : 0, -.08] : [-.12, m ? .10 : .05, out] }; }),
  dance('Ride the Pony', (t, i, m) => { const r = i % 2 === 0, y = m ? .09 : -.05, lasso = t >= 2.5, w = t * Math.PI * 4; return {
    hip: [r ? -.05 : .05, .80 + y, -.05], hr: [12, r ? 6 : -6, r ? 3 : -3], cr: [lasso ? 4 : 14, r ? 5 : -5, 0], hd: [m ? 6 : -4, 0, 0],
    R: lasso ? [.20 + .17 * Math.cos(w), 1.74 + y, .06 + .17 * Math.sin(w)] : [-.05, 1.12 + y * 2, .37], L: [lasso ? -.02 : .05, 1.05 + y * 2, .39], fr: [.27, r ? (m ? .30 : .08) : 0, r ? .16 : .0], fl: [-.27, r ? 0 : (m ? .30 : .08), r ? .0 : .16] }; }),
  dance('Floss', (t, i, m) => { const k = i % 4, s = k % 2 ? -1 : 1, front = k < 2, z = front ? .29 : -.25, over = m ? 0 : .26 * s, wide = m ? 0 : .60 * s, side = z * -.45, right = s < 0;   // one arm crosses the body, the other swings wide. The next side comes back the same way
    const A = [over, .90, m ? z : z * .9], B = [wide, .92, side], next = s > 0 ? [.36, .92, -side] : [-.36, .92, -side]; return { hip: [m ? 0 : -.17 * s, .87, 0], hr: [2, 0, m ? 0 : 13 * s], cr: [4, 0, m ? 0 : -6 * s], hd: [0, 0, 0],
      R: m ? (right ? [-.34, .94, .05 * Math.sign(z)] : next) : right ? A : B, L: m ? (right ? next : [.34, .94, .05 * Math.sign(z)]) : right ? B : A, fr: [.17, 0, 0], fl: [-.17, 0, 0] }; }),
  dance('Take the L', (t, i, m) => { const r = i % 2 === 0, y = m ? .06 : 0, kick = m ? .12 : .30; return {
    hip: [r ? -.09 : .09, .88 + y, 0], hr: [0, 0, r ? -9 : 9], cr: [-5, r ? 8 : -8, r ? 7 : -7], hd: [-4, 0, r ? 8 : -8], R: [.05 + (r ? -.05 : .05), 1.67 + y, .15], L: [-.30, .99 + y, -.04],
    fr: r ? [.20 + kick, kick * .8, .10] : [.05, 0, 0], fl: r ? [-.05, 0, 0] : [-.20 - kick, kick * .8, .10] }; }),
  dance('Best Mates', (t, i, m) => { const r = i % 2 === 0, s = m ? 0 : r ? 1 : -1, y = m ? .07 : 0; return {
    hip: [-.10 * s, .84 + y, -.08], hr: [14, 0, -8 * s], cr: [30, 10 * s, 6 * s], hd: [6, 0, 10 * s], R: [.20 + .26 * s, .98 + (m ? .12 : 0), .36], L: [-.20 + .26 * s, .98 + (m ? .12 : 0), .36],
    fr: r ? [m ? .26 : .46, m ? .10 : .20, .02] : [.06, 0, 0], fl: r ? [-.06, 0, 0] : [m ? -.26 : -.46, m ? .10 : .20, .02] }; }),
  dance('Dance Moves', (t, i, m) => { const r = i % 2 === 0, s = r ? 1 : -1, big = i % 10 > 5, y = m ? .04 : 0, u = wave(t, 1); return big
    ? { hip: [.05 * s, .88 + y, 0], hr: [2, 8 * s, 0], cr: [-8, 16 * s, 0], hd: [-6, 0, 0], R: [.42, 1.30 + .34 * (m ? 0 : s), .16], L: [-.42, 1.30 + .34 * (m ? 0 : s), .16], fr: r ? [.14, m ? .12 : .30, .26] : [.13, 0, 0], fl: r ? [-.13, 0, 0] : [-.14, m ? .12 : .30, .26] }
    : { hip: [.07 * s, .84 + y, 0], hr: [6, 14 * s, 0], cr: [8, m ? 0 : -26 * s, 0], hd: [2, 6 * u, 0], R: r === !m ? [.20, 1.36, .44] : [.30, 1.06, .10], L: r === !m ? [-.30, 1.06, .10] : [-.20, 1.36, .44], fr: [.18, r ? 0 : m ? .07 : 0, .06], fl: [-.18, r ? (m ? .07 : 0) : 0, .06] }; }),
];
