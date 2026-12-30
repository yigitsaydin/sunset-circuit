# Sunset Circuit

[Play Sunset Circuit](https://yigitsaydin.github.io/sunset-circuit/)

Race three opponents over three laps of a low-poly alpine circuit at sunset. Pass the checkpoints in order and try to beat your best lap.

| Action | Keys |
| --- | --- |
| Accelerate | W or ↑ |
| Brake or reverse | S or ↓ |
| Steer | A / D or ← / → |
| Drift | Space |
| Reset to the course | R |

## Run locally

Serve the repository root with a static HTTP server, for example `python -m http.server 8000`, then open http://localhost:8000/. The game imports Three.js from jsDelivr and needs internet access. If a GLB fails to load, the game substitutes a geometric model.

## Project files

- index.html contains the game, UI and Three.js import map.
- models/ contains the five GLB assets used by the game.
- blender/ contains the editable Blender scene and generation script, tested with Blender 5.3.1.

To regenerate the assets, run racing.py in a saved, disposable Blender scene. The script clears that scene and writes GLBs to a models folder next to the blend file. Copy the generated GLBs into the repository's top-level models folder to update the game.
