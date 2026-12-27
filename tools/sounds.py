"""Layer the recordings from the sound packs into the sounds of the game:  python tools/sounds.py [names...]
Without names everything is made and packed into src/sounds/ (mono.opus, wide.opus and bank.json). With names only those are
made, as wav files in shots/sounds, to listen to. The packs are listed in tools/packs.txt, all of them CC0; tools/setup.py --sounds gets them."""
import json, subprocess, sys, wave
import concurrent.futures as cf
from mixer import *
sys.stdout.reconfigure(encoding='utf-8'); R = pathlib.Path(__file__).resolve().parent.parent
FW, RP, BF, C1, C2, RS, SW, SL, BA = 'fantasy-weapons-and-apparel-sfx-library/sfx/', 'rpg-sound-pack/', '75-cc0-breaking-falling-hit-sfx/', '100-cc0-sfx/', '100-cc0-sfx-2/sfx100v2_', '80-cc0-rpg-sfx/', 'swish-bamboo-stick-weapon-swhoshes/swosh-', '40-cc0-water-splash-slime-sfx/', 'monster-or-beast-sounds/'
CR, CR2, DB, WB, SJ = '80-cc0-creature-sfx/', '80-cc0-creture-sfx-2/', 'deep-bone-crackbreak-sfx/Deep Break ', 'fleshy-bone-breaksnap-sfx/Wet Break ', '20-sword-sound-effects-attacks-and-clashes/sword'
def L(n, r=1): s = load(n); return s if r == 1 else s.pitch(r)
def H(n, r=1, d=None, k=.35):   # starts exactly on the hit
    s = load(n); e = np.abs(s.x).max(1); i = int(np.argmax(e > e.max() * k)); s = S(s.x[max(0, i - 150):].copy()); s = s if r == 1 else s.pitch(r); return (s.cut(0, d) if d else s).fade(.001, .04).peak()
