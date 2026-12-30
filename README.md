# Drive-In Movie of the Dead

A zombie wave-survival first-person shooter that runs in the browser and is written in Python.

**[Play it in your browser](https://spudzstack.github.io/drive-in/)** on a computer, iPhone, iPad or Android device

The Python code runs client-side through [PyScript](https://pyscript.net) (CPython compiled to
WebAssembly). [Three.js](https://threejs.org) does the 3D drawing and is called from Python.
There is no game server and no build step.

![Zombie greasers and a carhop outside the diner](art/carhops.jpg)

## Run it

You need Python 3.10 or newer, and an internet connection so the page can load PyScript and
Three.js from their CDNs.

```bash
python3 serve.py
```

Open http://localhost:8000. Opening `index.html` directly as a file will not work.

## Controls

| Action | Input |
| --- | --- |
| Move | W A S D |
| Look | Mouse or arrow keys |
| Fire | Left click |
| Aim down sights | Hold right click |
| Sprint | Shift |
| Jump | Space |
| Switch weapon | 1 to 7, or mouse wheel |
| Reload | R |
| Pause | Esc |

On a phone or tablet, on-screen controls appear by themselves:

| Action | Touch |
| --- | --- |
| Move | Left thumb, anywhere on the left |
| Sprint | Push the stick far forward |
| Look | Drag anywhere on the right |
| Fire | Hold Fire. Drag while holding to keep aiming |
| Aim down sights, jump, reload, change weapon | Tap the buttons |

Touch aiming gets a little help near a zombie. Hold the phone sideways for a wider view. Android
goes full screen when you press Play. On an iPhone, use Share, then Add to Home Screen, and open
the game from there to play without Safari's bars.

The jukebox outside the diner plays three tunes, and a bullet makes it change the record. The films
play through the speakers between the cars. Options has a separate slider for the music.

Aiming down sights zooms in, tightens your shots and steadies recoil, but slows you down.
If the browser can't capture the mouse, move the cursor to the left or right edge to keep turning.
Headshots do double damage. The pistol never runs out of ammo.
The other guns are a rifle, a shotgun, an M16A4 that fires three-round bursts, a fully automatic P90,
an AK-47 and a SCAR-L. Dead zombies sometimes drop
health or ammo.

You can climb the parked cars, but zombies can still reach you up there. Cars give low cover. Trucks,
booths and the diner hide you completely.

| Zombie | Appears | Watch out for |
| --- | --- | --- |
| Walker (greasers, bowlers and carhops) | Wave 1 | Numbers. Back away when it raises its arms. |
| Runner (swimmers) | Wave 2 | Faster than you can walk. Sprint, or shoot it early. |
| Spitter (the cook) | Wave 3 | Spits acid from range. Use cover. |
| Brute (a biker) | Wave 4 | Takes a lot of shots and hits very hard. |
| **The Usher** | Wave 5, then every 10 | A boss who breaks the lamps and stalks you in the dark. |
| **The Projectionist** | Wave 10, then every 10 | A four-armed giant with a projector lamp in his chest. |

The Usher rushes you, strikes and hides again. Listen for him: his footsteps and whispers come
from wherever he is. Your flashlight slows him, and he flees if you
hold it on him for long enough. When he is badly hurt he cuts the power and your flashlight
starts to fail.

The Projectionist shrugs off most bullets. Jump the shockwave when his spiked fist lands, then
shoot the lamp in his chest while it is open. You can also shoot off his back arms, one with
blades and one with the fist. After that he burns you with a beam from the lamp: hide behind a
truck or a building, or circle him up close. When he is badly hurt he puts out every light.

Beat a boss to win, then stop or keep going: each returns tougher every time.
Add `?wave=5` or `?wave=10` to the address to practise a fight. Practice runs don't count as a best score.

## Concept art

Drawn by the game itself.

| The main feature | The lot |
| --- | --- |
| ![Zombies in front of the movie screen](art/main-feature.jpg) | ![The drive-in from above](art/the-lot.jpg) |

## Code

| Path | Contents |
| --- | --- |
| `dustfall/config.py` | Weapon, enemy and wave balance. Start here to tune the game. |
| `dustfall/arena.py` | Map layout and spawn points |
| `dustfall/simulation.py` | Game rules, with no browser code |
| `dustfall/boss.py`, `usher.py`, `projectionist.py` | How the bosses think |
| `dustfall/physics.py`, `navigation.py` | Collision, ray casts and enemy pathfinding |
| `dustfall/reloading.py` | How hands, magazines and shells move during a reload |
| `dustfall/music.py` | The jukebox tunes and film music, as notes |
| `dustfall/assist.py` | Aim help for touch screens |
| `dustfall/web/` | Drawing, sound, HUD and input |
| `dustfall/web/drivein.py`, `zombies.py` | The cars, diner and movie screen, and the crowd's clothes and hair |
| `dustfall/web/audio.py`, `radio.py` | Sound effects, and the music and where it comes from |
| `dustfall/web/touch.py`, `quality.py` | On-screen controls, and matching the resolution to the phone |
| `pyscript.toml` | Python files and libraries the browser loads. Add new modules here. |

## Test

The game rules run in ordinary Python, so the tests need no browser or packages.

```bash
python3 -m unittest discover -s tests
```

## Deploy

The project is a static site. GitHub Pages serves the root of `main`, so every push to `main`
updates the live game.

## License

[MIT](LICENSE)
