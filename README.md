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
| Drink for health | E | Y |
| Drink for mana | X | X |
| Lock on | Tab | Right stick |

You can change all of these under Controls.

He shows you every blow before it comes. Weapon up over the shoulder: a sweep. Drawn back beside the head with the free hand pointing at you: a long thrust. Low and coiled: quick jabs. Straight up: it's coming down. A gleam runs up the blade just before it falls. The one time he skips the show is when he already knows which way you roll.

A red glint on the blade means that attack can't be parried. Glowing circles on the floor mean something is about to come up there.

## Your sword

A long katana with a five-cut light combo, two-hit thrusting heavies you can charge, and different cuts out of a run, a roll, a step or a jump. Every hit builds up bleed (the thin red line under the boss's bars), and when it fills he loses a chunk of health.

The blood art uses the blue bar, which fills as you land hits, or from a blue pot. Hold the button to sheathe the sword, then press light for a fast, wide draw cut or heavy for a long lunging thrust.

## The boss

He fights with a glaive: thrusts from far out, sweeping strings that change their ending, a delayed stab behind a cloud of fire, a run around your side, leaps, a grab, and swords that burst out of the floor. In the second phase he has two more arms, moves faster, and sinks into the ground to come up under you.

Every time he changes he also gets attacks he didn't have before, and he opens with one of them:

![The eye beam, the ring of eyes, the blackout and the collapse](docs/attacks.jpg)

- **Phase two:** a beam from his eye that burns a line across the floor (the line goes up a moment later), the burning ring off his back thrown like a boomerang, a circle of eyes that fire one after the other, a four-blade spin that walks you down, and three walls of fire you can only roll through.
- **Phase three:** the lights go out and you only see his eye, five shadows of him cut from all sides, two rings of fire close in on you, the dead sun drops on the arena, and a pull that drags you in before it bursts (breaking his stance stops it). His cuts leave the blade and fly at you, columns of light follow your steps, a shadow repeats every cut he makes a moment later, and he jumps out of sight and comes down on the circle around your feet.

A roll makes you untouchable for its first 0.4 seconds, a backstep for a quarter of a second. Some of his attacks count on you knowing that.

He arrives by jumping out of the eclipse, and a short scene plays between phases. First he goes up to the six eyes in the sky and cuts them open, riding his blade down through one side and then the other. Later he tears off the arms he grew, which takes him a few tries, puts out the eclipse and takes its place. There is a lot of blood. Hold the roll button to skip all of it.

If you win, you get to dance.

The picture flashes red, black and white when he changes and on some heavy hits. If your computer is set to reduce motion, the flashes are off and the shake is small.

The game runs at 60 frames a second to keep laptops cool. **Frame limit** in the settings goes higher, and **Picture detail** makes it sharper or lighter.

You carry four pots for health and four for mana. They fill up again between phases, but your health doesn't: you start the next one with what you have left.

**Dev mode** in the menu is for testing and will go away later: shake and impact frames in percent, not dying, starting from any phase, every cutscene and piece of music, how smoothly your last fights ran, and an empty ground to look at the animations, as slowly as you want.

## Music

Each phase has its own piece, all built on the same tune: a waltz, then a war, then a lament that turns into the last fight. They change on the beat of the scene, and a second layer joins in when he is below half health. The music has no recordings in it. `src/music.js` writes the score and plays it on made-up instruments, and `tools/music.py` renders it.

The sounds are the opposite: real recordings of blades, armour, breaking bones, meat, stone, fire and voices, all public domain (CC0) from OpenGameArt. `tools/sounds.py` layers up to a dozen of them into each sound, with a few versions of everything so it doesn't repeat. `tools/packs.txt` lists every pack and who made it. Thank you to all of them.

## How it learns

The mask has six closed eyes, and the same six hang in the sky, three on each side of him. He watches how you roll, whether you get greedy, trust your parry, drink when you're hurt or keep your distance. When he's sure about something, an eye opens, follows you around, and never closes again, and he starts planning around it. By the end of the first phase all six are open. If you always roll left, it will stab the spot where you land.

It can be wrong. Stop doing the thing and it stops counting on it, or fake a habit on purpose and punish it for believing you. It remembers you between attempts unless you tell it to forget.

In the third phase it fights with your own moves, picked by how often you used them.

The pillars stop you and block its flying cuts, but only once. Its sword goes straight through them.

## Building

`python tools/setup.py` fetches three.js, Jolt Physics, Effekseer and esbuild, `python tools/build.py` makes `index.html`. The libraries go in `vendor/`, or in a `downloads` folder next to the project if there is one.

Falling stone and bodies use [Jolt Physics](https://github.com/jrouwe/JoltPhysics.js) and the hit effects use [Effekseer](https://effekseer.github.io/en/), both MIT licensed (see `THIRD_PARTY.txt`). The effects are written in `tools/effects.py`. To change them, run `python tools/setup.py --effects` once to get the Effekseer editor (Windows).

The two fighters are human bodies from [MakeHuman](https://static.makehumancommunity.org/) (CC0), and `tools/people.py` cuts their armour and clothes to fit. The boss's plate is shaped in `tools/boss.py`, and the ornament on it is sculpted by `tools/relief.py`. It needs Blender's Python with the MPFB add-on, but you only have to run it to change how they look.

`tools/bots.js` plays the fight with simulated players for balancing. A bot that always rolls left does worse against the real boss than against one that can't learn. `tools/watt.py`, `tools/cost.py` and `tools/hot.py` measure how heavy the game is on the graphics chip and the processor. `tools/motion.js` measures how smooth the moves are, `tools/reach.js` checks that every attack can hit, `tools/strip.py` takes film strips of them, and `tools/ink.py` does the same for the impact frames. His entrance and the scenes between phases are in `src/scenes.js`, and `tools/scene.py` films them. The dances are in `src/emotes.js`, filmed by `tools/dance.py`.
