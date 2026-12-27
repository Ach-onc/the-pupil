// The empty ground: nobody attacks, nothing is in the way. Pick any animation and watch it from every side, as slowly as you like.
import { YOU } from './moves.js'; import { EMOTES } from './emotes.js'; import { ALL, TICK } from './fight.js'; import { FOUR } from './moves2.js'; import { EYES, DARK } from './moves3.js'; import { MINE } from './tells.js';
const NAMES = { light1: 'Light attack 1', light2: 'Light attack 2', light3: 'Light attack 3', light4: 'Light attack 4', light5: 'Light attack 5', heavy: 'Heavy attack', heavy2: 'Heavy attack 2', dash: 'Running light', dashheavy: 'Running heavy', rollcut: 'Light out of a roll', stepcut: 'Light out of a step', airlight: 'Jumping light', airheavy: 'Jumping heavy', sheathe: 'Blood art: the stance', draw: 'Blood art: light', fang: 'Blood art: heavy', riposte: 'Finisher', parry: 'Parry', heal: 'Drink', hurt: 'Getting hit', down: 'Knocked down', die: 'Dying' };
const nice = k => k[0].toUpperCase() + k.slice(1), skip = new Set(['held', 'seized', 'hurt', 'turn']);
export const SPEEDS = [1, .5, .25, .1, 0], WHO = ['You', 'Him, phase 1', 'Him, phase 2', 'Him, phase 3'];
export function list(who) {
  if (!who) return [{ name: 'You control it', free: true }, { name: 'Standing' }, { name: 'Walking', walk: 1 }, { name: 'Running', walk: 2 }, { name: 'Roll', press: 'roll', dir: 1 }, { name: 'Step back', press: 'roll' }, { name: 'Jump', press: 'jump', dir: 1 }, ...Object.keys(NAMES).filter(k => YOU[k]).map(k => ({ name: NAMES[k], id: k })), ...EMOTES.map(e => ({ name: 'Dance: ' + e.name, move: e.move, loop: 4 }))];
  const of = who === 1 ? Object.keys(ALL).filter(k => !FOUR[k] && !EYES[k]) : who === 2 ? Object.keys(ALL) : [...Object.keys(MINE), ...Object.keys(DARK)]; return [{ name: 'Standing' }, ...of.filter(k => !skip.has(k)).map(k => ({ name: nice(k), move: who === 3 ? MINE[k] || DARK[k] : ALL[k] })).filter(o => o.move?.keys)];
}
export class Ground {
  constructor(fight, who = 0) { this.f = fight; this.who = who; this.i = 0; this.speed = 0; this.far = 1; this.list = list(who); fight.ground = this; fight.pillars.forEach(p => { p.up = false; }); this.again(); }
  get now() { return this.list[this.i]; } get actor() { return this.who ? this.f.boss : this.f.you; }
  pick(d) { this.i = (this.i + d + this.list.length) % this.list.length; this.again(); }
  slower(d) { this.speed = Math.max(0, Math.min(SPEEDS.length - 1, this.speed + d)); }
  again() { const a = this.actor, y = this.f.you; this.t = 0; this.rest = 0; this.begun = false; a.pos.set(0, 0, 0); a.vel.set(0, 0, 0); a.vy = 0; a.was.copy(a.pos); a.rig.planted = false; a.yaw = a.yawWas = this.who ? Math.PI : 0; a.yawOff = 0; a.running = 0; y.st = 100; y.focus = 100; y.hp = y.max; y.flasks = 4; if (a.kind !== 'free') a.free(.12); }
  // instead of the fight
  tick(inp) {
    const f = this.f, a = this.actor, o = this.now, dt = TICK; f.time += dt; this.t += dt; if (this.who) { a.vel.multiplyScalar(Math.exp(-dt * 6)); if (a.kind === 'move') { if (a.advance(dt)) a.free(.25); } else this.rest += dt; if (o.move && this.rest > .6) { this.again(); a.begin('move', o.move, .16); } if (!a.move?.y) a.pos.y = 0; a.animate(dt); return; }
    const y = a; y.st = 100; y.focus = 100; y.flasks = 4; if (o.free) { f.stepYou(dt, { ...inp, lock: false }); y.animate(dt); return; }
    const w = { x: 0, z: 0, press: null, lock: false }; if (o.walk) { const q = this.t * (o.walk > 1 ? 1.5 : .9); w.x = Math.sin(q); w.z = -Math.cos(q); w.run = o.walk > 1; }
    else if (o.loop) { if (!this.begun) { this.begun = true; y.begin('move', o.move, .2); } y.t += dt; if (y.t > o.loop) y.t -= Math.floor(o.loop); y.animate(dt); return; }
    else if (o.press || o.id) { if (y.kind === 'free') this.rest += dt; if (o.dir && this.begun && y.kind !== 'free' || o.dir && !this.begun && this.rest > .45) w.z = -1; w.art = o.id === 'sheathe' && y.t < 1.1 && this.begun; if (!this.begun && this.rest > .5) { this.begun = true; this.rest = 0; if (o.press) w.press = o.press; else if (/^air/.test(o.id)) { w.press = 'jump'; this.then = .16; } else { y.begin('move', YOU[o.id], .12); y.drank = false; y.charged = 0; } } else if (this.begun && this.then > 0 && (this.then -= dt) <= 0) w.press = o.id.slice(3); if (this.begun && this.rest > .7) this.again(); }
    f.stepYou(dt, w); y.animate(dt);
  }
}
