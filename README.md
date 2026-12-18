# Mahasona (මහසෝනා)

A first-person 3D night game based on the Sri Lankan legend of Mahasona.

Jayasena lost his head to a kick from the giant Gotaimbara, one of King Dutugemunu's warriors. A god gave him a bear's head in a hurry and fitted it backwards. Now he wanders at night as Mahasona. Tonight he came to your yard, and you only have a torch and an axe.

## Full version (Unreal Engine 5)
The bigger version of the game is made in Unreal Engine 5, with a realistic night village, Mahasona with his curved sword and red sarong, burning torches and night sounds.

Download it for Windows on itch.io: https://kpulathisi.itch.io/mahasona

## Play online (web version)
Every push to `main` deploys the game to GitHub Pages:
https://kpulathisi.github.io/Mahasona/

## Places
- Village yard: a house, a well and coconut trees
- Graveyard: where he lives
- Jungle path: deep in the trees
- My yard: use your own photos. One 360 panorama (2:1 shape) puts you inside it. Several normal photos stand around the yard like walls.

## Controls
- Computer: click to look, WASD to move, Shift to run, click to swing the axe, F for the torch
- Phone: left stick to move, drag the right side to look, AXE and TORCH buttons

## Tips
- Shine the torch on him to slow him down. It also stops him from charging.
- The torch battery runs down. Switch it off to charge it again.
- Hit him while his arms are raised to break his attack and do extra damage.
- Each night he comes back stronger.

## Files
- `index.html`: page, menu and HUD
- `game.js`: the game (Three.js, loaded from a CDN, no build step)
- `melee-2d.html`: the first 2D melee prototype

## Run locally
The game uses JavaScript modules, so open it through a small local server:

```
npx serve .
```

Then open the address it prints.
