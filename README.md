# The Pupil

One boss fight, in the browser. The boss watches how you play and learns your habits, then uses them against you.

![Title screen and the three phases](docs/phases.jpg)

## Play

Download the repo and open `index.html`, or on Windows double-click `Play The Pupil.bat`. It works offline.

| | Keyboard | Controller |
|---|---|---|
| Move | WASD | Left stick |
| Light / heavy attack | Left / right click | RB / RT |
| Roll / run | Space / Shift | Tap B / hold B |
| Jump | F | A |
| Blood art: hold, then light or heavy | R | LT |
| Parry | Q | LB |
| Drink | E | X |
| Lock on | Tab | Right stick |

A red glint on the blade means that attack can't be parried. Glowing circles on the floor mean something is about to come up there.

## Your sword

A long katana with a five-cut light combo, two-hit thrusting heavies you can charge, and different cuts out of a run, a roll, a step or a jump. Every hit builds up bleed (the thin red line under the boss's bars), and when it fills he loses a chunk of health.

The blood art uses the blue bar, which fills as you land hits. Hold the button to sheathe the sword, then press light for a fast, wide draw cut or heavy for a long lunging thrust.

## The boss

He fights with a glaive: thrusts from far out, sweeping strings that change their ending, a delayed stab behind a cloud of fire, a run around your side, leaps, a grab, and swords that burst out of the floor. In the second phase he has two more arms, moves faster, and sinks into the ground to come up under you.

He arrives by jumping out of the eclipse, and a short scene plays between phases. First he tears every eye out of the arena and feeds them to himself, and his mask splits open. Then he puts out the eclipse and takes its place. Space or B skips all of it.

If you win, you get to dance.

The picture flashes red, black and white when an eye opens and on some heavy hits. If flashing bothers you, turn **Impact flashes** down to zero in the settings. **Screen shake** has its own slider.

## How it learns

The mask has nine closed eyes, one per habit: rolling left, right, back or in, dodging early, drinking when hurt, getting greedy, relying on parries, and staying far away. When it's sure about one, that eye opens, a giant one opens somewhere around the arena, and it starts planning around it. Once the mask has split, they open on the ring behind his head instead. If you always roll left, it will stab the spot where you land.

It can be wrong. Stop doing the thing and the eye closes again, or fake a habit on purpose and punish it for believing you. It remembers you between attempts unless you tell it to forget.

In the third phase it fights with your own moves, picked by how often you used them.

The pillars stop you and block its flying cuts, but only once. Its sword goes straight through them.

## Building

`python tools/setup.py` fetches three.js, Jolt Physics, Effekseer and esbuild, `python tools/build.py` makes `index.html`. The libraries go in `vendor/`, or in a `downloads` folder next to the project if there is one.

Falling stone and bodies use [Jolt Physics](https://github.com/jrouwe/JoltPhysics.js) and the hit effects use [Effekseer](https://effekseer.github.io/en/), both MIT licensed (see `THIRD_PARTY.txt`). The effects are written in `tools/effects.py`. To change them, run `python tools/setup.py --effects` once to get the Effekseer editor (Windows).

The two fighters are human bodies from [MakeHuman](https://static.makehumancommunity.org/) (CC0), and `tools/people.py` cuts their armour and clothes to fit. The boss's plate is shaped in `tools/boss.py`, and the ornament on it is sculpted by `tools/relief.py`. It needs Blender's Python with the MPFB add-on, but you only have to run it to change how they look.

`tools/bots.js` plays the fight with simulated players for balancing. A bot that always rolls left beats a boss that can't learn more than half the time, and almost never beats the real one. `tools/motion.js` measures how smooth the moves are, `tools/reach.js` checks that every attack can hit, `tools/strip.py` takes film strips of them, and `tools/ink.py` does the same for the impact frames. His entrance and the scenes between phases are in `src/scenes.js`, and `tools/scene.py` films them. The dances are in `src/emotes.js`, filmed by `tools/dance.py`.
