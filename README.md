# Dustfall

A wave-survival first-person shooter that runs in the browser and is written in Python.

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
| Move | W A S D or arrow keys |
| Aim and fire | Mouse |
| Sprint | Shift |
| Jump | Space |
| Switch weapon | 1, 2, 3 or mouse wheel |
| Reload | R |
| Pause | Esc |

Headshots do double damage. The pistol never runs out of ammo. Destroyed robots sometimes drop
health or ammo.

## Code

| Path | Contents |
| --- | --- |
| `dustfall/config.py` | Weapon, enemy and wave balance. Start here to tune the game. |
| `dustfall/arena.py` | Map layout and spawn points |
| `dustfall/simulation.py` | Game rules, with no browser code |
| `dustfall/physics.py`, `navigation.py` | Collision, ray casts and enemy pathfinding |
| `dustfall/web/` | Drawing, sound, HUD and input |
| `pyscript.toml` | Python files and libraries the browser loads. Add new modules here. |

## Test

The game rules run in ordinary Python, so the tests need no browser or packages.

```bash
python3 -m unittest discover -s tests
```

## Deploy

The project is a static site. On GitHub Pages, choose **Deploy from a branch** and serve the
repository root.

## License

[MIT](LICENSE)
