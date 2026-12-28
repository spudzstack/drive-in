# Dustfall

A zombie wave-survival first-person shooter that runs in the browser and is written in Python.

**[Play it in your browser](https://spudzstack.github.io/dustfall/)** (keyboard and mouse needed)

The Python code runs client-side through [PyScript](https://pyscript.net) (CPython compiled to
WebAssembly). [Three.js](https://threejs.org) does the 3D drawing and is called from Python.
There is no game server and no build step.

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
| Switch weapon | 1, 2, 3 or mouse wheel |
| Reload | R |
| Pause | Esc |

Aiming down sights zooms in, tightens your shots and steadies recoil, but slows you down.
If the browser can't capture the mouse, move the cursor to the left or right edge to keep turning.
Headshots do double damage. The pistol never runs out of ammo. Dead zombies sometimes drop
health or ammo.

| Zombie | Appears | Watch out for |
| --- | --- | --- |
| Walker | Wave 1 | Numbers. Back away when it raises its arms. |
| Runner | Wave 2 | Faster than you can walk. Sprint, or shoot it early. |
| Spitter | Wave 3 | Spits acid from range. Use cover. |
| Brute | Wave 4 | Takes a lot of shots and hits very hard. |
| **The Usher** | Wave 10, then every 20 | A boss who breaks the lamps and stalks you in the dark. |
| **The Projectionist** | Wave 20, then every 20 | A four-armed giant with a projector lamp in his chest. |

The Usher rushes you, strikes and hides again. Listen for him: his footsteps and whispers come
from wherever he is. Your flashlight slows him, and he flees if you
hold it on him for long enough. When he is badly hurt he cuts the power and your flashlight
starts to fail.

The Projectionist shrugs off most bullets. Jump the shockwave when his spiked fist lands, then
shoot the lamp in his chest while it is open. You can also shoot off his back arms, one with
blades and one with the fist. After that he burns you with a beam from the lamp: hide behind a
container, or circle him up close. When he is badly hurt he puts out every light.

Beat a boss to win, then stop or keep going: each returns tougher every time.
Add `?wave=10` or `?wave=20` to the address to practise a fight. Practice runs don't count as a best score.

## Code

| Path | Contents |
| --- | --- |
| `dustfall/config.py` | Weapon, enemy and wave balance. Start here to tune the game. |
| `dustfall/arena.py` | Map layout and spawn points |
| `dustfall/simulation.py` | Game rules, with no browser code |
| `dustfall/boss.py`, `usher.py`, `projectionist.py` | How the bosses think |
| `dustfall/physics.py`, `navigation.py` | Collision, ray casts and enemy pathfinding |
| `dustfall/web/` | Drawing, sound, HUD and input |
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
