# Die Together

A roguelike dungeon crawler built with Pygame. Explore procedurally generated dungeons, fight enemies, collect loot, and reach the exit to go deeper.

---

## Features

- Procedurally generated dungeons — every run is different
- Enemy AI with room-based patrol and chase detection
- Loot system with 4 rarity tiers: Common (50%) / Rare (25%) / Epic (15%) / Legendary (10%)
- In-game shop — spend coins on health, stamina, and speed upgrades
- Hazards: patrolling enemies, saw blades, flying rocks
- Animated sprite sheets with directional flipping
- Sprint mechanic with stamina regeneration
- Inventory system with 4 item slots
- Progressive difficulty scaling per level

---

## Procedural Generation

**Room placement** — rooms placed with random or proximity clustering (40% chance to cluster near existing rooms). Non-overlap validated with 2-tile padding.

**Hallway connection** — uses a greedy Minimum Spanning Tree algorithm. Iteratively connects the nearest unconnected room to the existing connected set. Three hallway styles: L-shaped, straight, curved.

**Connectivity validation** — flood fill from spawn checks every room is reachable before accepting a generated level. Automatically regenerates if any room is unreachable.

---

## Controls

| Key / Input | Action |
|---|---|
| `WASD` / Arrow keys | Move |
| `Shift` | Sprint (uses stamina) |
| `1` `2` `3` `4` | Use inventory item |
| `R` | Restart (after game over) |
| `F3` | Toggle dev mode |
| `P` | Toggle no-clip + invincibility |
| `ESC` | Quit |

**Shop** — `WASD` to navigate, `Enter` / `Space` to buy.

---

## Running it

```bash
pip install pygame-ce
python full_game.py
```

Drop pixel art PNGs into the `assets/` folder (`player.png`, `enemy.png`, `coin.png`, `chest.png`, `rock.png`, `exit.png`) for sprites — the game falls back to simple shapes if images are missing. See `assets/README.txt` for details.

---

## Structure

```
full_game.py                 # Full game (~1,820 lines)
assets/                      # Pixel art sprites (optional)
  README.txt                 # Asset format guide
```

**10 classes**: ImageLoader, Room, Coin, Chest, Rock, FlyingRock, Enemy, SawBlade, Player, WorldGenerator.
