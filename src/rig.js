// A body you pose by saying where things are: hips, chest, hands, blade, feet. Arms and legs work themselves out.
// Everything is written as [right, up, forward] in metres for a 1.75 m person; `size` scales the whole body.
import { Vector3 as V, Quaternion as Q, Euler, Matrix4 } from 'three';
const D = Math.PI / 180, _e = new Euler(), _m = new Matrix4(), t1 = new V(), t2 = new V(), t3 = new V(), t4 = new V(), q1 = new Q();
export const STANCE = { hip: [0, .90, 0], hr: [4, 14, 0], cr: [8, 22, 0], hd: [2, -16, 0], R: [.24, 1.02, .30], b: [-.22, .62, .75], L: null, fr: [.20, 0, -.20], fl: [-.15, 0, .22], L2: [-.55, 1.05, .1], R2: [.55, 1.05, .1], b2: [.3, -.5, .6], c2: [-.3, -.5, .6] };
const KEYS = Object.keys(STANCE);
export const pose = o => ({ ...STANCE, ...o });
export const EASE = { lin: t => t, in: t => t * t, out: t => 1 - (1 - t) * (1 - t), io: t => t * t * (3 - 2 * t), hit: t => t * t * t * (4 - 3 * t), snap: t => 1 - (1 - t) ** 4 };
// blend between keyframes: [time, pose, ease]. Curved through neighbouring keys so hands swing in arcs.
export function sample(keys, t, out) {
  let i = 0; while (i < keys.length - 2 && keys[i + 1][0] <= t) i++; const a = keys[i], b = keys[i + 1] || a, k = b === a ? 1 : EASE[b[2] || 'io'](Math.max(0, Math.min(1, (t - a[0]) / Math.max(b[0] - a[0], 1e-6)))), z = keys[i - 1] || a, y = keys[i + 2] || b, da = (b[0] - a[0]) / Math.max(b[0] - z[0], 1e-6), db = (b[0] - a[0]) / Math.max(y[0] - a[0], 1e-6), k2 = k * k, k3 = k2 * k;
  for (const n of KEYS) { const p = a[1][n], q = b[1][n], o = out[n] ||= [0, 0, 0]; if (!p || !q) { out[n + '_'] = !p && !q ? 1 : !p ? 1 - k : k; const s = p || q || STANCE.R; for (let c = 0; c < 3; c++) o[c] = s[c]; continue; } out[n + '_'] = 0; const e = z[1][n] || p, f = y[1][n] || q; for (let c = 0; c < 3; c++) { const m0 = (q[c] - e[c]) * da * .8, m1 = (f[c] - p[c]) * db * .8; o[c] = p[c] * (2 * k3 - 3 * k2 + 1) + m0 * (k3 - 2 * k2 + k) + q[c] * (3 * k2 - 2 * k3) + m1 * (k3 - k2); } }
  return out;
}
export function mixPose(a, b, k, out) { for (const n of KEYS) { const p = a[n], q = b[n], o = out[n] ||= [0, 0, 0]; for (let c = 0; c < 3; c++) o[c] = p[c] + (q[c] - p[c]) * k; out[n + '_'] = (a[n + '_'] || 0) + ((b[n + '_'] || 0) - (a[n + '_'] || 0)) * k; } return out; }
export const copyPose = (a, out = {}) => { for (const n of KEYS) { const o = out[n] ||= [0, 0, 0], s = a[n] || STANCE.R; for (let c = 0; c < 3; c++) o[c] = s[c]; out[n + '_'] = a[n] ? (a[n + '_'] || 0) : 1; } return out; };

export const HUMAN = { hipW: .10, thigh: .46, shin: .46, spine: .30, chest: .20, shoulder: .19, upper: .30, fore: .28, neck: .15, foot: .08, blade: 1.05, grip: .14 };
export const PUPIL = { hipW: .095, thigh: .52, shin: .52, spine: .34, chest: .22, shoulder: .22, upper: .37, fore: .36, neck: .17, foot: .08, blade: 1.55, grip: .22 };

