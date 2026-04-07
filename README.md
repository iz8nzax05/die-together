# Die Together

A roguelike dungeon crawler built with Pygame. Explore procedurally generated dungeons, fight enemies, collect loot, and reach the exit to go deeper.

![Assets](assets/player.png)

---

## Features

- Procedurally generated dungeons — every run is different
- Enemy AI with room-based patrol and chase detection
- Loot system with 4 rarity tiers: Common (50%) / Rare (25%) / Epic (15%) / Legendary (10%)
- In-game shop — spend coins on health, stamina, and speed upgrades
- Hazards: patrolling enemies, saw blades, flying rocks
- Animated sprite sheets with directional flipping
- Sprint mechanic with stamina regeneration
- F3 debug mode + P no-clip for testing

---

## Procedural Generation Algorithms

**Room placement** — rooms placed with random or proximity clustering (40% chance to cluster near existing rooms). Non-overlap validated with 2-tile padding.

**Hallway connection** — uses a greedy Minimum Spanning Tree algorithm. Iteratively connects the nearest unconnected room to the existing connected set. Three hallway styles: L-shaped, straight, curved.

**Connectivity validation** — flood fill from spawn checks every room is reachable before accepting a generated level. Automatically regenerates if any room is unreachable.

---

## Running it

```bash
pip install pygame-ce
python full_game.py
```

---

## Structure

```
full_game.py                 # Full game (~1,820 lines)
assets/                      # Pixel art sprites
  player.png, enemy.png, coin.png, chest.png, rock.png
```

**10 classes**: ImageLoader, Room, Coin, Chest, Rock, FlyingRock, Enemy, SawBlade, Player, WorldGenerator.
