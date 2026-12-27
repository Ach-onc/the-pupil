// Do the swords tremble?   python tools/js.py tools/shiver.js
// spin: how far a blade turns about itself or its axis in one step, in degrees. buzz: how often the tip turns back on itself while he should be gliding, and how far, in millimetres
import { Fight, TICK } from '../src/fight.js'; import { FOUR } from '../src/moves2.js'; import { EYES } from '../src/moves3.js';
const B = [['blade', 'tip', 'haR'], ['blade2', 'tip2', 'haR2'], ['blade3', 'tip3', 'haL2']];
function run(name, phase, set, n = 360) {
  const f = new Fight({ seed: 5, phase }), y = f.you, b = f.boss; y.max = y.hp = 1e9; b.opener = null; const idle = { x: 0, z: 0, press: null }; for (let i = 0; i < 60; i++) { b.wait = 9; f.tick(idle); } set(f, b, y);
  const s = B.map(([q, t, h]) => ({ q: b.rig.q[q].clone(), p: b.rig.j[t].clone(), v: null, spin: 0, turns: 0, buzz: 0 })); let steps = 0;
  for (let i = 0; i < n; i++) { const w = f.input?.(i) || idle; if (f.stop > 0) { f.tick(w); continue; } f.keepWaiting && (b.wait = 9); f.tick(w); steps++; if (f.one && b.move?.id !== f.one) break; B.forEach(([q, t], k) => { const o = s[k], d = b.rig.j[t].clone().sub(o.p); o.spin = Math.max(o.spin, o.q.angleTo(b.rig.q[q]) * 57.3); if (o.v) { const a = d.clone().sub(o.v); if (d.dot(o.v) < 0) o.turns++; o.buzz = Math.max(o.buzz, o.last ? a.clone().sub(o.last).length() * 1000 : 0); o.last = a; } o.v = d; o.q.copy(b.rig.q[q]); o.p.copy(b.rig.j[t]); }); }
  console.log(name.padEnd(12), s.map((o, k) => `sword ${k + 1}: spin ${o.spin.toFixed(1).padStart(5)} turns ${String(o.turns).padStart(3)} buzz ${o.buzz.toFixed(1).padStart(5)}`).join(' | ')); return Math.max(s[1].spin, s[2].spin);
}
const walk = f => { f.keepWaiting = true; }; run('stands p1', 0, walk); run('stands', 1, walk); run('circles', 1, (f, b) => { walk(f); f.input = i => ({ x: Math.sin(i / 60), z: Math.cos(i / 60), press: null, run: true }); });
run('hit by you', 1, (f, b, y) => { walk(f); f.input = i => { if (i % 50 === 0) f.hurtBoss(1, 5, b.rig.j.chest, 'light'); return { x: 0, z: 0, press: null }; }; });
for (const k in { ...FOUR, ...EYES }) run(k, 1, (f, b) => { f.swing(k, .16); b.chain = 0; b.hold = 0; b.slowTell = 0; f.one = k; }, 900);
window.done = 1;
