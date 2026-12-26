// What the Pupil believes about you. Every belief needs evidence, fades without it, and can be faked.
export const LESSONS = {
  left:  { say: 'You roll left.', need: 4 }, right: { say: 'You roll right.', need: 4 }, back: { say: 'You back away.', need: 4 }, into: { say: 'You roll towards it.', need: 4 },
  panic: { say: 'You flinch early.', need: 3 }, heal: { say: 'You drink when you are afraid.', need: 2 }, greed: { say: 'You always want one more hit.', need: 3 }, parry: { say: 'You trust your parry.', need: 4 }, far: { say: 'You keep your distance.', need: 6 },
};
const DIRS = ['left', 'right', 'back', 'into'];
export class Learner {
  constructor() { this.n = {}; this.of = {}; this.open = {}; this.moves = {}; this.heals = 0; for (const k in LESSONS) { this.n[k] = 0; this.of[k] = 0; } }
  // one observation: did they do it this time?
  see(k, yes, w = 1) { this.n[k] = this.n[k] * .86 + (yes ? w : 0); this.of[k] = this.of[k] * .86 + w; }
  dodge(dir, early) { for (const d of DIRS) this.see(d, d === dir); this.see('panic', early); }
  used(id) { this.moves[id] = (this.moves[id] || 0) + 1; }
  // 0..1: how sure it is
  sure(k) { const seen = this.of[k], share = seen > 0 ? this.n[k] / seen : 0, floor = DIRS.includes(k) ? .42 : .40; return Math.max(0, Math.min(1, (share - floor) / .4)) * Math.min(1, seen / LESSONS[k].need); }
  // eyes open and close with some stickiness; returns what changed
  update() { const out = []; for (const k in LESSONS) { const s = this.sure(k); if (!this.open[k] && s > .5) { this.open[k] = true; out.push([k, true]); } else if (this.open[k] && s < .2) { this.open[k] = false; out.push([k, false]); } } return out; }
  knows(k) { return this.open[k] ? this.sure(k) : 0; }
  get eyes() { return Object.values(this.open).filter(Boolean).length; }
  favourite(dir) { let b = null, m = 0; for (const d of DIRS) { const s = this.knows(d); if (s > m) { m = s; b = d; } } return b; }
}
