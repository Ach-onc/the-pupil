// A body you pose by saying where things are: hips, chest, hands, blade, feet. Arms and legs work themselves out.
// Everything is written as [right, up, forward] in metres for a 1.75 m person; `size` scales the whole body.
import { Vector3 as V, Quaternion as Q, Euler, Matrix4 } from 'three';
const D = Math.PI / 180, wrapA = a => Math.atan2(Math.sin(a), Math.cos(a)), smooth = t => t * t * (3 - 2 * t), _e = new Euler(), _m = new Matrix4(), t1 = new V(), t2 = new V(), t3 = new V(), t4 = new V(), q1 = new Q(), lx = new V(), lz = new V();
// gp: how far down the grip the left hand sits (negative: up the shaft), and how far the weapon has slid through the right hand. tw: weapon twirl in degrees about [right, up, forward].
export const STANCE = { hip: [0, .90, 0], hr: [4, 14, 0], cr: [8, 22, 0], hd: [0, 0, 0], R: [.24, 1.02, .30], b: [-.22, .62, .75], L: null, fr: [.20, 0, -.20], fl: [-.15, 0, .22], gp: [.15, 0, 0], tw: [0, 0, 0], L2: [-.55, 1.05, .1], R2: [.55, 1.05, .1], b2: [.3, -.5, .6], c2: [-.3, -.5, .6] };
export const KEYS = Object.keys(STANCE), ANGLES = new Set(['hr', 'cr', 'hd', 'tw']);
export const pose = o => ({ ...STANCE, ...o });
// A swing runs through the body like a whip: feet and hips first, then the chest, the hands, and the blade last. Seconds each part is ahead of the hands.
const LEAD = { hip: .030, hr: .046, fr: .050, fl: .050, cr: .020, hd: .030, R: 0, L: 0, gp: 0, tw: 0, b: -.020, R2: 0, L2: 0, b2: -.020, c2: -.020 };
// One smooth curve per body part through all the key poses. Nothing stops at a key unless the pose says so (third entry 's').
const curves = new WeakMap(), BLADES = new Set(['b', 'b2', 'c2']), unit = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
// a blade turns, it never slides: follow the arc from one direction to the next, keeping its speed through a key unless it doubles back there
function arcs(T, v, keys) {
  const d = v.map(unit), n = d.length, ang = [], S = [0], m = d.map(() => 0); for (let i = 0; i < n - 1; i++) { ang.push(Math.acos(Math.max(-1, Math.min(1, dot(d[i], d[i + 1]))))); S.push(S[i] + ang[i]); }
  const along = (a, b) => { const k = dot(a, b), t = b.map((x, c) => x - a[c] * k); return Math.hypot(...t) < 1e-5 ? null : unit(t); };
  for (let i = 1; i < n - 1; i++) { if (keys[i][2] === 's') continue; const back = along(d[i], d[i - 1]), on = along(d[i], d[i + 1]); if (!back || !on) continue; const h0 = Math.max(T[i] - T[i - 1], 1e-4), h1 = Math.max(T[i + 1] - T[i], 1e-4), a = ang[i - 1] / h0, b = ang[i] / h1; m[i] = Math.min((a * h1 + b * h0) / (h0 + h1), 2.6 * Math.min(a, b)) * Math.max(0, -dot(back, on)); }
  return { d, ang, S, m };
}
function aim({ d, ang, S, m }, T, n, u, out) {
  let i = 0; while (i < n - 2 && T[i + 1] <= u) i++; const h = Math.max(T[i + 1] - T[i], 1e-4), k = Math.max(0, Math.min(1, (u - T[i]) / h)), k2 = k * k, k3 = k2 * k, g = ang[i], s = m[i] * (k3 - 2 * k2 + k) * h + g * (3 * k2 - 2 * k3) + m[i + 1] * (k3 - k2) * h, f = g > 1e-4 ? Math.max(0, Math.min(1, s / g)) : 0, sn = Math.sin(g), A = sn > 1e-4 ? Math.sin((1 - f) * g) / sn : 1 - f, B = sn > 1e-4 ? Math.sin(f * g) / sn : f;
  for (let c = 0; c < 3; c++) out[c] += d[i][c] * A + d[i + 1][c] * B;
}
function compile(keys) {
  const T = keys.map(k => k[0]), n = T.length, out = {};
  for (const name of KEYS) {
    const raw = keys.map(k => k[1][name]), near = i => { for (let d = 0; d < n; d++) { if (raw[i - d]) return raw[i - d]; if (raw[i + d]) return raw[i + d]; } return name === 'L' ? [-.1, 1, .3] : STANCE[name]; }, v = raw.map((_, i) => near(i)), w = raw.map(x => x ? 0 : 1), m = v.map(x => x.map(() => 0));
    for (let i = 1; i < n - 1; i++) { if (keys[i][2] === 's') continue; const h0 = Math.max(T[i] - T[i - 1], 1e-4), h1 = Math.max(T[i + 1] - T[i], 1e-4); for (let c = 0; c < 3; c++) { const a = (v[i][c] - v[i - 1][c]) / h0, b = (v[i + 1][c] - v[i][c]) / h1; let k = (a * h1 + b * h0) / (h0 + h1); if (a * b <= 0) k *= .3; else k = Math.sign(k) * Math.min(Math.abs(k), 2.6 * Math.min(Math.abs(a), Math.abs(b))); m[i][c] = k; } }
    out[name] = { v, m, w };
    if (BLADES.has(name)) out[name].arc = arcs(T, v, keys);
  }
  return { T, n, out, end: T[n - 1] };
}
export function sample(keys, t, out, lead = 1) {
  let C = curves.get(keys); if (!C) curves.set(keys, C = compile(keys)); const { T, n } = C;
  for (const name of KEYS) {
    const { v, m, w } = C.out[name], o = out[name] ||= [0, 0, 0], u = Math.max(0, Math.min(C.end, t + LEAD[name] * lead)); let i = 0; while (i < n - 2 && T[i + 1] <= u) i++; const j = Math.min(i + 1, n - 1), h = Math.max(T[j] - T[i], 1e-4), k = Math.max(0, Math.min(1, (u - T[i]) / h)), k2 = k * k, k3 = k2 * k, A = 2 * k3 - 3 * k2 + 1, B = (k3 - 2 * k2 + k) * h, D2 = 3 * k2 - 2 * k3, E = (k3 - k2) * h;
    if (C.out[name].arc && n > 1) { o[0] = o[1] = o[2] = 0; for (const e of [-.018, -.006, .006, .018]) aim(C.out[name].arc, T, n, Math.max(0, Math.min(C.end, u + e)), o); } else for (let c = 0; c < 3; c++) o[c] = v[i][c] * A + m[i][c] * B + v[j][c] * D2 + m[j][c] * E; out[name + '_'] = w[i] + (w[j] - w[i]) * (k2 * (3 - 2 * k));
  }
  return out;
}
export const copyPose = (a, out = {}) => { for (const n of KEYS) { const o = out[n] ||= [0, 0, 0], s = a[n] || STANCE[n] || [-.1, 1, .3]; for (let c = 0; c < 3; c++) o[c] = s[c]; out[n + '_'] = a[n] ? (a[n + '_'] || 0) : 1; } return out; };

