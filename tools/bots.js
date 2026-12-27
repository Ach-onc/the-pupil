// Players made of code. Each one has a reaction time, a miss rate and some bad habits.
import { Fight, TICK, rng } from '../src/fight.js';
export const BOTS = {
  expert:  { react: .20, slip: .04, greed: 2, parry: .35, dir: 'mix', healAt: 45 },
  good:    { react: .25, slip: .12, greed: 2, parry: .12, dir: 'mix', healAt: 50 },
  average: { react: .30, slip: .24, greed: 2, parry: .05, dir: 'mix', healAt: 50 },
  human:   { react: .40, slip: .42, greed: 3, parry: 0, dir: 'mix', healAt: 50 },     // somebody on their first evening with it
  newbie:  { react: .36, slip: .42, greed: 4, parry: 0, dir: 'back', healAt: 60 },
  lefty:   { react: .25, slip: .12, greed: 2, parry: 0, dir: 'left', healAt: 50 },
  greedy:  { react: .25, slip: .12, greed: 5, parry: 0, dir: 'mix', healAt: 50 },
  parrier: { react: .22, slip: .12, greed: 2, parry: .95, dir: 'mix', healAt: 50 },
  masher:  { mash: true }, statue: { still: true },
};
// how far the line of a lance passes from him
const off = (s, y) => Math.abs((y.pos.x - s.x) * -Math.cos(s.yaw) + (y.pos.z - s.z) * Math.sin(s.yaw));
const m0 = b => (b.move?.t ?? 0) - b.t;   // how long he stays open
export function play(kind, seed, o = {}) {
  const B = BOTS[kind], R = rng(seed * 7919 + 13), f = new Fight({ seed, lite: true, ...o }), y = f.you, b = f.boss, inp = { x: 0, z: 0, run: false, press: null, held: false, art: false }; let artT = 0, key = null, plan = null, hits = 0, lastHits = 0, phaseT = [0, 0, 0], eyes = 0, counters = 0, bleeds = 0, arts = 0, learned = {}; const limit = 900;
  while (!f.over && f.time < limit) {
    inp.press = null; inp.x = inp.z = 0; inp.run = false; if (artT > 0) { artT -= TICK; inp.art = true; if (artT <= .1 && !inp.fired) { inp.fired = true; inp.press = f.dist < 3 ? 'light' : 'heavy'; } if (y.kind !== 'move' || y.move.id !== 'sheathe') { if (artT < .5) artT = 0; } } else { inp.art = false; inp.fired = false; } const dx = b.pos.x - y.pos.x, dz = b.pos.z - y.pos.z, d = Math.hypot(dx, dz) || 1, fx = dx / d, fz = dz / d;
    if (B.mash) { if (R() < .06) inp.press = R() < .8 ? 'light' : 'roll'; inp.x = fx; inp.z = fz; } else if (!B.still) {
      // see an attack coming, decide once per hit, act when it is due (with human noise)
      const m = b.kind === 'move' && b.move.hit?.length ? b.move : null; let threat = null;
      if (m) { const i = m.hit.findIndex(h => b.t < h[1]); if (i >= 0) threat = { id: b.last + i + '@' + Math.round((f.time - b.t) * 0) + b.startId, eta: (m.hit[i][0] - b.t) / (b.slowTell && b.t < m.hit[0][0] - .05 ? b.slowTell : 1) + (b.t < m.hit[0][0] ? Math.max(0, b.hold) : 0), i }; }
      // walls of fire start at his feet: up close, the slam itself is the warning
      const wall = b.kind === 'move' && b.move.id === 'tide' ? b.move.casts.findIndex(c => c[0] + (d - 1) / 13.5 > b.t) : -1; if (wall >= 0 && d < 5) threat = { eta: b.move.casts[wall][0] + (d - 1) / 13.5 - b.t, i: 'w' + wall }; const coming = wall >= 0 && b.move.casts[wall][0] - b.t < .7;
      if (b.move !== key?.m || b.t < key.t) { key = { m: b.move, t: b.t, seen: f.time, done: {} }; } key.t = b.t;
      const danger = threat && (wall >= 0 || d < (m.wide ?? (m.reach?.[1] ?? 3.6) + 1.2)); let shot = f.shots.find(s => !s.done && s.type !== 'well' && (s.type === 'lance' ? !s.boom && s.wait < .15 && off(s, y) < s.w + .5 : s.type === 'beam' ? Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < 2.5 : s.type === 'noose' ? s.r - Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < 1.2 : s.type === 'disc' ? Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < s.r + 2.0 : s.type === 'blast' ? !s.boom && s.wait < .17 && Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < s.r + .35 : s.type === 'wave' ? Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < 3.2 : Math.hypot(s.x - y.pos.x, s.z - y.pos.z) - s.r < 1.9 && Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < s.max + .3 && Math.hypot(s.x - y.pos.x, s.z - y.pos.z) > s.r));
      const roll = why => { const p = B.dir === 'mix' ? ['left', 'right', 'into', 'back'][Math.floor(R() * 4)] : R() < .9 ? B.dir : 'right', a = { left: [fz, -fx], right: [-fz, fx], back: [-fx, -fz], into: [fx, fz] }[p]; inp.x = a[0]; inp.z = a[1]; inp.press = 'roll'; };
      // walk out from under the big ones, and away from the pull
      const under = f.shots.find(s => (s.type === 'well' && d < 10) || (s.type === 'blast' && !s.boom && s.wait > .3 && s.wait < s.full - B.react && (s.look === 'moon' || s.look === 'burn' || s.look === 'flare' || s.look === 'dive') && Math.hypot(s.x - y.pos.x, s.z - y.pos.z) < s.r + .5));
      if (under && !(shot && !shot.met) && !(danger && threat.eta < .3)) { const ux = y.pos.x - under.x, uz = y.pos.z - under.z, l = Math.hypot(ux, uz) || 1; inp.x = ux / l; inp.z = uz / l; inp.run = under.look !== 'burn' && under.look !== 'flare'; }
      else if (shot && !shot.met && !(danger && threat.eta < .2)) { shot.met = true; if (R() > B.slip) roll(); }
      else if (danger && f.time - key.seen > B.react && !key.done[threat.i]) { const k = key.done['p' + threat.i] ||= { parry: m && f.canParry(m) && R() < B.parry, at: 0, slip: R() < B.slip, err: (R() + R() - 1) * .10 }; const lead = (k.parry ? .13 : .16) + k.err + (k.slip ? (R() < .5 ? .32 : -.22) : 0); if (threat.eta <= lead) { key.done[threat.i] = true; if (k.parry) inp.press = 'parry'; else roll(); } }
      else if (!threat || !danger) { const open = b.kind === 'move' && !threat && !coming; if (y.hp < B.healAt && y.flasks > 0 && (d > 5 || open) && y.kind === 'free' && R() < .05) inp.press = 'heal'; else if (y.focus < 34 && y.blue > 0 && y.hp > 40 && (d > 6 || open && m0(b) > 1.4) && y.kind === 'free' && R() < .03) inp.press = 'mana'; else if (d > 2.2) { inp.x = fx; inp.z = fz; inp.run = d > 6 && y.st > 40; } if (d < 2.9 && (open ? hits < B.greed + (b.move.id === 'broken' ? 3 : 0) : b.kind === 'free' && b.wait > .35 && hits < 1) && y.st > 22 && R() < .15 && y.kind !== 'roll') { if (open && y.focus >= 34 && m0(b) > .9 && R() < .35 && y.kind === 'free') { inp.press = 'skill'; artT = .55; } else inp.press = R() < .15 && open ? 'heavy' : 'light'; if (y.kind === 'free' || y.t >= (y.move?.next ?? 0) - .1) hits++; } if (y.st < 30 && !open) { inp.x = -fx * .8; inp.z = -fz * .8; } }
      if (threat) hits = 0;
    }
    f.tick(inp); phaseT[f.phase] += TICK; for (const e of f.events) { if (e.k === 'learn') { eyes++; if (e.lesson) learned[e.lesson] = (learned[e.lesson] || 0) + 1; } if (e.k === 'counter') counters++; if (e.k === 'bleed') bleeds++; if (e.k === 'swing' && e.who === 'you' && (e.id === 'draw' || e.id === 'fang')) arts++; } f.events.length = 0; if (!Number.isFinite(y.pos.x + b.pos.x + y.hp + b.hp)) throw Error('not a number: ' + kind + ' ' + seed);
  }
  return { won: f.over === 'won', over: f.over, time: f.time, phase: f.phase, left: b.hp / b.max, phaseT, eyes, counters, bleeds, arts, learned, ...f.stats };
}
