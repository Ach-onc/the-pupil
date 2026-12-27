// Impact frames: for a few frames the picture turns into ink. Flat colour, black bodies, strokes flying out from the blow, then the opposite, then back.
// Never more than two flashes in one go and never two goes close together, because fast flashing can hurt people.
import * as THREE from 'three';
const KIND = { eye: { steps: [[1, .085], [2, .060], [1, .120]], fade: .16, rest: 1.2, over: true }, heavy: { steps: [[3, .045], [2, .055]], fade: .09, rest: 6 }, hurt: { steps: [[1, .060], [2, .045]], fade: .10, rest: 2.5 } }, p = new THREE.Vector3();
export class ImpactFrames {
  constructor(post) { this.u = post.u; this.level = 1; this.k = null; this.t = 0; this.since = 9; this.heat = 0; }
  play(kind, at, cam, rest) { const K = KIND[kind]; if (!this.level || this.k || this.since < (rest ?? K.rest)) return false; this.k = K; this.t = 0; this.since = 0; if (K.over) this.heat = 1; p.copy(at).project(cam); this.u.hit.value.set(Math.min(.9, Math.max(.1, p.x * .5 + .5)), Math.min(.85, Math.max(.15, p.y * .5 + .5))); return true; }
  update(dt) {
    this.since += dt; this.heat *= Math.exp(-dt * 1.1); const u = this.u; if (!this.k) { u.inkA.value = 0; return; }
    let t = this.t; this.t += dt; u.seed.value = Math.floor(this.t * 24) + 1; for (const [ink, len] of this.k.steps) { if (t < len) { u.ink.value = ink; u.inkA.value = this.level; return; } t -= len; }     // drawn on twos: new strokes 24 times a second
    if (t < this.k.fade) u.inkA.value = this.level * (1 - t / this.k.fade) ** 2; else { this.k = null; u.inkA.value = 0; }
  }
}
// marks a material as belonging to a fighter, so the ink knows who is who
export function figure(m) { if (!m || m.userData.figure || m.transparent) return; m.userData.figure = true; const old = m.onBeforeCompile, key = m.customProgramCacheKey.call(m); m.onBeforeCompile = function (s, r) { old.call(this, s, r); s.fragmentShader = s.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.a = .25;'); }; m.customProgramCacheKey = () => key + '|figure'; m.needsUpdate = true; }
