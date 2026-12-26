// Plays the effects in src/effects (made by tools/effects.py) with Effekseer, inside the normal scene so they get the mist, bloom and reflections.
import * as THREE from 'three'; import { unzlibSync } from 'three/examples/jsm/libs/fflate.module.js';
import runtime from 'effekseer/effekseer.module.js'; import wasm from 'effekseer/effekseer.z';
import cut from './effects/cut.efk'; import heavy from './effects/heavy.efk'; import parry from './effects/parry.efk'; import broken from './effects/broken.efk'; import slam from './effects/slam.efk'; import burst from './effects/burst.efk'; import hurt from './effects/hurt.efk'; import heal from './effects/heal.efk'; import wave from './effects/wave.efk'; import red from './effects/red.efk'; import smash from './effects/smash.efk'; import last from './effects/last.efk'; import eye from './effects/eye.efk';
import glow from './effects/glow.png'; import streak from './effects/streak.png'; import star from './effects/star.png'; import dust from './effects/dust.png'; import slash from './effects/slash.png'; import chip from './effects/chip.png';
const DATA = { cut, heavy, parry, broken, slam, burst, hurt, heal, wave, red, smash, last, eye }, TEX = { glow, streak, star, dust, slash, chip }, image = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
export class Effects {
  constructor(scene) { this.on = false; this.waves = new Map(); this.busy = 0; const m = this.mesh = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(9), 3)), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false })); m.frustumCulled = false; m.renderOrder = 20; m.onAfterRender = (r, s, cam) => this.draw(r, cam); scene.add(m); }
  async load(renderer) {
    const url = URL.createObjectURL(new Blob([unzlibSync(wasm)])), pics = {}; await Promise.all(Object.entries(TEX).map(async ([k, v]) => { pics[k + '.png'] = await image(v); })); await new Promise((ok, no) => runtime.initRuntime(url, ok, no)); URL.revokeObjectURL(url);
    const c = this.c = runtime.createContext(); c.init(renderer.getContext(), { instanceMaxCount: 4000, squareMaxCount: 8000 }); c.setRestorationOfStatesFlag(false); c.setResourceLoader((path, ok, no) => { const p = pics[path.split('/').pop()]; if (p) setTimeout(() => ok(p)); else no?.('missing', path); });
    this.fx = {}; await Promise.all(Object.entries(DATA).map(([k, d]) => new Promise((ok, no) => { this.fx[k] = c.loadEffect(d.slice().buffer, 1, ok, m => no(new Error(k + ': ' + m))); }))); this.on = true;
  }
  play(name, at, size = 1, yaw = 0) { if (!this.on) return null; const h = this.c.play(this.fx[name], at.x, at.y, at.z); if (h) { h.setScale(size, size, size); if (yaw) h.setRotation(0, yaw, 0); this.busy = Math.max(this.busy, 6); } return h; }
  // flames that ride along with each flying crescent
  follow(shots) { if (!this.on) return; for (const s of shots) if (s.type === 'wave') { let h = this.waves.get(s); if (!h) this.waves.set(s, h = this.play('wave', { x: s.x, y: 0, z: s.z }, 1, s.yaw)); h?.setLocation(s.x, 0, s.z); this.busy = 3; } for (const [s, h] of this.waves) if (!shots.includes(s)) { h?.stopRoot(); this.waves.delete(s); } }
  stop() { if (this.on) { this.c.stopAll(); this.waves.clear(); } }
  update(dt) { if (this.on && this.busy > 0) { this.busy -= dt; this.c.update(dt * 60); } }
  draw(r, cam) { if (!this.on || this.busy <= 0) return; this.c.setProjectionMatrix(cam.projectionMatrix.elements); this.c.setCameraMatrix(cam.matrixWorldInverse.elements); this.c.draw();
    // Effekseer can put the graphics settings back itself, but it asks the graphics chip what they were, and waiting for the answer took 18 ms a frame on a weak one
    const gl = r.getContext(), to = r.getRenderTarget(); for (let i = 0; i < 8; i++) gl.bindSampler(i, null); r.resetState(); r.setRenderTarget(to); }
}