export class Rig {
  constructor(size = 1, dims = HUMAN, arms = 2) {
    this.size = size; this.d = dims; this.arms = arms; this.pos = new V(); this.yaw = 0; this.j = {}; for (const n of ['hips', 'chest', 'neck', 'head', 'shR', 'elR', 'haR', 'shL', 'elL', 'haL', 'hipR', 'knR', 'anR', 'hipL', 'knL', 'anL', 'base', 'tip', 'shR2', 'elR2', 'haR2', 'shL2', 'elL2', 'haL2', 'base2', 'tip2', 'base3', 'tip3']) this.j[n] = new V();
    this.q = {}; for (const n of ['hips', 'chest', 'head', 'blade', 'blade2', 'blade3', 'root', 'footR', 'footL']) this.q[n] = new Q(); this.feet = [0, 1].map(() => ({ at: new V(), from: new V(), to: new V(), k: 1, lift: 0, yaw: 0, y0: 0, y1: 0 })); this.planted = false; this.edge = new V(1, 0, 0); this.speed = 0; this.steps = [];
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
    this.at(p.R, j.haR); this.dir(p.b, t4).normalize(); this.reach(j.shR, j.haR, (d.upper + d.fore) * s * .995); const g = d.grip * s; j.base.copy(j.haR).addScaledVector(t4, .06 * s); j.tip.copy(j.base).addScaledVector(t4, d.blade * s);
    t3.copy(j.haR).addScaledVector(t4, -g); if (p.L_ > 0) { if (p.L_ < 1) { this.at(p.L, t2); t3.lerp(t2, 1 - p.L_); } j.haL.copy(t3); } else this.at(p.L, j.haL); this.reach(j.shL, j.haL, (d.upper + d.fore) * s * .995);
    this.bend(j.shR, j.haR, j.elR, d.upper * s, d.fore * s, this.pole(q.chest, .75, -.8, -.35)); this.bend(j.shL, j.haL, j.elL, d.upper * s, d.fore * s, this.pole(q.chest, -.75, -.8, -.35));
    // blade: the flat faces sideways to its own motion, so the edge leads
    this.edgeTo(j, t4); this.look(t4, this.edge, q.blade);
    if (this.arms > 2) for (const [S, E, H, B, T, K, tgt, dd, sg] of [['shR2', 'elR2', 'haR2', 'base2', 'tip2', 'blade2', p.R2, p.b2, 1], ['shL2', 'elL2', 'haL2', 'base3', 'tip3', 'blade3', p.L2, p.c2, -1]]) { j[S].set(d.shoulder * .82 * s * sg, d.chest * .25 * s, .05 * s).applyQuaternion(q.chest).add(j.chest); this.at(tgt, j[H]); this.reach(j[S], j[H], (d.upper + d.fore) * s * .995); this.bend(j[S], j[H], j[E], d.upper * s, d.fore * s, this.pole(q.chest, .9 * sg, -.3, -.6)); this.dir(dd, t2).normalize(); j[B].copy(j[H]).addScaledVector(t2, .05 * s); j[T].copy(j[B]).addScaledVector(t2, d.blade * .62 * s); this.look(t2, t1.set(1, 0, 0).applyQuaternion(q.chest), q[K]); }
    // legs
    j.hipR.set(d.hipW * s, -.02 * s, 0).applyQuaternion(q.hips).add(j.hips); j.hipL.set(-d.hipW * s, -.02 * s, 0).applyQuaternion(q.hips).add(j.hips); this.steps.length = 0;
    const want = [this.at(p.fr, t1.clone ? this.w0 ||= new V() : t1), this.at(p.fl, this.w1 ||= new V())], far = .30 * s;
    this.feet.forEach((f, i) => { const o = this.feet[1 - i], w = want[i], up = p[i ? 'fl' : 'fr'][1]; if (slide || !this.planted) { f.at.copy(w); f.k = 1; f.yaw = this.yaw; f.lift = up * s; return; } w.y = this.pos.y; const gap = Math.hypot(w.x - f.at.x, w.z - f.at.z), twist = Math.abs(Math.atan2(Math.sin(this.yaw - f.yaw), Math.cos(this.yaw - f.yaw)));
      if (f.k >= 1 && (gap > far || twist > .75 || (gap > .10 * s && this.speed < .1 && o.k >= 1)) && (o.k >= 1 || o.k > .6 || gap > far * 2.1)) { f.from.copy(f.at); f.k = 0; f.y0 = f.yaw; }
      if (f.k < 1) { f.k = Math.min(1, f.k + dt / Math.max(.11, (.26 * Math.sqrt(s) - this.speed * .018))); const e = EASE.io(f.k); this.lead ||= new V(); this.lead.set(this.vx || 0, 0, this.vz || 0).multiplyScalar(.11 * (1 - f.k * .5)); f.to.copy(w).add(this.lead); f.at.lerpVectors(f.from, f.to, e); f.lift = Math.sin(f.k * Math.PI) * (.10 + Math.min(.12, this.speed * .02)) * s; f.yaw = f.y0 + Math.atan2(Math.sin(this.yaw - f.y0), Math.cos(this.yaw - f.y0)) * e; if (f.k >= 1) { f.lift = 0; this.steps.push(f.at); } } else f.lift = up * s; }); this.planted = !slide;
    for (const [f, H, K, A, n] of [[this.feet[0], j.hipR, j.knR, j.anR, 'footR'], [this.feet[1], j.hipL, j.knL, j.anL, 'footL']]) { A.copy(f.at); A.y = slide ? Math.max(f.at.y, this.pos.y) + d.foot * s : this.pos.y + f.lift + d.foot * s; this.reach(H, A, (d.thigh + d.shin) * s * .998); this.bend(H, A, K, d.thigh * s, d.shin * s, this.pole(q.hips, n === 'footR' ? .22 : -.22, 0, 1)); q[n].setFromAxisAngle(t1.set(0, 1, 0), f.yaw); if (f.lift > .001 || slide) { q1.setFromAxisAngle(t1.set(1, 0, 0), -Math.min(.9, f.lift / s * 4)); q[n].multiply(q1); } }
    return this;
  }
  edgeTo(j, dir) { if (!this.lastTip) this.lastTip = j.tip.clone(); t1.subVectors(j.tip, this.lastTip); this.lastTip.copy(j.tip); t1.addScaledVector(dir, -t1.dot(dir)); if (t1.length() > .012 * this.size) this.edge.lerp(t1.normalize(), .35); this.edge.addScaledVector(dir, -this.edge.dot(dir)); if (this.edge.lengthSq() < 1e-4) this.edge.set(dir.y, -dir.x, 0.01); this.edge.normalize(); }
  look(y, x, out) { const a = t2.copy(x).addScaledVector(y, -x.dot(y)).normalize(), b = t1.crossVectors(a, y); _m.makeBasis(a, y, b); return out.setFromRotationMatrix(_m); }     // blade runs along +y, edge along +x
  pole(q, x, y, f) { return (this.pp ||= new V()).set(x, y, -f).applyQuaternion(q); }
  reach(a, b, max) { t1.subVectors(b, a); const l = t1.length(); if (l > max) b.copy(a).addScaledVector(t1, max / l); }
  bend(a, c, out, l1, l2, pole) { t1.subVectors(c, a); const l = Math.max(1e-4, Math.min(t1.length(), (l1 + l2) * .9995)); t1.normalize(); const x = (l1 * l1 - l2 * l2 + l * l) / (2 * l), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); t2.copy(pole).addScaledVector(t1, -pole.dot(t1)); if (t2.lengthSq() < 1e-6) t2.set(0, 0, 1); t2.normalize(); out.copy(a).addScaledVector(t1, x).addScaledVector(t2, h); }
}
