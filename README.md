# Die Together

A roguelike dungeon crawler. You explore procedurally generated dungeons, fight enemies, loot
chests, and push for the exit to go deeper. Loot comes in 4 rarity tiers, common down to
legendary, there's a shop between runs to spend coins on health, stamina, and speed, and
difficulty scales up the further you get.

Dungeons generate by placing rooms, sometimes clustered near each other, sometimes scattered,
then connecting them with hallways through a greedy minimum-spanning-tree pass. It just keeps
linking the nearest unconnected room to whatever's already joined up, mixing straight, L-shaped,
and curved hallways as it goes. Before a level is accepted, a flood fill from the spawn point
checks that every room is actually reachable, and if anything's cut off, it just regenerates.

```bash
pip install pygame-ce
python full_game.py
```

Controls: WASD or arrow keys to move, `Shift` to sprint, `1`-`4` to use inventory items, `F3` for
dev mode, `P` for no-clip and invincibility.

Drop your own pixel art into `assets/` (player, enemy, coin, chest, rock, and exit PNGs) and it'll
use those instead. It falls back to plain shapes if any are missing.
