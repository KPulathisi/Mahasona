# Mahasona - Unreal Engine 5 version

This folder holds the source for the Unreal Engine 5.9 version of Mahasona: a night village yard, Mahasona (Khaimera model restyled with a mane, red sarong, kaduwa sword and gold bracelet), burning torches, night sounds and axe combat.

## What is here
- `Mahasona.uproject`, `Config/`: the project file and settings
- `Scripts/`: Python scripts that build the game inside the Unreal Editor
  - `build_night_yard.py`, `build_village.py`, `dress_yard.py`: the night yard, house, well, fence, stream, torches
  - `import_fab_assets.py`: imports the free Fab models (palms, dead tree, rocks, logs, clay pot)
  - `build_fx.py`: fire flipbook material, flame torches, oil lamp, night ambience and fire sounds
  - `build_props.py`: Mahasona's sarong, mane, kaduwa, bracelet, and the player's axe and torch
  - `build_gameplay.py`: Mahasona AI (chase, claw, flinch, ragdoll death), player axe swing, health, sounds
- `SourceAssets/`: generated fire flipbook, sound clips (wav), prop models (obj) and textures, with the Python generators

## Not included (too big for GitHub)
- `Content/` binary assets. Rebuild them with the scripts above.
- Paragon: Khaimera (free on Fab). Add it to the project before running `build_props.py` and `build_gameplay.py`.
- The packaged Windows build.

## Rebuild
1. Create a First Person Blueprint project in UE 5.9 named Mahasona, copy this folder over it.
2. Add Paragon: Khaimera from Fab, and the Fab models listed in `import_fab_assets.py`.
3. In the editor console run, in order: `build_night_yard.py`, `tune_night_look.py`, `import_fab_assets.py`, `dress_yard.py`, `build_village.py`, `build_fx.py`, `build_props.py`, `build_gameplay.py` (for example `py "Scripts/build_fx.py"`).