export const HUMAN = { hipW: .10, thigh: .46, shin: .46, spine: .30, chest: .20, shoulder: .19, upper: .30, fore: .28, neck: .15, foot: .08, blade: 1.24, grip: .15 };
export const PUPIL = { hipW: .095, thigh: .52, shin: .52, spine: .34, chest: .22, shoulder: .245, upper: .37, fore: .36, neck: .17, foot: .08, blade: 1.70, grip: .22 };

export class Rig {
  constructor(size = 1, dims = HUMAN, arms = 2) {
    this.size = size; this.d = dims; this.arms = arms; this.pos = new V(); this.yaw = 0; this.j = {}; for (const n of ['hips', 'chest', 'neck', 'head', 'shR', 'elR', 'haR', 'shL', 'elL', 'haL', 'hipR', 'knR', 'anR', 'hipL', 'knL', 'anL', 'base', 'tip', 'shR2', 'elR2', 'haR2', 'shL2', 'elL2', 'haL2', 'base2', 'tip2', 'base3', 'tip3']) this.j[n] = new V();
    this.q = {}; for (const n of ['hips', 'chest', 'head', 'blade', 'blade2', 'blade3', 'root', 'footR', 'footL']) this.q[n] = new Q(); this.feet = [0, 1].map(() => ({ at: new V(), from: new V(), to: new V(), k: 1, lift: 0, yaw: 0, y0: 0, y1: 0 })); this.planted = false; this.edge = new V(1, 0, 0); this.speed = 0; this.vx = this.vz = 0; this.slide = 0; this.gait = null; this.steps = [];
  }
  at(a, out) { const s = this.size, c = Math.cos(this.yaw), n = Math.sin(this.yaw); return out.set(this.pos.x + (a[0] * c - a[2] * n) * s, this.pos.y + a[1] * s, this.pos.z + (-a[0] * n - a[2] * c) * s); }   // yaw 0 looks down -z
  dir(a, out) { const c = Math.cos(this.yaw), n = Math.sin(this.yaw); return out.set(a[0] * c - a[2] * n, a[1], -a[0] * n - a[2] * c); }
  turn(r, out) { _e.set(-r[0] * D, this.yaw - r[1] * D, -r[2] * D, 'YXZ'); return out.setFromEuler(_e); }
  // slide: true lets the feet follow the pose exactly (rolls, falls); otherwise they plant and step
  solve(p, dt, slide = false) {
    this.hold = p.L_ ?? 0;
    const { j, q, d, size: s } = this; q.root.setFromAxisAngle(t1.set(0, 1, 0), this.yaw); this.at(p.hip, j.hips); this.turn(p.hr, q.hips); this.turn(p.cr, q.chest); this.turn(p.hd, q.head);
    j.chest.set(0, d.spine * s, 0).applyQuaternion(q1.copy(q.hips).slerp(q.chest, .5)).add(j.hips); j.neck.set(0, d.chest * s, 0).applyQuaternion(q.chest).add(j.chest); j.head.set(0, d.neck * s, d.neck * -.15 * s).applyQuaternion(q1.copy(q.chest).slerp(q.head, .6)).add(j.neck);
    j.shR.set(d.shoulder * s, d.chest * .80 * s, 0).applyQuaternion(q.chest).add(j.chest); j.shL.set(-d.shoulder * s, d.chest * .80 * s, 0).applyQuaternion(q.chest).add(j.chest);
    this.at(p.R, j.haR); const w = this.wb ||= new V(); w.set(p.b[0], p.b[1], -p.b[2]).normalize(); const tw = p.tw; if (tw[0] || tw[1] || tw[2]) { _e.set(-tw[0] * D, -tw[1] * D, -tw[2] * D, 'YXZ'); w.applyEuler(_e); } this.dir([w.x, w.y, -w.z], t4).normalize(); this.reach(j.shR, j.haR, (d.upper + d.fore) * s * .995); const g = p.gp[0] * s; this.slide = p.gp[1] * s; j.base.copy(j.haR).addScaledVector(t4, .06 * s + this.slide); j.tip.copy(j.base).addScaledVector(t4, d.blade * s);
    t3.copy(j.haR).addScaledVector(t4, -g); if (p.L_ > 0) { if (p.L_ < 1) { this.at(p.L, t2); t3.lerp(t2, 1 - p.L_); } j.haL.copy(t3); } else this.at(p.L, j.haL); this.reach(j.shL, j.haL, (d.upper + d.fore) * s * .995);
    this.bend(j.shR, j.haR, j.elR, d.upper * s, d.fore * s, this.pole(q.chest, .75, -.8, -.35)); this.bend(j.shL, j.haL, j.elL, d.upper * s, d.fore * s, this.pole(q.chest, -.75, -.8, -.35));
    // blade: the flat faces sideways to its own motion, so the edge leads
    this.edgeTo(j, t4, dt); this.look(t4, this.edge, q.blade);
    if (this.arms > 2) for (const [S, E, H, B, T, K, tgt, dd, sg] of [['shR2', 'elR2', 'haR2', 'base2', 'tip2', 'blade2', p.R2, p.b2, 1], ['shL2', 'elL2', 'haL2', 'base3', 'tip3', 'blade3', p.L2, p.c2, -1]]) { j[S].set(d.shoulder * .82 * s * sg, d.chest * .25 * s, .05 * s).applyQuaternion(q.chest).add(j.chest); this.at(tgt, j[H]); this.reach(j[S], j[H], (d.upper + d.fore) * s * .995); this.bend(j[S], j[H], j[E], d.upper * s, d.fore * s, this.pole(q.chest, .9 * sg, -.3, -.6)); this.dir(dd, t2).normalize(); j[B].copy(j[H]).addScaledVector(t2, .05 * s); j[T].copy(j[B]).addScaledVector(t2, d.blade * .62 * s); this.look(t2, this.flat(K, t2, q.chest, dt), q[K]); }
    // legs
    j.hipR.set(d.hipW * s, -.02 * s, 0).applyQuaternion(q.hips).add(j.hips); j.hipL.set(-d.hipW * s, -.02 * s, 0).applyQuaternion(q.hips).add(j.hips); this.steps.length = 0;
    const want = [this.at(p.fr, this.w0 ||= new V()), this.at(p.fl, this.w1 ||= new V())], far = .30 * s, G = !slide && this.planted && this.gait;
    this.feet.forEach((f, i) => {
      const o = this.feet[1 - i], w = want[i], up = p[i ? 'fl' : 'fr'][1], was = f.lift; f.tilt = (f.tilt || 0) * Math.exp(-dt * 16);
      if (slide || !this.planted) { f.at.copy(w); f.k = 1; f.air = false; f.yaw = this.yaw; f.lift = up * s; return; }
      w.y = this.pos.y;
      if (G) { // walking or running: one foot carries the weight while the other swings to where the body is going to be
        const ph = (G.phase + i * .5) % 1, run = G.run, yaw = this.yaw + G.twist; f.k = 1;
        if (ph < G.duty) { if (f.air) { f.air = false; this.steps.push(f.at); } const u = ph / G.duty, k = smooth(Math.max(0, (u - .55) / .45)); f.lift = Math.max(was * Math.exp(-dt * 30), k * (.05 + .05 * run) * s); f.tilt = -k * (.35 + .35 * run); if (Math.hypot(w.x - f.at.x, w.z - f.at.z) > (.75 + .3 * run) * s) f.at.lerp(w, 1 - Math.exp(-dt * 18)); return; }
        const u = (ph - G.duty) / (1 - G.duty); if (!f.air) { f.air = true; f.from.copy(f.at); f.y0 = f.yaw; }
        const left = (1 - u) * (1 - G.duty) * G.time + G.duty * G.time * .5, side = (i ? -1 : 1) * (.10 - .03 * run) * s, cy = Math.cos(yaw), sy = Math.sin(yaw); f.to.set(this.pos.x + this.vx * left + side * cy, this.pos.y, this.pos.z + this.vz * left - side * sy); f.at.lerpVectors(f.from, f.to, smooth(u)); f.yaw = f.y0 + wrapA(yaw - f.y0) * smooth(u);
        f.lift = Math.max(was * Math.exp(-dt * 30), Math.sin(Math.PI * Math.pow(u, .8)) * (.07 + .20 * run) * s); f.tilt = -Math.sin(Math.PI * Math.min(1, u * 1.25)) * (.35 + .55 * run) * (1 - u) + .28 * smooth(Math.max(0, (u - .6) / .4)); return;
      }
      if (f.air) { f.air = false; f.from.copy(f.at); f.k = 0; f.y0 = f.yaw; }
      const gap = Math.hypot(w.x - f.at.x, w.z - f.at.z), twist = Math.abs(wrapA(this.yaw - f.yaw)); let l = up * s;
      if (f.k >= 1 && (gap > far || twist > .75 || (gap > .08 * s && this.speed < .15 && o.k >= 1)) && (o.k >= 1 || o.k > .55 || gap > far * 2.1)) { f.from.copy(f.at); f.k = 0; f.y0 = f.yaw; }
      if (f.k < 1) { f.k = Math.min(1, f.k + dt / Math.max(.10, .27 * Math.sqrt(s) - this.speed * .022)); const e = smooth(f.k), ahead = .13 * (1 - f.k * .5); f.to.copy(w); f.to.x += this.vx * ahead; f.to.z += this.vz * ahead; f.at.lerpVectors(f.from, f.to, e); l += Math.sin(f.k * Math.PI) * (.07 + Math.min(.12, this.speed * .02)) * s; f.tilt = -Math.sin(f.k * Math.PI) * .45 * (1 - f.k); f.yaw = f.y0 + wrapA(this.yaw - f.y0) * e; if (f.k >= 1) this.steps.push(f.at); }
      f.lift = Math.max(l, was * Math.exp(-dt * 22));
    }); this.planted = !slide;
    for (const [f, H, K, A, n] of [[this.feet[0], j.hipR, j.knR, j.anR, 'footR'], [this.feet[1], j.hipL, j.knL, j.anL, 'footL']]) { A.copy(f.at); A.y = slide ? Math.max(f.at.y, this.pos.y) + d.foot * s : this.pos.y + f.lift + d.foot * s; this.reach(H, A, (d.thigh + d.shin) * s * .998); this.bend(H, A, K, d.thigh * s, d.shin * s, this.pole(q.hips, n === 'footR' ? .22 : -.22, 0, 1)); q[n].setFromAxisAngle(t1.set(0, 1, 0), f.yaw); const tilt = slide ? -Math.min(.9, f.lift / s * 4) : f.tilt; if (Math.abs(tilt) > .002) q[n].multiply(q1.setFromAxisAngle(t1.set(1, 0, 0), tilt)); }
    return this;
  }
  // The fight moves in fixed steps and the screen doesn't, so draw the body somewhere between the last two steps
  keep() { const A = this.old ||= this.blank(); this.copy(this, A); }
  blank() { return { pos: new V(), j: Object.fromEntries(Object.keys(this.j).map(k => [k, new V()])), q: Object.fromEntries(Object.keys(this.q).map(k => [k, new Q()])) }; }
  copy(a, b) { b.pos.copy(a.pos); for (const k in a.j) b.j[k].copy(a.j[k]); for (const k in a.q) b.q[k].copy(a.q[k]); }
  view(k) { const A = this.old, B = this.now ||= this.blank(); if (!A) return; this.copy(this, B); this.shown = true; this.pos.lerpVectors(A.pos, B.pos, k); (this.drew ||= new V()).copy(this.pos); for (const n in this.j) this.j[n].lerpVectors(A.j[n], B.j[n], k); for (const n in this.q) this.q[n].slerpQuaternions(A.q[n], B.q[n], k); }
  real() { if (this.shown) { if (this.pos.distanceToSquared(this.drew) > 1e-8) this.now.pos.copy(this.pos); this.copy(this.now, this); this.shown = false; } }
  // which way the flat of an extra sword faces: with the chest, unless the blade points along that. It turns over time and never flips to the other side, both edges are the same
  flat(k, dir, chest, dt) { const E = this.flats ||= {}, first = !E[k], e = E[k] ||= new V(1, 0, 0), w = t1.set(1, 0, 0).applyQuaternion(chest); w.addScaledVector(dir, -w.dot(dir)); const l = w.length(); if (l > .3) { w.divideScalar(l); if (first) e.copy(w); else { if (w.dot(e) < 0) w.negate(); e.lerp(w, 1 - Math.exp(-dt * 14 * Math.min(1, (l - .3) * 3))); } } e.addScaledVector(dir, -e.dot(dir)); if (e.lengthSq() < 1e-4) e.set(dir.y, -dir.x, .01).addScaledVector(dir, -.01 * dir.z); return e.normalize(); }
  edgeTo(j, dir, dt) { if (this.arms > 2) return this.edgeSlow(j, dir, dt); if (!this.lastTip) this.lastTip = j.tip.clone(); t1.subVectors(j.tip, this.lastTip); this.lastTip.copy(j.tip); t1.addScaledVector(dir, -t1.dot(dir)); if (t1.length() > .012 * this.size) this.edge.lerp(t1.normalize(), .35); this.edge.addScaledVector(dir, -this.edge.dot(dir)); if (this.edge.lengthSq() < 1e-4) this.edge.set(dir.y, -dir.x, 0.01); this.edge.normalize(); }
  // his blade has two edges, so it only ever has to turn to the nearer one, and how quickly depends on how fast it moves
  edgeSlow(j, dir, dt) { const l = this.lastTip ||= j.tip.clone(), m = t1.subVectors(j.tip, l); l.copy(j.tip); m.addScaledVector(dir, -m.dot(dir)); const v = m.length() / Math.max(dt, 1e-4) / this.size; this.edge.addScaledVector(dir, -this.edge.dot(dir)); if (this.edge.lengthSq() < 1e-4) this.edge.set(dir.y, -dir.x, .01); this.edge.normalize(); if (v > 1.5) { m.normalize(); if (m.dot(this.edge) < 0) m.negate(); this.edge.lerp(m, 1 - Math.exp(-dt * 22 * Math.min(1, (v - 1.5) / 6))); this.edge.addScaledVector(dir, -this.edge.dot(dir)).normalize(); } }
  look(y, x, out) { const a = lx.copy(x).addScaledVector(y, -x.dot(y)).normalize(), b = lz.crossVectors(a, y); _m.makeBasis(a, y, b); return out.setFromRotationMatrix(_m); }     // blade runs along +y, edge along +x
  pole(q, x, y, f) { return (this.pp ||= new V()).set(x, y, -f).applyQuaternion(q); }
  reach(a, b, max) { t1.subVectors(b, a); const l = t1.length(); if (l > max) b.copy(a).addScaledVector(t1, max / l); }
  bend(a, c, out, l1, l2, pole) { t1.subVectors(c, a); const l = Math.max(1e-4, Math.min(t1.length(), (l1 + l2) * .9995)); t1.normalize(); const x = (l1 * l1 - l2 * l2 + l * l) / (2 * l), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); t2.copy(pole).addScaledVector(t1, -pole.dot(t1)); if (t2.lengthSq() < 1e-6) t2.set(0, 0, 1); t2.normalize(); out.copy(a).addScaledVector(t1, x).addScaledVector(t2, h); }
}
