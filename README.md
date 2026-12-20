# Die Together

A roguelike dungeon crawler. Explore procedurally generated dungeons, fight enemies, loot
chests, and push for the exit to go deeper — loot comes in 4 rarity tiers (common down to
legendary), there's a shop between runs to spend coins on health/stamina/speed, and difficulty
scales up as you go.

Dungeons generate by placing rooms (sometimes clustered near each other, sometimes scattered),
then connecting them with hallways using a greedy minimum-spanning-tree pass — it just keeps
linking the nearest unconnected room to the ones already joined up, mixing straight, L-shaped,
and curved hallways. Before a level is accepted, a flood fill from the spawn point checks every
room is actually reachable; if anything's cut off, it just regenerates.

```bash
pip install pygame-ce
python full_game.py
```

Move with WASD or arrow keys, sprint with Shift, use items with `1`–`4`, `F3` for dev mode, `P`
for no-clip/invincibility. Drop your own pixel art into `assets/` (player/enemy/coin/chest/rock/
exit PNGs) — it falls back to plain shapes if any are missing.