def M(n, r=1, before=.09, d=None):   # a whoosh, loudest `before` seconds after the start
    s = load(n).pitch(r); m = s.x.mean(1) ** 2; w = int(.02 * SR); e = np.cumsum(m); e = e[w:] - e[:-w]; i = max(0, int(e.argmax()) + w // 2 - int(before * SR)); s = S(s.x[i:].copy()); return (s.cut(0, d) if d else s).fade(min(before * .8, .05), .08).peak()
def P(n, r=1, a=0, d=None, i=.01, o=.06): s = load(n); s = s.cut(a, d); return (s if r == 1 else s.pitch(r)).fade(i, o).peak()
def clash(i, r=1, d=None): return H(f'{FW}sword-knife-clash-{i:02}', r, d)
def chime(f, d, parts=((1, 1), (2.76, .5), (5.4, .28), (8.9, .12))):   # struck metal
    t = np.arange(int(d * SR)) / SR; return S(sum(a * np.sin(2 * np.pi * f * k * t + j) * np.exp(-5 * t / d * (1 + j * .7)) for j, (k, a) in enumerate(parts))).fade(.002, .05).peak()
def air(d, a, b): r = np.random.default_rng(int(a + b)); return S(r.standard_normal((int(d * SR), 2))).band(a, b).peak()
def swell(s, d, up=2.2): s = s.cut(0, d); t = np.linspace(0, 1, len(s.x)); return S(s.x * (t ** up)[:, None]).fade(.01, .012).peak()
def far(s): return s.low(1400).room(2.2, .7, 1800)
KA, KT, DV = 'medieval-sound-effects-weapon-impacts/', 'medieval-sound-effects-weapon-textures/', 'demon-voice/dl demon '
def T(n, t, r=1, d=.6, lead=.004): s = load(n).cut(max(0, t - lead), d * r); return s.pitch(r).fade(.001, min(.25, d * .4)).peak()   # one hit out of a long take
def VO(n, r=1, d=1.2): return H(DV + n, r, d, .22).fade(.012, .3)   # a voice, right from where it starts
def KS(i, r=1, d=1.0): return T(KA + 'spear katana blade on', [.27, 2.06, 8.99, 1.14, 6.09][i % 5], r, d)   # a katana on a spear, just like in the game
B = {}
def sound(name, n, level, wide=False, **o):   # level: how loud it should feel in the mix, in dB
    def deco(f): B[name] = (f, n, level, wide, o); return f
    return deco

# ---- swords
@sound('whoosh', 5, -18.5)
def _(i): return mix((0, M(SW + ['01', '05', '07', '12', '16'][i], .82, .07, .34), .7), (0, P(KT + 'katana swing', .95, [.31, 2.25, 4.50, 5.72, 7.91][i], .36, .03, .1).high(150)), (.01, M(SW + ['08', '10', '14', '19', '36'][i], .6, .06, .3).low(1500), .5))
@sound('bigwhoosh', 5, -15, wet=.12)
def _(i): return mix((0, M(SW + ['30', '35', '38', '34', '29'][i], .55, .16, .75)), (.02, M(SW + ['03', '13', '37', '40', '16'][i], .38, .14, .7).low(700), .95), (0, M('wind-whoosh-loop', .7, .16, .6).low(420), .5), (.08, M(f'{FW}sword-knife-clash-{[21, 23, 25, 26, 39][i]}', .62, .08, .5).high(1500), .13))
@sound('ready', 5, -23, wet=.25)
def _(i): return mix((0, M(f'{FW}knife-unsheathe-0{[2, 3, 4, 2, 4][i]}', [.62, .7, .66, .55, .74][i], .16, .42), .8), (.02, P(f'{RP}RPG Sound Pack/inventory/chainmail{1 + i % 2}', .72, 0, .45), .55), (.03, M(SW + ['14', '15', '43', '12', '20'][i], .5, .14, .4).low(900), .45))
@sound('gleam', 4, -27, wet=.6)
def _(i): return mix((0, clash([13, 14, 29, 31][i], 1.25, .34).high(4200).fade(.006, .2)), (0, chime([2790, 2960, 3130, 2640][i], .5), .35))
@sound('cut', 6, -14.5, wet=.08)
def _(i): return mix((0, M(SW + ['01', '07', '10', '18', '25', '12'][i], [1.5, 1.4, 1.6, 1.45, 1.35, 1.55][i], .022, .15).high(1500), 1.25), (.006, M(f'{FW}sword-knife-clash-{[20, 22, 24, 26, 20, 22][i]}', [1.2, 1.1, 1.25, 1.15, 1.05, 1.2][i], .016, .17).high(2300).die(.30), .75), (.018, H('impact/ImpactMeat02.flac', [.92, .86, .98, .9, .82, .95][i], .22).low(1000, 4).die(.30), 1), (.018, H('impact/ImpactWood.flac', [.7, .64, .74, .68, .62, .72][i], .16).low(1500).die(.22), .5), (.016, sub(165, 62, .13), .38))
@sound('heavycut', 5, -11, wet=.14)
def _(i): return mix((0, M(SW + ['08', '14', '19', '03', '43'][i], [1.05, 1, .95, 1.1, 1][i], .034, .24).high(900), 1.5), (.010, M(f'{FW}sword-knife-clash-{[21, 23, 25, 39, 26][i]}', .82, .024, .30).high(1600).die(.45), 1.0), (.032, H('impact/ImpactMeat02.flac', [.62, .58, .66, .6, .55][i], .4).low(900, 4).hot(1.8).die(.5), 1), (.032, H('impact/ImpactWood.flac', [.48, .45, .5, .46, .43][i], .3).low(1300).hot(1.5).die(.35), .6), (.034, H(f'{RP}RPG Sound Pack/inventory/armor-light', .8, .35).die(.5), .45), (.030, sub(125, 44, .34, 1), .55))
@sound('riposte', 3, -10, True, wet=.22, duck=.45)
def _(i): return mix((0, M(KT + 'katana sheath fast', [.8, .74, .86][i], .035, .45).high(800), 1.5), (0, M(f'{FW}knife-unsheathe-0{[2, 4, 3][i]}', .6, .03, .5).high(1000).die(.8).wide(9), 1.0), (.03, H('impact/ImpactMeat02.flac', .46, .7).low(900, 4).hot(2.2).die(.8), 1), (.03, H('impact/ImpactWood.flac', .36, .5).low(1100).hot(2).die(.6), .7), (.035, clash([4, 5, 18][i], .5, 1.4).high(600).low(6000).wide(), .40), (.03, H('chunky-explosion/', 1.1, .9).low(600).die(.9), .55), (.03, sub(110, 36, .6, 1.5), .65))
@sound('parry', 5, -10.5, wet=.45, duck=.3)
def _(i): return mix((0, KS(i, .92, 1.5)), (0, T(KA + 'spear spear blade on blade', [.20, 1.29, 3.61, 6.10, 10.54][i], .62, 1.2), .85), (.004, clash([4, 5, 41, 8, 18][i], .84, 1.6), .55), (0, H('impact/ImpactMetal.flac', .7, .4).hot(2), .7), (0, chime([612, 655, 580, 630, 598][i], 1.3), .10), (0, sub(210, 60, .2), .75))
@sound('clang', 6, -19, wet=.4)
def _(i): return mix((0, T(KA + 'sabre katana blade on', [.46, 1.25, 2.65, 4.25, 6.52, 8.69][i], .85, .8)), (.03, H(f'{BF}bfh1_metal_falling_0{1 + i % 5}', .75, .7), .5), (0, H('impact/ImpactMetal.flac', 1 + i * .05, .3), .35))
@sound('caught', 3, -12, wet=.3)
def _(i): return mix((0, T(KA + 'spear spear blade on blade', [.20, 3.61, 10.54][i], .7, 1.3)), (0, T(KA + 'axe norse sword haft', [1.04, 1.86, 4.94][i], .6, .8), .8), (0, sub(120, 45, .35), .9))
@sound('broken', 2, -8.5, True, wet=.5, duck=.55)
def _(i): return mix((0, T(KA + 'spear spear blade on blade', [6.10, 1.29][i], .42, 2.4).wide()), (0, KS(i, .5, 1.8), .8), (0, H(f'{FW}sword-thermos-hit-01', .5, 2.6), .5), (0, H(f'{BF}bfh1_metal_falling_01', .55, 1.6).wide(17), .7), (.05, H(f'{BF}bfh1_breaking_0{1 + i}', .6, 1.2), .6), (0, sub(90, 25, 1.2, 1.5), 1.25), (.02, H('cave-in/', .7, 1.6), .5))
@sound('draw', 3, -17, wet=.5)
def _(i): return mix((0, M(KT + 'katana sheath fast', [1, .92, 1.08][i], .05, .6)), (0, M(f'{RP}RPG Sound Pack/battle/sword-unsheathe{["", "2", "4"][i]}.', .85, .05, .6), .6), (.04, clash([6, 7, 9][i], 1, 1.4).high(2500), .4), (.10, chime(1860 + 90 * i, 1.1), .08))
@sound('sheathe', 2, -22)
def _(i): return mix((0, P(KT + 'katana sheath fast', [1, .94][i], 5.62, .5, .02, .15)), (.12, H(f'{FW}seax-sheathe-0{[2, 5][i]}', 1, .3), .5))
@sound('scrape', 6, -24, wet=.15)
def _(i): return mix((0, P(f'{FW}sword-table-leg-scrape-0{1 + i % 4}', .9, .3 + .25 * i, .26, .02, .08)), (0, P(f'{FW}sword-thermos-scrape-0{1 + i % 5}', .8, .9, .24, .02, .08), .4))

# ---- bodies
@sound('hurt', 5, -8.5, wet=.12, duck=.35)
def _(i): return mix((0, H('impact/ImpactMeat02.flac', [.6, .66, .56, .7, .62][i], .6).low(1700).hot(2.4)), (0, H(f'{BF}bfh1_hit_0{[1, 2, 4, 6, 3][i]}', .7, .5), .75), (.006, H(f'{RP}RPG Sound Pack/inventory/armor-light', .8 + i * .05, .17), .6), (.004, H('impact/ImpactMetal.flac', .62 + .04 * i, .3).low(3500), .30), (0, H('impact/ImpactWood.flac', .5, .3).low(1600), .5), (0, sub(135, 30, .5, 1.5), 1.2))
@sound('roll', 5, -22)
def _(i): return mix((0, P(f'{RP}RPG Sound Pack/inventory/cloth-heavy', [.9, 1, .8, .95, .85][i], 0, .4), .9), (.03, P(f'{FW}quiver-leather-squeeze-{[9, 10, 14, 11, 12][i]:02}', .85, 0, .5), .55), (.14, P(f'{RP}RPG Sound Pack/inventory/armor-light', .9 + .04 * i, .02, .35), .35), (.20, H(f'{FW}boots-leather-step-0{1 + i % 4}', .9, .3), .55), (.06, M(SW + ['01', '07', '10', '18', '25'][i], .5, .12, .4).low(1300), .5), (.17, H(f'{SL}splash_{["09", "10", "09", "10", "06"][i]}', .9, .3), .25))
@sound('jump', 3, -23)
def _(i): return mix((0, H(f'{FW}boots-leather-jump-0{1 + i}', 1, .4)), (.02, P(f'{RP}RPG Sound Pack/inventory/cloth.', .9, 0, .4), .5), (.03, M(SW + ['05', '14', '20'][i], .55, .10, .4).low(1500), .5))
@sound('landing', 3, -18.5)
def _(i): return mix((0, H(f'{FW}boots-leather-jump-0{1 + i}', .72, .5)), (0, H('impact/ImpactStone.flac', .8, .3), .4), (.01, H(f'{SL}splash_{["05", "14", "12"][i]}', .9, .6), .35), (.03, P(f'{RP}RPG Sound Pack/inventory/chainmail1', 1, 0, .4), .28), (0, sub(110, 48, .16), .5))
@sound('step', 8, -27, vary=.08)
def _(i): return mix((0, H(f'{FW}boots-leather-step-0{1 + i % 4}', [1, 1.1, .94, 1.2, 1.12, .9, 1.06, 1][i], .3).high(90)), (.004, H(f'{C2}footstep_wet_0{1 + i % 3}', [1, 1.15, .9, 1.1, .95, 1.2, 1.05, .85][i], .3), .50), (.01, H(f'{SL}splash_{["09", "10", "06", "15"][i % 4]}', 1.1, .25), .14))
@sound('bigstep', 6, -17.5, wet=.12, vary=.06)
def _(i): return mix((0, H('impact/ImpactStone.flac', [.55, .5, .6, .52, .58, .48][i], .5)), (.004, H(f'metal-footsteps-on-concrete/metal_steps_{[1, 4, 9, 14, 18, 25][i]:02}', .6, .3), .6), (.03, P(f'{RP}RPG Sound Pack/inventory/chainmail{1 + i % 2}', .7, 0, .5), .32), (.008, H(f'{SL}splash_{["05", "03", "12", "13", "14", "07"][i]}', .72, .7), .34), (0, sub(78, 33, .30, .8), 1.0))
@sound('thud', 4, -14.5, wet=.12)
def _(i): return mix((0, H('impact/ImpactMeat02.flac', .5 + i * .03, .5)), (0, H(f'{RP}RPG Sound Pack/inventory/armor-light', .65, .6), .6), (.02, H(f'{SL}splash_{["05", "07", "01", "12"][i]}', .7, .8), .4), (.05, H(f'{BF}bfh1_metal_falling_0{2 + i % 4}', .6, .5), .22), (0, sub(88, 34, .3, 1), .9))
@sound('bleed', 3, -9.5, True, wet=.2, duck=.3)
def _(i): return mix(*[(t, M(SW + ['01', '10', '18', '07', '25'][(k + i) % 5], 1.35 - .08 * k, .02, .20).high(1500).wide(5 + 3 * k), v) for k, (t, v) in enumerate([(0, 1.4), (.055, 1.1), (.115, 1.5)])], (.02, M(f'{FW}sword-knife-clash-{[21, 23, 25][i]}', .7, .03, .5).high(1300).die(.7).wide(9), 1.0), (.02, H('impact/ImpactMeat02.flac', .5, .6).low(900, 4).hot(2.2).die(.7), 1), (.13, H('impact/ImpactMeat02.flac', .42, .7).low(800, 4).hot(2.2).die(.8), .9), (.02, H('chunky-explosion/', 1, 1.2).low(1100).die(1.2).wide(13), .6), (.02, sub(125, 44, .5, 1), .42))
@sound('torn', 5, -14, wet=.2)
def _(i): return mix((0, H(f'{WB}{[2, 4, 5, 8, 9][i]}.', .85, .8)), (.02, P('ripping-into-meat/', .9, [1, 5.5, 11, 18, 23][i], .55), .8), (.05, H(f'{SL}slime_{["01", "03", "09", "05", "13"][i]}', .8, .6), .5))
@sound('crack', 3, -14, True, wet=.3)
def _(i): return mix(*[(t, H(f'{DB}{(i * 3 + k * 2) % 10 + 1}.', .8 + .07 * k, .5), v) for k, (t, v) in enumerate([(0, 1), (.11, .55), (.24, .8), (.42, .5), (.60, .7)])], (.02, H(f'{BF}bfh1_rock_breaking_0{1 + i}', .9, .8).wide(), .5))
@sound('heal', 2, -21, True, wet=.35)
def _(i): return mix((0, H(f'{RP}RPG Sound Pack/inventory/bottle', 1.1, .4), .4), (.10, P(f'{SL}bubble_0{1 + i}', .9, 0, .5), .6), (.30, P(f'{SL}bubble_02', .75, 0, .4), .5), (.32, P('synthesized-fire-sound-effect', .8, .2, 1.1, .3, .7).low(1600), .35), (.34, chime(440, 1.6, ((1, 1), (1.5, .6), (2, .5), (3, .2))).fade(.12, .5).wide(), .5))
@sound('mana', 2, -21, True, wet=.6)
def _(i): return mix((0, H(f'{RP}RPG Sound Pack/inventory/bottle', 1.25, .4), .4), (.10, P(f'{SL}bubble_0{1 + i}', 1.1, 0, .5), .6), (.28, P('ghost-breath/', 1.5, .9, 1.4, .3, .7).high(900), .40), (.34, chime(660, 2.0, ((1, 1), (1.335, .6), (2.0, .5), (2.67, .35), (4.0, .2))).fade(.12, .6).wide(17), .5))
@sound('empty', 2, -22)
def _(i): return mix((0, H(f'{RP}RPG Sound Pack/inventory/bottle', .8 + .1 * i, .4)), (.05, H(f'{RP}RPG Sound Pack/inventory/wood-small', .8, .2), .3))
@sound('dodge', 3, -20, True, wet=.7)
def _(i): return mix((0, M(SW + ['30', '35', '38'][i], .9, .05, .5).high(500).wide(), .8), (0, P('ghost-breath/', 1.3, 1.2, .8, .02, .6).high(700), .5), (.02, chime([1318, 1397, 1245][i], 1.1), .16))

# ---- stone, blasts and weight
@sound('rock', 7, -20, wet=.15, vary=.09)
def _(i): return mix((0, H(f'{BF}bfh1_rock_falling_0{[2, 4, 5, 6, 7, 8, 1][i]}', .8, .5)), (0, H('impact/ImpactStone.flac', .8 + .04 * i, .3), .6), (0, sub(120, 50, .12), .3))
@sound('smash', 3, -9.5, True, wet=.3, duck=.35)
def _(i): return mix((0, H(f'{BF}bfh1_rock_breaking_0{1 + i}', .55, 1.8).wide()), (0, H('breaking-rock/', .55, .7).hot(2), .9), (.03, H('cave-in/', .85, 1.8).wide(19), .7), (.02, H('chunky-explosion/', 1.1, 1.2).low(900), .6), *[(.25 + .17 * k + .05 * i, H(f'{BF}bfh1_rock_falling_0{(k * 2 + i) % 9 + 1}', .75, .6), .38 - .05 * k) for k in range(5)], (0, sub(92, 27, .8, 1.5), 1.15))
@sound('slam', 4, -9.5, True, wet=.3, duck=.35)
def _(i): return mix((0, H('chunky-explosion/', [.95, .85, 1.05, .9][i], 1.5).low(2600).die(1.7).wide()), (0, H('impact/ImpactStone.flac', .38, .8).hot(3), .9), (.01, H(f'{BF}bfh1_rock_breaking_0{1 + i % 3}', .7, 1.3), .55), (.02, H(f'{SL}splash_{["01", "05", "07", "13"][i]}', .6, 1.4).wide(15), .45), (0, H('moving-boulder/boulder_drop', .7, .9), .7), (0, sub(80, 25, .9, 1.5), 1.25))
@sound('burst', 3, -10, True, wet=.4, duck=.3)
def _(i): return mix((0, H('chunky-explosion/', .75 + .08 * i, 2.0).die(2.2).wide()), (0, H(f'{RS}spell_fire_0{[3, 4, 5][i]}', .6, 2.0), .7), (0, M(f'{C2}air_01', .7, .06, 1.6).wide(13), .4), (0, sub(62, 22, 1.4, 1), 1.2))
@sound('wave', 3, -13.5, True, wet=.4)
def _(i): return mix((0, M(SW + ['31', '35', '41'][i], .45, .10, 1.2).wide()), (0, H(f'{RS}spell_fire_0{[1, 2, 6][i]}', .7, 1.2), .6), (.02, P(f'3-dark-magic-spells/fout-02', .7, 0, 1.0), .5), (0, sub(120, 36, .6), .8))
@sound('burn', 4, -14.5, wet=.25)
def _(i): return mix((0, H(f'{RS}spell_fire_0{[1, 2, 6, 7][i]}', .75, 1.0)), (0, H(f'{RS}spell_fire_0{[5, 4, 3, 6][i]}', .55, .9).low(900), .7), (0, sub(105, 34, .4, 1), .9))
@sound('land', 2, -8.5, True, wet=.45, duck=.6)
def _(i): return mix((0, H('muffled-distant-explosion/', 1, 4.0).hot(2.5).die(4.5).wide(17), 1.1), (0, H('chunky-explosion/', .7, 3.2).die(3.2).wide()), (0, H(f'{BF}bfh1_rock_breaking_01', .45, 2.2).wide(9), .8), (.03, H('cave-in/', .6, 2.4), .7), (0, clash(41, .35, 2.6), .30), (.04, H(f'{SL}splash_01', .42, 2.4).wide(21), .5), *[(.4 + .21 * k, H(f'{BF}bfh1_rock_falling_0{k % 9 + 1}', .65, .7), .30 - .03 * k) for k in range(7)], (0, sub(70, 18, 2.4, 2), 1.5))

# ---- magic
@sound('charge', 2, -16, True, wet=.3)
def _(i): return mix((0, swell(L(f'{RS}spell_fire_0{[3, 4][i]}', .9).back().cut(max(0, L(f'{RS}spell_fire_0{[3, 4][i]}', .9).d - .86)), .86)), (0, swell(P('energy-drain/flac', 1.4, 0, 1.4).back(), .86), .6), (0, rise(90, 520, .86).peak(), .5))
@sound('beam', 2, -10.5, True, wet=.35, duck=.3)
def _(i): return mix((0, H('energy-drain/flac', 1.5, 1.2).hot(3).wide(), .7), (0, H(f'{RS}spell_fire_0{[4, 3][i]}', .8, 1.4).hot(2).wide(15)), (0, P('synthesized-fire-sound-effect', .7, .5, .9, .01, .3).hot(2), .6), (0, P(f'{C1}machine_01', .5, 0, .5).hot(3).low(1400), .3), (0, sub(78, 30, 1.0, 1), 1.1))
@sound('zap', 4, -13.5, wet=.35)
def _(i): return mix((0, H(f'{RS}spell_0{1 + i % 2}', 1.2 + .1 * (i // 2), .5)), (0, H(f'{RS}spell_fire_0{[7, 6, 1, 2][i]}', 1.3, .5).hot(2), .7), (0, H(f'{BF}bfh1_glass_hit_0{1 + i % 2}', .7, .3), .25), (0, sub(170, 50, .22), .7))
@sound('disc', 3, -15.5, wet=.2)
def _(i): return mix(*[(k * .13, M(SW + ['01', '07', '10', '08', '18', '12', '25'][(k + i) % 7], 1.05, .05, .22), 1 - k * .09) for k in range(7)], (0, P(f'{FW}sword-thermos-scrape-0{1 + i}', .75, .5, 1.0, .05, .5), .30), (0, clash(6 + i, .9, 1.0), .2))
@sound('lights', 1, -10, True, wet=.7, duck=.7)
def _(i): return mix((0, H('energy-drain/flac', .62, 3.2).low(2600).wide()), (0, H('muffled-distant-explosion/', 1.2, 2.4).hot(2), .8), (0, M(f'{C2}air_01', .5, .10, 2.4).wide(21), .6), (.2, P(f'{BA}Children Spirit Sounds', .6, 4.5, 1.5, .5, 1.0), .35), (0, sub(110, 20, 1.6), 1.0))
@sound('lurk', 3, -17, True, wet=.7)
def _(i): return mix((0, P(f'{RP}RPG Sound Pack/NPC/shade/shade{[8, 9, 12][i]}.', .7, 0, 1.1, .02, .5).wide(), .9), (0, H(f'{SL}splash_{["11", "02", "08"][i]}', .7, .9), .5), (.1, P('ghost-breath/', 1.2, 1.0, 1.0, .1, .5), .4), (0, sub(70, 40, .5), .5))
@sound('shade', 4, -15, wet=.45)
def _(i): return mix((0, M(SW + ['30', '34', '38', '33'][i], .75, .06, .5)), (0, P(f'{RP}RPG Sound Pack/NPC/shade/shade{[6, 7, 10, 11][i]}.', .85, .08, .8, .01, .4), .8), (0, sub(150, 50, .25), .5))
@sound('moon', 1, -13, True, wet=.4)
def _(i): return mix((0, swell(P(f'{C2}thunder_01', 1.2, 0, 4).back(), 2.24, 2.6).wide()), (0, swell(P('synthesized-fire-sound-effect', .5, 0, 2).cut(0, 2.24), 2.24, 1.6), .6), (0, rise(36, 150, 2.24).peak(), .6))
@sound('well', 1, -13, True, wet=.5)
def _(i): return mix((0, swell(P(f'{C2}air_01', .8, 0, 2.6).back(), 1.46, 2).wide()), (0, swell(P('4-atmospheric-ghostly-loops/', 1.2, 3, 3), 1.46, 1.4), .6), (0, swell(P('wind-whoosh-loop/', 1.2, 0, 3), 1.46, 2.4), .7), (1.45, sub(95, 26, .8, 1), 1.0), (1.45, H('chunky-explosion/', .9, .9).low(1200), .7))
@sound('snuff', 1, -8, True, wet=.7, duck=.8)
def _(i): return mix((0, H('muffled-distant-explosion/', .9, 4).hot(3).die(4).wide(15)), (0, H(f'{RS}spell_fire_05', .45, 2.2).low(3000).wide(), .7), (.02, M(f'{C2}air_01', .45, .04, 3).wide(23), .5), (0, H(f'{C1}gong_01', .35, 3).wide(9), .5), (0, sub(100, 18, 2.0, 1.5), 1.3))
@sound('ignite', 1, -11, True, wet=.4)
def _(i): return mix((0, swell(P('synthesized-fire-sound-effect', .7, .2, 2).cut(0, .55), .55), .7), (.5, H(f'{RS}spell_fire_03', .5, 3).wide()), (.5, H('chunky-explosion/', .6, 2.5).low(900).die(2.5), .9), (.55, P('synthesized-fire-sound-effect', .8, .5, 2.4, .05, 1.6).wide(17), .5), (.5, sub(75, 24, 1.6, 1), 1.0), (.4, P(f'{BA}Demon Call.', .6, 9.4, 2.0, .5, 1.2), .4))

# ---- his voice, and the eyes
@sound('effort', 6, -16.5, wet=.3, vary=.06)
def _(i): return mix((0, VO(["fight grunt 1", "fight grunt 2", "snarl 3", "fight grunt 1", "growl 2", "fight grunt 2"][i], [.8, .8, .78, .7, .8, .7][i])), (.02, P(f'{RP}RPG Sound Pack/NPC/giant/giant{1 + i % 5}.', .55, 0, None, .01, .15).low(1500), .45))
@sound('growl', 4, -14.5, True, wet=.4)
def _(i): return mix((0, VO(f'growl {1 + i}', .74, 2.2).wide(9)), (.05, P(f'{BA}Beast Growl {[3, 5, 4, 3][i]}', .8, 0, 1.6, .1, .6), .7))
@sound('pain', 4, -15, wet=.35)
def _(i): return mix((0, VO(["fight grunt 3", "snarl 2", "fight grunt 1", "snarl 3"][i], [.95, .9, .9, .7][i], .85)), (0, P(f'{RP}RPG Sound Pack/NPC/ogre/ogre{[2, 3, 4, 1][i]}.', .55, 0, None, .005, .2).low(1800), .5))
@sound('scream', 2, -13.5, True, wet=.6)
def _(i): return mix((0, P(f'{DV}{["snarl 1", "growl 4"][i]}', [.82, .9][i], 0, 2.4, .01, .8).hot(1.5).wide(9)), (0, P(f'{BA}Dieing Beast', [.55, .5][i], .1, None, .01, .5).wide(), .7), (.03, P('cc0-deep-monster-roar/', .9, .2, 1.8, .03, .7), .7))
@sound('roar', 1, -11, True, wet=.6, duck=.5)
def _(i): return mix((0, P('cc0-deep-monster-roar/', .85, .15, 2.9, .02, 1.1).hot(2).wide()), (.02, P(f'{CR2}roar_05', .42, 0, None, .02, .6).hot(2).wide(19), .8), (.05, P(f'{BA}Beast Growl 4', .8, 0, 2.6, .05, 1), .7), (.03, P(f'{DV}growl 4', .62, 0, 2.6, .03, 1).hot(1.6).wide(11), .9), (0, H('chunky-explosion/', .6, 2.6).die(2.6), .6), (0, sub(60, 20, 2.0, 1.5), 1.0))
@sound('dying', 1, -10.5, True, wet=.7)
def _(i): return mix((0, P(f'{DV}dies', .72, 0, None, .02, 1.0).wide()), (.1, P(f'{BA}Dieing Beast', .42, 0, None, .1, 1.2).wide(15), .5), (1.4, P('ghost-breath/', .55, .6, 2.6, .5, 2.2), .6))
@sound('learn', 3, -15.5, True, wet=.6)
def _(i): return mix((0, H(f'{SL}slime_{["09", "03", "05"][i]}', .6, .9).wide()), (.05, H(f'squish-sounds-effects/squish_0{[1, 4, 6][i]}', .55, .8), .7), (0, H(f'{C1}gong_0{1 + i % 2}', .5, 2.2), .55), (.15, P('ghost-breath/', .9, .9, 1.6, .3, .9).wide(17), .55), (0, sub(75, 38, .9), .7))
@sound('watch', 1, -16, True, wet=.7)
def _(i): return mix(*[(.03 + .11 * k + .02 * (k % 3), S(H(f'{SL}slime_{(k * 4) % 15 + 1:02}', .62 + .03 * (k % 4), .7).x * np.array([[1 - .4 * (k % 3), .2 + .4 * (k % 3)]])), .8 - .02 * k) for k in range(12)], (0, P(f'{BA}Children Spirit Sounds', .55, 3.0, 2.2, 1.0, 1.4), .6), (0, P(f'{BA}Demon Call.', .7, 8.5, 2.6, .6, 1.6).wide(), .5), (0, sub(58, 40, 2.4), .7))
@sound('counter', 2, -17, True, wet=.6)
def _(i): return mix((0, swell(clash([4, 41][i], .9, 1.0).back(), .22), .5), (.20, clash([6, 11][i], .7, 1.3).wide(), .55), (.18, P(f'{RP}RPG Sound Pack/NPC/shade/shade{[4, 11][i]}.', .65, 0, 1.0, .02, .5), .8))
@sound('red', 3, -14.5, True, wet=.45)
def _(i): return mix((0, H(f'{C1}gong_0{1 + i % 2}', .62, 1.4).hot(1.5)), (0, P(f'{BA}Beast Growl{[" 1", "", " 5"][i]}.', .8, 0, .9, .01, .4), .7), (0, clash([9, 10, 12][i], .6, 1.0), .35), (0, sub(98, 60, .5), .6))
@sound('forget', 1, -20, True, wet=.7)
def _(i): return mix((0, P('ghost-breath/', 1, .9, 1.6, .3, .9).back().wide()), (0, H(f'{C1}bell_03', .5, 1.6), .3))

# ---- endings and the menu
@sound('wasted', 1, -9, True, wet=.6, duck=.7)
def _(i): return mix((0, H('muffled-distant-explosion/', .8, 4.5).hot(3).die(5).wide()), (0, H(f'{C1}gong_01', .30, 4).wide(19), .7), (0, H('chunky-explosion/', .5, 2.8).low(700), .7), (.3, P('ghost-breath/', .5, .6, 2.8, .8, 2.5), .5), (0, sub(64, 20, 2.4, 1.5), 1.2))
@sound('death', 1, -10, True, wet=.6, duck=.6)
def _(i): return mix((0, H('impact/ImpactMeat01.flac', .5, .7).hot(2)), (.02, H(f'{WB}7.', .6, 1.3).wide(), .7), (.10, H(f'{FW}sword-knife-clash-36', .8, 1.0), .25), (.05, H(f'{SL}splash_01', .5, 2), .4), (.25, P('ghost-breath/', .7, .9, 2.4, .5, 1.9).wide(15), .8), (0, sub(80, 22, 1.8, 1), 1.1))
@sound('win', 1, -12, True, wet=.8, duck=.4)
def _(i): return mix((0, H(f'{C1}gong_02', .32, 3.6).wide(), .8), (.1, P(f'{BA}Children Spirit Sounds', .5, 3.4, 3.4, 1.2, 2.4).wide(19), .6), (0, H('muffled-distant-explosion/', 1, 3.5).die(4), .7), (.05, chime(146.8, 5, ((1, 1), (1.5, .6), (2, .5), (3, .25), (4, .12))).wide(), .45), (0, sub(55, 27, 2.4), .8))
@sound('ui', 3, -25, wet=.2)
def _(i): return mix((0, H(f'{RS}item_stone_0{[2, 3, 4][i]}', .8, .25)), (0, chime(588, .4), .12))
# ---- the scenes
@sound('leapup', 2, -12.5, True, wet=.35)
def _(i): return mix((0, H('impact/ImpactStone.flac', .35, .8).hot(3)), (0, H(f'{BF}bfh1_rock_breaking_0{2 + i}', .6, 1.4), .7), (.03, H(f'{SL}splash_{["01", "05"][i]}', .5, 1.8).wide(), .6), (.05, M(SW + ['31', '41'][i], .32, .30, 1.9).wide(17), .9), (.05, P('wind-whoosh-loop/', .9, 2.2, 1.6, .2, .9), .6), (0, P(f'{RP}RPG Sound Pack/NPC/giant/giant{1 + i}.', .5, 0, None, .01, .3), .5), (0, sub(80, 24, .9, 1.5), 1.1))
@sound('gouge', 2, -12, True, wet=.4, duck=.7)
def _(i): return mix((0, H('impact/ImpactMeat01.flac', .38, 1.0).hot(3).wide()), (0, clash([5, 41][i], .45, 2.0).high(400), .30), (.01, H(f'{WB}{[1, 7][i]}.', .5, 1.6).wide(13), 1.0), (.02, H(f'{SL}slime_09', .42, 1.4).hot(2).wide(9), .7), (.12, P('2-wooden-squish-splatter-sequences/crack11', .75, [4.6, 1.0][i], 1.5).wide(19), .8), (.05, H(f'{SL}splash_{["07", "01"][i]}', .45, 2.2).wide(23), .6), (.15, P(f'{BA}Spirit Shout', [.7, .62][i], .1, None, .05, 1.0).wide(), .5), (0, sub(95, 20, 1.6, 2), 1.4))
@sound('ripdown', 2, -14.5, True, wet=.3)
def _(i): return mix(*[(.09 * k, H(f'{WB}{(k * 3 + i) % 10 + 1}.', .62 + .02 * k, .6), .75) for k in range(7)], (0, P('ripping-into-meat/', .6, [7.0, 20.0][i], .62, .02, .2).hot(2).wide(9), 1.0), (0, M(SW + '32', .5, .40, 1.0).wide(15), .55), (0, P(f'{FW}sword-table-leg-scrape-0{2 + i}', .55, .2, .5, .03, .2).low(3000), .25), (.1, P(f'{SL}loop_water_03', .55, 0, .6, .05, .4).low(2500).wide(21), .6))
@sound('crash', 2, -13, True, wet=.35, duck=.4)
def _(i): return mix((0, H('chunky-explosion/', .8, 2).die(2).wide()), (0, H('impact/ImpactStone.flac', .33, .9).hot(3), .9), (0, H(f'{BF}bfh1_rock_breaking_0{1 + i}', .5, 1.8), .7), (.02, H(f'{SL}splash_{["05", "01"][i]}', .42, 2.4).wide(17), .8), (.10, P('2-wooden-squish-splatter-sequences/crack12', .7, [.2, 3.6][i], 1.4).wide(11), .5), (.02, H(f'{RP}RPG Sound Pack/inventory/armor-light', .5, .8), .4), (0, sub(78, 22, 1.2, 1.5), 1.3))
@sound('bloodfall', 2, -17.5, True, wet=.2)
def _(i): return mix((0, P(f'{SL}loop_water_0{[1, 2][i]}', .55, .2, 1.8, .15, 1.3).low(2600).wide(17)), (0, P(f'{SL}loop_bubbles_1', .6, .5, 1.6, .2, 1.0), .5), (.3, H(f'{SL}slime_10', .5, 1), .4))
@sound('bloodrain', 1, -19, True, wet=.15)
def _(i): return mix((0, P(f'{SL}loop_rain', .62, 0, 3.0, .5, 1.6).low(3200).wide(21)), *[(.2 + .23 * k, S(H(f'{SL}slime_{(k * 5) % 15 + 1:02}', .8, .4).x * np.array([[1 - (k % 2) * .8, .2 + (k % 2) * .8]])), .35) for k in range(10)])
@sound('strain', 3, -14.5, True, wet=.3)
def _(i): return mix((0, P(f'{FW}quiver-leather-squeeze-{["06", "04", "15"][i]}', [.75, .7, .6][i], 0, 1.3, .12, .4).wide(9), .9), (.25, P(f'{FW}quiver-leather-squeeze-{["13", "14", "05"][i]}', .5, 0, .9, .1, .3), .8), (0, P('ripping-into-meat/', .42, [2.0, 8.0, 20.0][i], .55, .35, .4).low(1400), .40), *[(t, H(f'{DB}{(i * 2 + k * 3) % 10 + 1}.', .62 + .05 * k, .4), v) for k, (t, v) in enumerate([(.30, .35), (.62, .5), (.88, .75)])], (0, swell(sub(58, 70, 1.4), 1.2, 1.4), .16))
@sound('slip', 2, -14, True, wet=.25)
def _(i): return mix((0, H(f'{DB}{[4, 7][i]}.', .6, .6).hot(1.6), .9), (0, P(f'{RP}RPG Sound Pack/inventory/armor-light', .65, .02, .6), .8), (.05, H('impact/ImpactMeat02.flac', .55, .4).low(1200), .8), (.02, P(f'{FW}quiver-leather-squeeze-{["12", "09"][i]}', .7, 0, .5), .6), (.05, sub(90, 38, .35), .7))
@sound('groan', 3, -13, True, wet=.45)
def _(i): return mix((0, P(f'{DV}growl {[2, 4, 3][i]}', [.62, .58, .66][i], 0, 1.7, .22, .45).hot(1.5).wide(9)), (.05, P(f'{BA}Beast Growl {[5, 3, 4][i]}', .62, 0, 1.5, .3, .5), .6), (.10, P(f'{RP}RPG Sound Pack/NPC/giant/giant{[2, 4, 1][i]}.', .5, 0, None, .1, .2).low(1500), .5))
@sound('tearoff', 2, -12.5, True, wet=.35, duck=.75)
def _(i): return mix((0, H(f'{DB}{[3, 5][i]}.', .55, .9).hot(2)), (.03, H(f'{WB}{[1, 8][i]}.', .55, 1.3).wide(), 1), (0, P('ripping-into-meat/', .55, [13.0, 24.0][i], .7, .005, .3).hot(3).wide(9), 1.0), (.18, H(f'{DB}{[8, 2][i]}.', .5, 1.0).hot(2), .9), (.10, P('2-wooden-squish-splatter-sequences/crack11', .7, [5.6, 2.4][i], 1.6).wide(19), .8), (.2, H(f'{SL}splash_{["07", "05"][i]}', .5, 2).wide(23), .6), (0, H(f'{BF}bfh1_metal_falling_0{1 + i}', .5, 1.2), .3), (0, sub(105, 24, 1.1, 2), 1.2))
@sound('armfall', 3, -13, True, wet=.3)
def _(i): return mix((0, H('impact/ImpactMeat02.flac', .42, .8).hot(2)), (0, H(f'{RP}RPG Sound Pack/inventory/armor-light', .5, .8), .7), (.02, H(f'{WB}{[6, 9, 10][i]}.', .6, 1), .6), (.02, H(f'{SL}splash_{["01", "05", "07"][i]}', .55, 1.6).wide(), .6), (.13, H(f'{BF}bfh1_metal_falling_0{1 + i}', .6, 1.2).wide(9), .45), (.10, clash([34, 35, 19][i], .55, 1.0), .16), (0, sub(80, 28, .6, 1), 1))
@sound('maskbreak', 1, -13, True, wet=.4, duck=.4)
def _(i): return mix((0, H(f'{BF}bfh1_metal_hit_02', .5, .9).hot(2)), *[(t, H(f'{DB}{k + 2}.', .7, .7), v) for k, (t, v) in enumerate([(0, 1), (.13, .6), (.30, .8), (.52, .9)])], (.02, H(f'{WB}4.', .6, 1.4).wide(), .8), (.10, P('ripping-into-meat/', .6, 16.0, .9, .01, .4).hot(2), .7), (.05, H(f'{BF}bfh1_glass_breaking_01', .5, 1.4).wide(15), .25), (0, sub(90, 28, .8, 1), .9))
@sound('crush', 1, -11, True, wet=.5, duck=.85)
def _(i): return mix((0, H(f'{DB}5.', .45, 1.2).hot(3).wide()), (0, H(f'{WB}6.', .45, 1.6).wide(9), .9), (.02, H(f'{BF}bfh1_glass_breaking_06', .42, 2).wide(17), .5), (0, H('impact/ImpactMeat01.flac', .35, 1).hot(3), .9), (.06, H(f'{SL}splash_01', .42, 2.4).wide(23), .6), (0, H('muffled-distant-explosion/', .8, 4.5).hot(3).die(4.5).wide(13), 1.1), (0, H(f'{RS}spell_fire_05', .4, 2.4).low(2600), .6), (0, H(f'{C1}gong_01', .3, 3.4), .45), (0, sub(100, 17, 2.4, 2), 1.4))
@sound('falling', 1, -14, True, wet=.3)
def _(i): return mix((0, swell(P('wind-whoosh-loop/', .8, 0, 4), 1.50, 2.0).wide()), (0, swell(P('muffled-distant-explosion/', .8, 0, 4).back(), 1.50, 3), .8), (.1, P(f'{BA}Demon Growl', .8, .2, 1.8, .4, .3).cut(0, 1.5).fade(.3, .1), .5), (0, rise(40, 120, 1.50).peak(), .4))
# ---- the place, in loops
@sound('air0', 1, -36, True)
def _(i): return mix((0, L('wind1/wind1').low(1800).cut(2, 14.5).peak()), (0, S(np.tile(L(f'{SL}loop_water_02').x, (3, 1))).low(1500).cut(0, 14.5).peak(), .10)).loop(12.5)
@sound('air1', 1, -34, True)
def _(i): return mix((0, L('wind1/wind3').low(1400).cut(2, 15.5).peak(), .8), (0, L('loopable-dungeon-ambience/').cut(12, 15.5).peak(), .8), (0, S(np.tile(L(f'{SL}loop_water_02').x, (3, 1))).low(1200).cut(0, 15.5).peak(), .08)).loop(13.5)
@sound('air2', 1, -32, True)
def _(i): return mix((0, L('loopable-dungeon-ambience/', .7).cut(30, 15.5).peak()), (0, S(np.tile(L('synthesized-fire-sound-effect', .6).cut(.5, 11).x, (2, 1))).low(900).cut(0, 15.5).peak(), .28), (0, L('wind1/wind3', .6).low(500).cut(1, 15.5).peak(), .7)).loop(13.5)
@sound('air3', 1, -32, True)
def _(i): return mix((0, L('ambient-horror/ambient_horror.wav', .8).cut(2, 17.5).low(1800).peak()), (0, L('wind1/wind1', .5).low(350).cut(1, 17.5).peak(), .8)).loop(15.5)

def make(name):
    f, n, level, wide, o = B[name]; out = []
    for i in range(n):
        try: s = f(i)
        except SystemExit as e: raise SystemExit(f'{name} {i}: {e}')
        if not name.startswith('air'): e = np.abs(s.x).max(1); k = np.flatnonzero(e > e.max() * .0022); s = s.cut(0, (k[-1] + 1) / SR).fade(.0005, .05)
        s = (s if wide else s.mono()).high(34).peak(.8); out.append((s, loud(s.x)))
    return name, out
def write(p, x, ch):
    raw16 = (np.clip(x[:, :ch], -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', str(ch), '-i', '-', *(['-c:a', 'libopus', '-b:a', '64k' if ch == 1 else '104k', '-vbr', 'on'] if p.suffix == '.opus' else []), str(p)], input=raw16, check=True)
if __name__ == '__main__':
    names = [n for n in sys.argv[1:] if n in B] or list(B); test = len(sys.argv) > 1; D = R / 'shots/sounds'; (D if test else R / 'src/sounds').mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as p: made = dict(p.map(make, names))
    if test:
        for n, t in made.items():
            for i, (s, l) in enumerate(t): write(D / f'{n}{i}.wav', s.x, 2)
        sys.exit()
    bank = {}; tape = {False: [], True: []}; at = {False: 0, True: 0}
    for n in names:
        _, _, level, wide, o = B[n]; q = []
        m = min(l for _, l in made[n])   # every take of one sound equally loud
        for s, l in made[n]: s = s.g(10 ** ((m - l) / 20)); gap = np.zeros((int(.06 * SR), 2)); tape[wide] += [s.x, gap]; q.append([round(at[wide] / SR, 4), round(s.d, 4)]); at[wide] += len(s.x) + len(gap)
        bank[n] = {'at': q, 'g': round(float(10 ** ((level - m) / 20)) / 2.4, 4), **({'wide': 1} if wide else {}), **o}
    for w, f in ((False, 'mono'), (True, 'wide')): write(R / f'src/sounds/{f}.opus', np.concatenate(tape[w]), 2 if w else 1); print(f, round(at[w] / SR), 's', round((R / f'src/sounds/{f}.opus').stat().st_size / 1e6, 2), 'MB')
    (R / 'src/sounds/bank.json').write_text(json.dumps(bank, separators=(',', ':')).replace('},', '},\n'), 'utf-8'); print(len(bank), 'sounds,', sum(len(t) for t in made.values()), 'takes')
