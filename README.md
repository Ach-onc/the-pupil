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
| Parry | Q | LB |
| Drink | E | X |
| Lock on | Tab | Right stick |

A red glint on the blade means that attack can't be parried.

## How it learns

The mask has nine closed eyes, one per habit: rolling left, right, back or in, dodging early, drinking when hurt, getting greedy, relying on parries, and staying far away. When it's sure about one, that eye opens and it starts planning around it. If you always roll left, it will stab the spot where you land.

It can be wrong. Stop doing the thing and the eye closes again, or fake a habit on purpose and punish it for believing you. It remembers you between attempts unless you tell it to forget.

In the third phase it fights with your own moves, picked by how often you used them.

The pillars stop you and block its flying cuts, but only once. Its sword goes straight through them.

## Building

`python tools/setup.py` fetches three.js, Jolt Physics, Effekseer and esbuild, `python tools/build.py` makes `index.html`. The libraries go in `vendor/`, or in a `downloads` folder next to the project if there is one.

Falling stone and bodies use [Jolt Physics](https://github.com/jrouwe/JoltPhysics.js) and the hit effects use [Effekseer](https://effekseer.github.io/en/), both MIT licensed (see `THIRD_PARTY.txt`). The effects are written in `tools/effects.py`. To change them, run `python tools/setup.py --effects` once to get the Effekseer editor (Windows).

The two fighters are human bodies from [MakeHuman](https://static.makehumancommunity.org/) (CC0), and `tools/people.py` cuts their armour and clothes to fit. It needs Blender's Python with the MPFB add-on, but you only have to run it to change how they look.

`tools/bots.py` runs simulated players against the boss for balancing. A bot that always rolls left beats a boss that can't learn nearly every time, and almost never beats the real one.
