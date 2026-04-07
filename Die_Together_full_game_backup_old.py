"""
Die Together - Full Roguelike Game
Explore dungeons, collect treasure, avoid enemies and hazards, reach the exit!
Progressive difficulty with each level!
"""

import pygame
import random
import math
import sys
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
# Reserve space for UI at top and bottom
UI_TOP_RESERVE = 150  # pixels for level, score, health, enemies
UI_BOTTOM_RESERVE = 110  # pixels for inventory and stamina bar
PLAYABLE_HEIGHT = WINDOW_HEIGHT - UI_TOP_RESERVE - UI_BOTTOM_RESERVE
GRID_HEIGHT = PLAYABLE_HEIGHT // GRID_SIZE
GRID_OFFSET_Y = UI_TOP_RESERVE // GRID_SIZE  # Grid starts below top UI

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)
DARK_GRAY = (40, 40, 40)
GREEN = (0, 255, 0)
BLUE = (50, 150, 255)
RED = (255, 50, 50)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (150, 50, 200)
GOLD = (255, 215, 0)
DARK_RED = (139, 0, 0)
CYAN = (0, 255, 255)

# Tile types
WALL = 0
FLOOR = 1
HALLWAY = 2
EXIT = 3
CAGE_WALL = 4  # Special wall type for enemy cages


class Room:
    """Represents a generated room"""
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.center_x = x + width // 2
        self.center_y = y + height // 2
        self.tiles = set()
    
    def intersects(self, other):
        return (self.x < other.x + other.width and
                self.x + self.width > other.x and
                self.y < other.y + other.height and
                self.y + self.height > other.y)
    
    def contains_point(self, x, y):
        return (self.x <= x < self.x + self.width and
                self.y <= y < self.y + self.height)
    
    def get_random_floor_pos(self):
        return (
            random.randint(self.x + 1, self.x + self.width - 2),
            random.randint(self.y + 1, self.y + self.height - 2)
        )


class Coin:
    """Collectible coin"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.value = 10
        self.collected = False


class Chest:
    """Treasure chest"""
    def __init__(self, x, y, level):
        self.x = x
        self.y = y
        self.value = 50 + (level * 20)  # More valuable in later levels
        self.collected = False


class Rock:
    """Throwable rock item"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False


class Enemy:
    """Enemy AI that patrols and chases player"""
    def __init__(self, x, y, level, room):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.room = room  # The room this enemy is confined to
        self.move_delay = 0
        self.move_speed = 15  # Slower movement (was getting too fast)
        self.chase_range = 5  # Reduced chase range (was 8+level)
        self.patrol_dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        self.patrol_steps = 0
        self.max_patrol_steps = random.randint(5, 10)
        self.dead = False
    
    def update(self, grid, player_x, player_y):
        """Update enemy AI"""
        if self.dead:
            return
        
        self.move_delay -= 1
        if self.move_delay > 0:
            return
        
        # Check if player is in the same room AND within chase range
        player_in_room = self.room.contains_point(player_x, player_y)
        dist = math.sqrt((player_x - self.x)**2 + (player_y - self.y)**2)
        
        if player_in_room and dist <= self.chase_range:
            # Chase player (slowly)
            self.chase_player(grid, player_x, player_y)
        else:
            # Patrol
            self.patrol(grid)
        
        self.move_delay = self.move_speed
    
    def chase_player(self, grid, player_x, player_y):
        """Chase toward player"""
        dx = 0 if self.x == player_x else (1 if player_x > self.x else -1)
        dy = 0 if self.y == player_y else (1 if player_y > self.y else -1)
        
        # Try to move toward player
        if dx != 0 and self.can_move(self.x + dx, self.y, grid):
            self.x += dx
        elif dy != 0 and self.can_move(self.x, self.y + dy, grid):
            self.y += dy
    
    def patrol(self, grid):
        """Patrol around spawn point"""
        self.patrol_steps += 1
        
        if self.patrol_steps >= self.max_patrol_steps:
            # Change direction
            self.patrol_dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
            self.patrol_steps = 0
            self.max_patrol_steps = random.randint(3, 8)
        
        new_x = self.x + self.patrol_dir[0]
        new_y = self.y + self.patrol_dir[1]
        
        if self.can_move(new_x, new_y, grid):
            self.x = new_x
            self.y = new_y
        else:
            # Hit wall, change direction
            self.patrol_steps = self.max_patrol_steps
    
    def can_move(self, x, y, grid):
        """Check if enemy can move to position (must stay in room)"""
        # Must stay in assigned room
        if not self.room.contains_point(x, y):
            return False
        
        if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
            return grid[y][x] != WALL and grid[y][x] != CAGE_WALL
        return False


class SawBlade:
    """Moving hazard that kills on contact"""
    def __init__(self, room, direction):
        self.room = room
        self.direction = direction  # 'horizontal' or 'vertical'
        
        if direction == 'horizontal':
            self.x = room.x + 1
            self.y = room.center_y
            self.dx = 1
            self.dy = 0
            self.min_x = room.x + 1
            self.max_x = room.x + room.width - 2
        else:  # vertical
            self.x = room.center_x
            self.y = room.y + 1
            self.dx = 0
            self.dy = 1
            self.min_y = room.y + 1
            self.max_y = room.y + room.height - 2
        
        self.move_delay = 0
        self.move_speed = 3
    
    def update(self):
        """Update saw blade position"""
        self.move_delay -= 1
        if self.move_delay > 0:
            return
        
        if self.direction == 'horizontal':
            self.x += self.dx
            if self.x >= self.max_x or self.x <= self.min_x:
                self.dx = -self.dx
        else:
            self.y += self.dy
            if self.y >= self.max_y or self.y <= self.min_y:
                self.dy = -self.dy
        
        self.move_delay = self.move_speed


class Player:
    """The player character"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.color = GREEN
        self.move_delay = 0
        self.move_speed = 8  # Normal speed
        self.sprint_speed = 4  # Sprint speed (faster)
        self.is_sprinting = False
        self.stamina = 150.0
        self.max_stamina = 150.0
        self.stamina_regen_rate = 0.2  # Per frame when not sprinting (slower regen)
        self.stamina_drain_rate = 3.5  # Per frame when sprinting (faster drain)
        self.health = 3
        self.max_health = 3
        self.score = 0
        self.invincible_timer = 0  # Invincibility frames after hit
        self.inventory = [None, None, None, None]  # 4 inventory slots
        self.selected_slot = 0
    
    def move(self, dx, dy, grid, is_sprint_pressed):
        """Try to move in a direction"""
        if self.move_delay > 0:
            return False
        
        # Check if we can sprint (need at least 5 stamina)
        can_sprint = is_sprint_pressed and self.stamina > 5
        self.is_sprinting = can_sprint
        
        new_x = self.x + dx
        new_y = self.y + dy
        
        if (0 <= new_x < GRID_WIDTH and 
            0 <= new_y < GRID_HEIGHT and 
            grid[new_y][new_x] != WALL and
            grid[new_y][new_x] != CAGE_WALL):
            self.x = new_x
            self.y = new_y
            
            # Use appropriate speed
            if can_sprint:
                self.move_delay = self.sprint_speed
                self.stamina = max(0, self.stamina - self.stamina_drain_rate)
            else:
                self.move_delay = self.move_speed
            
            return True
        return False
    
    def take_damage(self):
        """Take damage if not invincible"""
        if self.invincible_timer <= 0:
            self.health -= 1
            self.invincible_timer = 60  # 1 second of invincibility
            print(f"[DAMAGE] Health: {self.health}/{self.max_health}")
            return True
        return False
    
    def update(self):
        """Update player state"""
        if self.move_delay > 0:
            self.move_delay -= 1
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        
        # Regenerate stamina when not sprinting
        if not self.is_sprinting:
            self.stamina = min(self.max_stamina, self.stamina + self.stamina_regen_rate)
        
        self.is_sprinting = False  # Reset each frame
    
    def add_to_inventory(self, item):
        """Add item to first available slot"""
        for i in range(len(self.inventory)):
            if self.inventory[i] is None:
                self.inventory[i] = item
                print(f"[PICKUP] {item} added to slot {i + 1}")
                return True
        print("[INVENTORY] Full! Can't pick up item")
        return False
    
    def use_item(self, slot_index, world, enemies):
        """Use item from inventory slot"""
        if 0 <= slot_index < len(self.inventory):
            item = self.inventory[slot_index]
            if item:
                if item == "rock":
                    self.throw_rock(world, enemies)
                    self.inventory[slot_index] = None
                    return True
        return False
    
    def throw_rock(self, world, enemies):
        """Throw rock at nearest enemy in the same room"""
        # Find which room player is in
        player_room = None
        for room in world.rooms:
            if room.contains_point(self.x, self.y):
                player_room = room
                break
        
        if not player_room:
            print("[ROCK] Not in a room!")
            return
        
        # Find enemies in the same room
        targets = []
        for enemy in enemies:
            if not enemy.dead and player_room.contains_point(enemy.x, enemy.y):
                dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                targets.append((dist, enemy))
        
        if targets:
            # Hit closest enemy
            targets.sort()
            closest_enemy = targets[0][1]
            closest_enemy.dead = True
            print(f"[ROCK] Hit enemy! Enemy eliminated!")
        else:
            print("[ROCK] No enemies in this room!")


class WorldGenerator:
    """Generates procedural worlds with rooms and hallways"""
    
    def __init__(self):
        self.grid = [[WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.rooms = []
        self.exit_pos = None
        self.level = 1
    
    def generate_world(self, level):
        """Generate a new world"""
        self.level = level
        self.grid = [[WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.rooms = []
        
        print(f"\n{'='*60}")
        print(f"[LEVEL {level}] GENERATING DUNGEON")
        print(f"{'='*60}")
        
        # Generate rooms
        num_rooms = min(7 + level // 2, 12)  # More rooms in later levels
        attempts = 0
        max_attempts = 150
        
        use_clusters = random.choice([True, False])
        
        while len(self.rooms) < num_rooms and attempts < max_attempts:
            width = random.randint(5, 15)
            height = random.randint(5, 15)
            
            if use_clusters and len(self.rooms) > 0 and random.random() > 0.4:
                base_room = random.choice(self.rooms)
                offset_x = random.randint(-20, 20)
                offset_y = random.randint(-20, 20)
                x = base_room.center_x + offset_x
                y = base_room.center_y + offset_y
            else:
                x = random.randint(1, GRID_WIDTH - width - 1)
                y = random.randint(1, GRID_HEIGHT - height - 1)
            
            x = max(1, min(GRID_WIDTH - width - 1, x))
            y = max(1, min(GRID_HEIGHT - height - 1, y))
            
            new_room = Room(x, y, width, height)
            
            overlaps = False
            for room in self.rooms:
                padded_room = Room(room.x - 2, room.y - 2, room.width + 4, room.height + 4)
                if new_room.intersects(padded_room):
                    overlaps = True
                    break
            
            if not overlaps:
                self.carve_room(new_room)
                self.rooms.append(new_room)
            
            attempts += 1
        
        print(f"  Rooms: {len(self.rooms)}")
        
        # Connect rooms
        if len(self.rooms) > 1:
            self.connect_rooms()
        
        # Place exit
        self.place_exit()
        
        # VALIDATE CONNECTIVITY - make sure all rooms are reachable!
        spawn_pos = self.get_spawn_position()
        if not self.validate_all_rooms_reachable(spawn_pos):
            print("  [WARNING] Some rooms unreachable! Regenerating...")
            return self.generate_world(level)  # Regenerate if connectivity fails
        
        print("  [VALIDATED] All rooms reachable!")
        return spawn_pos
    
    def carve_room(self, room):
        """Carve out a room"""
        for y in range(room.y, room.y + room.height):
            for x in range(room.x, room.x + room.width):
                if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                    self.grid[y][x] = FLOOR
                    room.tiles.add((x, y))
    
    def connect_rooms(self):
        """Connect all rooms with hallways"""
        if len(self.rooms) < 2:
            return
        
        connected = [False] * len(self.rooms)
        connected[0] = True
        connections = 0
        
        for _ in range(len(self.rooms) - 1):
            min_dist = float('inf')
            best_pair = None
            
            for i, room1 in enumerate(self.rooms):
                if not connected[i]:
                    continue
                for j, room2 in enumerate(self.rooms):
                    if connected[j]:
                        continue
                    
                    dist = ((room1.center_x - room2.center_x) ** 2 + 
                           (room1.center_y - room2.center_y) ** 2) ** 0.5
                    
                    if dist < min_dist:
                        min_dist = dist
                        best_pair = (i, j)
            
            if best_pair:
                i, j = best_pair
                room1 = self.rooms[i]
                room2 = self.rooms[j]
                
                style = random.choice(['L-shaped', 'straight', 'curved'])
                
                if style == 'straight':
                    self.create_straight_hallway(room1, room2)
                elif style == 'curved':
                    self.create_curved_hallway(room1, room2)
                else:
                    self.create_L_hallway(room1.center_x, room1.center_y, 
                                         room2.center_x, room2.center_y)
                
                connected[j] = True
                connections += 1
        
        # Extra connections
        extra_connections = random.randint(1, 3)
        for _ in range(extra_connections):
            if len(self.rooms) > 2:
                room1 = random.choice(self.rooms)
                room2 = random.choice(self.rooms)
                
                if room1 != room2:
                    style = random.choice(['L-shaped', 'curved'])
                    if style == 'curved':
                        self.create_curved_hallway(room1, room2)
                    else:
                        self.create_L_hallway(room1.center_x, room1.center_y, 
                                             room2.center_x, room2.center_y)
                    connections += 1
        
        print(f"  Hallways: {connections}")
    
    def create_L_hallway(self, x1, y1, x2, y2):
        """L-shaped hallway"""
        if random.random() > 0.5:
            self.carve_horizontal_hallway(x1, x2, y1)
            self.carve_vertical_hallway(y1, y2, x2)
        else:
            self.carve_vertical_hallway(y1, y2, x1)
            self.carve_horizontal_hallway(x1, x2, y2)
    
    def create_straight_hallway(self, room1, room2):
        """Straight hallway"""
        x1, y1 = room1.center_x, room1.center_y
        x2, y2 = room2.center_x, room2.center_y
        
        mid_x = (x1 + x2) // 2
        mid_y = (y1 + y2) // 2
        
        self.carve_horizontal_hallway(x1, mid_x, y1)
        self.carve_vertical_hallway(y1, mid_y, mid_x)
        self.carve_horizontal_hallway(mid_x, x2, mid_y)
        self.carve_vertical_hallway(mid_y, y2, x2)
    
    def create_curved_hallway(self, room1, room2):
        """Curved hallway - NO DIAGONALS, only horizontal or vertical movement"""
        x, y = room1.center_x, room1.center_y
        target_x, target_y = room2.center_x, room2.center_y
        
        steps = 0
        max_steps = 200
        
        while (abs(x - target_x) > 2 or abs(y - target_y) > 2) and steps < max_steps:
            # Only move in ONE direction per step (no diagonals!)
            if random.random() > 0.5:
                # Try horizontal first
                if x != target_x:
                    dx = 1 if x < target_x else -1
                    x += dx
                elif y != target_y:
                    dy = 1 if y < target_y else -1
                    y += dy
            else:
                # Try vertical first
                if y != target_y:
                    dy = 1 if y < target_y else -1
                    y += dy
                elif x != target_x:
                    dx = 1 if x < target_x else -1
                    x += dx
            
            # Carve the hallway tile
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                if not self.is_in_any_room(x, y):
                    self.grid[y][x] = HALLWAY
            
            steps += 1
    
    def is_in_any_room(self, x, y):
        """Check if position is in a room"""
        for room in self.rooms:
            if room.contains_point(x, y):
                return True
        return False
    
    def carve_horizontal_hallway(self, x1, x2, y):
        """Horizontal hallway - always 2 tiles wide for better connectivity"""
        for x in range(min(x1, x2), max(x1, x2) + 1):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                if not self.is_in_any_room(x, y):
                    self.grid[y][x] = HALLWAY
                # Make it 2 tiles wide
                if y + 1 < GRID_HEIGHT and not self.is_in_any_room(x, y + 1):
                    self.grid[y + 1][x] = HALLWAY
    
    def carve_vertical_hallway(self, y1, y2, x):
        """Vertical hallway - always 2 tiles wide for better connectivity"""
        for y in range(min(y1, y2), max(y1, y2) + 1):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                if not self.is_in_any_room(x, y):
                    self.grid[y][x] = HALLWAY
                # Make it 2 tiles wide
                if x + 1 < GRID_WIDTH and not self.is_in_any_room(x + 1, y):
                    self.grid[y][x + 1] = HALLWAY
    
    def place_exit(self):
        """Place exit in a random room (not the first)"""
        if len(self.rooms) > 1:
            exit_room = random.choice(self.rooms[1:])
            self.exit_pos = exit_room.get_random_floor_pos()
            print(f"  Exit: {self.exit_pos}")
    
    def get_spawn_position(self):
        """Get spawn position"""
        if self.rooms:
            spawn_room = self.rooms[0]
            return spawn_room.get_random_floor_pos()
        return (GRID_WIDTH // 2, GRID_HEIGHT // 2)
    
    def validate_all_rooms_reachable(self, spawn_pos):
        """
        Use flood fill pathfinding to verify all rooms can be reached from spawn.
        Returns True if all rooms reachable, False otherwise.
        """
        if not self.rooms:
            return True
        
        # Flood fill from spawn position
        visited = set()
        queue = [spawn_pos]
        visited.add(spawn_pos)
        
        while queue:
            x, y = queue.pop(0)
            
            # Check all 4 directions
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                nx, ny = x + dx, y + dy
                
                # Check bounds
                if not (0 <= nx < GRID_WIDTH and 0 <= ny < GRID_HEIGHT):
                    continue
                
                # Skip if already visited
                if (nx, ny) in visited:
                    continue
                
                # Can only walk on FLOOR or HALLWAY (not CAGE_WALL)
                if self.grid[ny][nx] in [FLOOR, HALLWAY]:
                    visited.add((nx, ny))
                    queue.append((nx, ny))
        
        # Check if we visited at least one tile in every room
        for room in self.rooms:
            room_visited = False
            for x in range(room.x, room.x + room.width):
                for y in range(room.y, room.y + room.height):
                    if (x, y) in visited:
                        room_visited = True
                        break
                if room_visited:
                    break
            
            if not room_visited:
                print(f"    [FAIL] Room at ({room.x}, {room.y}) is unreachable!")
                return False
        
        return True


def generate_test_room(world):
    """Generate a test/dev room for testing features"""
    print("\n" + "="*60)
    print("[TEST MODE] GENERATING DEV TEST ROOM")
    print("="*60)
    
    # Create a big empty room
    world.grid = [[WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    world.rooms = []
    
    # Main test area - big open room
    test_room = Room(5, 5, 45, 20)
    world.rooms.append(test_room)
    
    # Carve main room
    for y in range(test_room.y, test_room.y + test_room.height):
        for x in range(test_room.x, test_room.x + test_room.width):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                world.grid[y][x] = FLOOR
                test_room.tiles.add((x, y))
    
    # Enemy cage in top right corner with special cage walls
    cage_room = Room(45, 2, 7, 7)
    world.rooms.append(cage_room)
    
    # Fill cage area with floor
    for y in range(cage_room.y + 1, cage_room.y + cage_room.height - 1):
        for x in range(cage_room.x + 1, cage_room.x + cage_room.width - 1):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                world.grid[y][x] = FLOOR
                cage_room.tiles.add((x, y))
    
    # Create cage walls (borders) with special cage wall type
    for y in range(cage_room.y, cage_room.y + cage_room.height):
        for x in range(cage_room.x, cage_room.x + cage_room.width):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                # Walls on the edges
                if (x == cage_room.x or x == cage_room.x + cage_room.width - 1 or
                    y == cage_room.y or y == cage_room.y + cage_room.height - 1):
                    world.grid[y][x] = CAGE_WALL
    
    # Saw blade test area - small separate area in bottom left
    saw_test_room = Room(7, 20, 6, 4)
    world.rooms.append(saw_test_room)
    for y in range(saw_test_room.y, saw_test_room.y + saw_test_room.height):
        for x in range(saw_test_room.x, saw_test_room.x + saw_test_room.width):
            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                world.grid[y][x] = FLOOR
                saw_test_room.tiles.add((x, y))
    
    # Exit
    world.exit_pos = (48, 23)
    
    print("  Test room created: 45x20")
    print("  Enemy cage: 7x7 (top right, special cage walls)")
    print("  Saw blade area: 6x4 (bottom left corner)")
    print("  Features: Coins, Chest, Stationary Enemy, Caged Enemy, Rocks, Saw Blade")
    
    return (10, 15)  # Player spawn position


def main():
    """Main game loop"""
    # Check for test mode
    test_mode = "--test" in sys.argv
    
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    title = "Die Together - DEV TEST ROOM" if test_mode else "Die Together - Roguelike Dungeon Crawler"
    pygame.display.set_caption(title)
    clock = pygame.time.Clock()
    
    # Fonts
    font = pygame.font.Font(None, 36)
    small_font = pygame.font.Font(None, 24)
    big_font = pygame.font.Font(None, 64)
    
    # Game state
    level = 1
    world = WorldGenerator()
    
    # Function to reset dev room items
    def reset_dev_room():
        nonlocal coins, chests, rocks, enemies, saw_blades
        
        # Clear all items
        coins.clear()
        chests.clear()
        rocks.clear()
        enemies.clear()
        saw_blades.clear()
        
        print("\n[DEV ROOM RESET] Items respawned!")
        
        # Coins in a line
        for i in range(10):
            coins.append(Coin(15 + i * 2, 10))
        
        # Chest
        chests.append(Chest(25, 15, 1))
        
        # Rocks
        for i in range(4):
            rocks.append(Rock(10 + i * 2, 20))
        
        # Stationary enemy
        stationary = Enemy(35, 15, 1, world.rooms[0])
        stationary.move_speed = 999999
        enemies.append(stationary)
        
        # Caged enemy
        if len(world.rooms) > 1:
            caged = Enemy(48, 5, 1, world.rooms[1])
            enemies.append(caged)
        
        # Saw blade
        if len(world.rooms) > 2:
            saw_blades.append(SawBlade(world.rooms[2], 'horizontal'))
    
    # Function to switch to dev mode
    def enter_dev_mode():
        nonlocal test_mode, level
        test_mode = True
        level = 1
        title = "Die Together - DEV TEST ROOM"
        pygame.display.set_caption(title)
        
        # Generate test room
        spawn_pos = generate_test_room(world)
        player.x, player.y = spawn_pos
        player.health = player.max_health
        player.score = 0
        player.stamina = player.max_stamina
        player.inventory = [None, None, None, None]
        
        print("\n[DEV MODE ACTIVATED] Press R to reset items, type 'exit' to leave")
        
        # Spawn test items
        reset_dev_room()
    
    # Function to exit dev mode and start normal game
    def exit_dev_mode():
        nonlocal test_mode, level, coins, chests, rocks, enemies, saw_blades
        test_mode = False
        level = 1
        title = "Die Together - Roguelike Dungeon Crawler"
        pygame.display.set_caption(title)
        
        # Generate normal world
        spawn_pos = world.generate_world(level)
        player.x, player.y = spawn_pos
        player.health = player.max_health
        player.score = 0
        player.stamina = player.max_stamina
        
        # Clear and spawn normal items
        coins.clear()
        chests.clear()
        rocks.clear()
        enemies.clear()
        saw_blades.clear()
        
        print("\n[NORMAL MODE] Press F3 to enter dev room")
        
        # Normal game spawning
        num_coins = 5 + level * 2
        for _ in range(num_coins):
            room = random.choice(world.rooms)
            pos = room.get_random_floor_pos()
            coins.append(Coin(pos[0], pos[1]))
        
        num_rocks = 2 + level
        for _ in range(num_rocks):
            room = random.choice(world.rooms)
            pos = room.get_random_floor_pos()
            rocks.append(Rock(pos[0], pos[1]))
        
        num_chests = min(1 + level // 3, 3)
        for _ in range(num_chests):
            room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
            pos = room.get_random_floor_pos()
            chests.append(Chest(pos[0], pos[1], level))
        
        num_enemies = min(level, 5)
        for _ in range(num_enemies):
            if len(world.rooms) > 1:
                room = random.choice(world.rooms[1:])
                pos = room.get_random_floor_pos()
                enemies.append(Enemy(pos[0], pos[1], level, room))
        
        num_saws = min(level // 2, 4)
        for _ in range(num_saws):
            if len(world.rooms) > 2:
                room = random.choice(world.rooms[1:])
                if room.width >= 8 and room.height >= 8:
                    direction = random.choice(['horizontal', 'vertical'])
                    saw_blades.append(SawBlade(room, direction))
    
    if test_mode:
        spawn_pos = generate_test_room(world)
    else:
        spawn_pos = world.generate_world(level)
    
    player = Player(spawn_pos[0], spawn_pos[1])
    
    # Collectibles
    coins = []
    chests = []
    rocks = []
    enemies = []
    saw_blades = []
    
    if test_mode:
        # TEST MODE - Specific test items
        print("\n[TEST MODE] Spawning test items...")
        
        # Coins in a line
        for i in range(10):
            coins.append(Coin(15 + i * 2, 10))
        print(f"  - {len(coins)} coins in a line")
        
        # Chest
        chests.append(Chest(25, 15, 1))
        print("  - 1 chest")
        
        # Rocks
        for i in range(4):
            rocks.append(Rock(10 + i * 2, 20))
        print("  - 4 rocks in a line")
        
        # Stationary enemy (no AI)
        stationary = Enemy(35, 15, 1, world.rooms[0])
        stationary.move_speed = 999999  # Effectively frozen
        enemies.append(stationary)
        print("  - 1 stationary enemy (frozen)")
        
        # Caged enemy (moves around but can't escape)
        if len(world.rooms) > 1:
            caged = Enemy(48, 5, 1, world.rooms[1])
            enemies.append(caged)
            print("  - 1 caged enemy (in corner room)")
        
        # Saw blade in separate test area
        if len(world.rooms) > 2:
            saw_blades.append(SawBlade(world.rooms[2], 'horizontal'))
            print("  - 1 saw blade (in separate safe area)")
        
        print("\n[TEST MODE] Press T to toggle features")
        print("[TEST MODE] Press ESC to exit test mode")
    else:
        # NORMAL MODE - Regular game
        # Spawn coins in rooms (more in later levels)
        num_coins = 5 + level * 2
        for _ in range(num_coins):
            room = random.choice(world.rooms)
            pos = room.get_random_floor_pos()
            coins.append(Coin(pos[0], pos[1]))
        
        # Spawn rocks (throwable weapons)
        num_rocks = 2 + level
        for _ in range(num_rocks):
            room = random.choice(world.rooms)
            pos = room.get_random_floor_pos()
            rocks.append(Rock(pos[0], pos[1]))
        
        # Spawn chests (1-2 per level)
        num_chests = min(1 + level // 3, 3)
        for _ in range(num_chests):
            room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
            pos = room.get_random_floor_pos()
            chests.append(Chest(pos[0], pos[1], level))
        
        # Enemies (more in later levels)
        num_enemies = min(level, 5)
        for _ in range(num_enemies):
            if len(world.rooms) > 1:
                room = random.choice(world.rooms[1:])
                pos = room.get_random_floor_pos()
                enemies.append(Enemy(pos[0], pos[1], level, room))
        
        # Saw blades (more in later levels)
        num_saws = min(level // 2, 4)
        for _ in range(num_saws):
            if len(world.rooms) > 2:
                room = random.choice(world.rooms[1:])
                if room.width >= 8 and room.height >= 8:
                    direction = random.choice(['horizontal', 'vertical'])
                    saw_blades.append(SawBlade(room, direction))
    
    if not test_mode:
        print(f"  Coins: {len(coins)}, Chests: {len(chests)}, Rocks: {len(rocks)}")
        print(f"  Enemies: {len(enemies)}, Saws: {len(saw_blades)}")
        print(f"\n[START] Level {level} - Reach the exit!")
    
    # Command line interface
    command_active = False
    command_text = ""
    command_history = []
    
    # Game loop
    running = True
    game_over = False
    level_complete = False
    transition_timer = 0
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if command_active:
                    # Command line is active - handle text input
                    if event.key == pygame.K_RETURN:
                        # Execute command
                        cmd = command_text.lower().strip()
                        print(f"\n[COMMAND] > {command_text}")
                        
                        if cmd == "dev1211":
                            if not test_mode:
                                enter_dev_mode()
                                game_over = False
                                level_complete = False
                            else:
                                print("[COMMAND] Already in dev mode!")
                        elif cmd == "exit" or cmd == "normal":
                            if test_mode:
                                exit_dev_mode()
                                game_over = False
                                level_complete = False
                            else:
                                print("[COMMAND] Already in normal mode!")
                        elif cmd == "help":
                            print("[COMMAND] Available commands:")
                            print("  dev1211 - Enter dev/test room")
                            print("  exit/normal - Return to normal game")
                            print("  help - Show this help")
                        else:
                            print(f"[COMMAND] Unknown command: {command_text}")
                        
                        command_text = ""
                        command_active = False
                    elif event.key == pygame.K_ESCAPE or event.key == pygame.K_BACKQUOTE:
                        # Close command line
                        command_text = ""
                        command_active = False
                    elif event.key == pygame.K_BACKSPACE:
                        # Delete character
                        command_text = command_text[:-1]
                    else:
                        # Add character to command
                        if event.unicode and len(command_text) < 20:
                            command_text += event.unicode
                elif event.key == pygame.K_BACKQUOTE:
                    # Open command line with backtick key
                    command_active = True
                    command_text = ""
                elif event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_1:
                    player.use_item(0, world, enemies)
                elif event.key == pygame.K_2:
                    player.use_item(1, world, enemies)
                elif event.key == pygame.K_3:
                    player.use_item(2, world, enemies)
                elif event.key == pygame.K_4:
                    player.use_item(3, world, enemies)
                elif event.key == pygame.K_r:
                    if test_mode and not game_over:
                        # Reset dev room items
                        reset_dev_room()
                        player.health = player.max_health
                        player.inventory = [None, None, None, None]
                    elif game_over:
                        # Restart game after game over
                        # Exit dev mode if we were in it
                        test_mode = False
                        pygame.display.set_caption("Die Together - Roguelike Dungeon Crawler")
                        
                        level = 1
                        world = WorldGenerator()
                        spawn_pos = world.generate_world(level)
                        player = Player(spawn_pos[0], spawn_pos[1])
                        coins = []
                        chests = []
                        rocks = []
                        enemies = []
                        saw_blades = []
                        
                        # Regenerate level
                        num_coins = 5 + level * 2
                        for _ in range(num_coins):
                            room = random.choice(world.rooms)
                            pos = room.get_random_floor_pos()
                            coins.append(Coin(pos[0], pos[1]))
                        
                        num_rocks = 2 + level
                        for _ in range(num_rocks):
                            room = random.choice(world.rooms)
                            pos = room.get_random_floor_pos()
                            rocks.append(Rock(pos[0], pos[1]))
                        
                        num_chests = min(1 + level // 3, 3)
                        for _ in range(num_chests):
                            room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
                            pos = room.get_random_floor_pos()
                            chests.append(Chest(pos[0], pos[1], level))
                        
                        num_enemies = min(level, 5)
                        for _ in range(num_enemies):
                            if len(world.rooms) > 1:
                                room = random.choice(world.rooms[1:])
                                pos = room.get_random_floor_pos()
                                enemies.append(Enemy(pos[0], pos[1], level, room))
                        
                        num_saws = min(level // 2, 4)
                        for _ in range(num_saws):
                            if len(world.rooms) > 2:
                                room = random.choice(world.rooms[1:])
                                if room.width >= 8 and room.height >= 8:
                                    direction = random.choice(['horizontal', 'vertical'])
                                    saw_blades.append(SawBlade(room, direction))
                        
                        game_over = False
                        print(f"\n[RESTART] Game restarted in normal mode!")
        
        if not game_over and transition_timer == 0 and not command_active:
            # Update player
            player.update()
            
            # Player movement
            keys = pygame.key.get_pressed()
            is_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                player.move(0, -1, world.grid, is_sprint)
            elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                player.move(0, 1, world.grid, is_sprint)
            elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
                player.move(-1, 0, world.grid, is_sprint)
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                player.move(1, 0, world.grid, is_sprint)
            
            # Collect coins
            for coin in coins:
                if not coin.collected and player.x == coin.x and player.y == coin.y:
                    coin.collected = True
                    player.score += coin.value
                    print(f"[COIN] +{coin.value} | Score: {player.score}")
            
            # Collect chests
            for chest in chests:
                if not chest.collected and player.x == chest.x and player.y == chest.y:
                    chest.collected = True
                    player.score += chest.value
                    print(f"[CHEST] +{chest.value}! | Score: {player.score}")
            
            # Collect rocks
            for rock in rocks:
                if not rock.collected and player.x == rock.x and player.y == rock.y:
                    if player.add_to_inventory("rock"):
                        rock.collected = True
            
            # Update enemies
            for enemy in enemies:
                enemy.update(world.grid, player.x, player.y)
                
                # Check collision with player
                if not enemy.dead and player.x == enemy.x and player.y == enemy.y:
                    if player.take_damage():
                        if player.health <= 0:
                            game_over = True
                            print(f"\n[GAME OVER] You died! Final Score: {player.score}")
            
            # Update saw blades
            for saw in saw_blades:
                saw.update()
                
                # Check collision with player
                if player.x == saw.x and player.y == saw.y:
                    if player.take_damage():
                        if player.health <= 0:
                            game_over = True
                            print(f"\n[GAME OVER] Sliced by saw! Final Score: {player.score}")
            
            # Check if reached exit
            if world.exit_pos and player.x == world.exit_pos[0] and player.y == world.exit_pos[1]:
                level_complete = True
                transition_timer = 60
                level += 1
                print(f"\n[LEVEL COMPLETE] Advancing to level {level}!")
        
        # Handle level transition
        if transition_timer > 0:
            transition_timer -= 1
            if transition_timer == 0 and level_complete:
                # Generate new level
                spawn_pos = world.generate_world(level)
                player.x, player.y = spawn_pos
                player.health = min(player.health + 1, player.max_health)  # Heal 1 HP
                
                # Regenerate everything
                coins = []
                chests = []
                rocks = []
                enemies = []
                saw_blades = []
                
                num_coins = 5 + level * 2
                for _ in range(num_coins):
                    room = random.choice(world.rooms)
                    pos = room.get_random_floor_pos()
                    coins.append(Coin(pos[0], pos[1]))
                
                num_rocks = 2 + level
                for _ in range(num_rocks):
                    room = random.choice(world.rooms)
                    pos = room.get_random_floor_pos()
                    rocks.append(Rock(pos[0], pos[1]))
                
                num_chests = min(1 + level // 3, 3)
                for _ in range(num_chests):
                    room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
                    pos = room.get_random_floor_pos()
                    chests.append(Chest(pos[0], pos[1], level))
                
                num_enemies = min(level, 5)
                for _ in range(num_enemies):
                    if len(world.rooms) > 1:
                        room = random.choice(world.rooms[1:])
                        pos = room.get_random_floor_pos()
                        enemies.append(Enemy(pos[0], pos[1], level, room))
                
                num_saws = min(level // 2, 4)
                for _ in range(num_saws):
                    if len(world.rooms) > 2:
                        room = random.choice(world.rooms[1:])
                        if room.width >= 8 and room.height >= 8:
                            direction = random.choice(['horizontal', 'vertical'])
                            saw_blades.append(SawBlade(room, direction))
                
                print(f"  Coins: {len(coins)}, Chests: {len(chests)}, Rocks: {len(rocks)}")
                print(f"  Enemies: {len(enemies)}, Saws: {len(saw_blades)}")
                print(f"[START] Level {level} - Reach the exit!")
                level_complete = False
        
        # Draw
        screen.fill(BLACK)
        
        # Draw grid (offset by top UI space)
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE + UI_TOP_RESERVE, GRID_SIZE, GRID_SIZE)
                
                tile_type = world.grid[y][x]
                
                if tile_type == WALL:
                    pygame.draw.rect(screen, DARK_GRAY, rect)
                    pygame.draw.rect(screen, GRAY, rect, 1)
                elif tile_type == CAGE_WALL:
                    # Cage walls - orange with darker border
                    pygame.draw.rect(screen, ORANGE, rect)
                    pygame.draw.rect(screen, DARK_RED, rect, 2)
                elif tile_type == FLOOR:
                    pygame.draw.rect(screen, WHITE, rect)
                    pygame.draw.rect(screen, (220, 220, 220), rect, 1)
                elif tile_type == HALLWAY:
                    pygame.draw.rect(screen, (200, 200, 200), rect)
                    pygame.draw.rect(screen, (180, 180, 180), rect, 1)
        
        # Draw coins
        for coin in coins:
            if not coin.collected:
                rect = pygame.Rect(
                    coin.x * GRID_SIZE + 6,
                    coin.y * GRID_SIZE + 6 + UI_TOP_RESERVE,
                    GRID_SIZE - 12,
                    GRID_SIZE - 12
                )
                pygame.draw.circle(screen, GOLD, rect.center, 5)
        
        # Draw chests
        for chest in chests:
            if not chest.collected:
                rect = pygame.Rect(
                    chest.x * GRID_SIZE + 4,
                    chest.y * GRID_SIZE + 4 + UI_TOP_RESERVE,
                    GRID_SIZE - 8,
                    GRID_SIZE - 8
                )
                pygame.draw.rect(screen, ORANGE, rect)
                pygame.draw.rect(screen, GOLD, rect, 2)
        
        # Draw rocks
        for rock in rocks:
            if not rock.collected:
                rect = pygame.Rect(
                    rock.x * GRID_SIZE + 6,
                    rock.y * GRID_SIZE + 6 + UI_TOP_RESERVE,
                    GRID_SIZE - 12,
                    GRID_SIZE - 12
                )
                pygame.draw.rect(screen, GRAY, rect)
                pygame.draw.rect(screen, WHITE, rect, 1)
        
        # Draw exit
        if world.exit_pos:
            exit_rect = pygame.Rect(
                world.exit_pos[0] * GRID_SIZE + 2,
                world.exit_pos[1] * GRID_SIZE + 2 + UI_TOP_RESERVE,
                GRID_SIZE - 4,
                GRID_SIZE - 4
            )
            pulse = abs(math.sin(pygame.time.get_ticks() / 300)) * 0.4 + 0.6
            color = (int(0 * pulse), int(255 * pulse), int(0 * pulse))
            pygame.draw.rect(screen, color, exit_rect)
            pygame.draw.rect(screen, CYAN, exit_rect, 2)
        
        # Draw saw blades
        for saw in saw_blades:
            center = (saw.x * GRID_SIZE + GRID_SIZE // 2, 
                     saw.y * GRID_SIZE + GRID_SIZE // 2 + UI_TOP_RESERVE)
            rotation = pygame.time.get_ticks() / 50
            
            # Draw spinning blade
            pygame.draw.circle(screen, DARK_RED, center, GRID_SIZE // 2 - 2)
            for i in range(4):
                angle = math.radians(rotation + i * 90)
                end_x = center[0] + math.cos(angle) * (GRID_SIZE // 2)
                end_y = center[1] + math.sin(angle) * (GRID_SIZE // 2)
                pygame.draw.line(screen, RED, center, (end_x, end_y), 3)
        
        # Draw enemies
        for enemy in enemies:
            if not enemy.dead:
                rect = pygame.Rect(
                    enemy.x * GRID_SIZE + 4,
                    enemy.y * GRID_SIZE + 4 + UI_TOP_RESERVE,
                    GRID_SIZE - 8,
                    GRID_SIZE - 8
                )
                pygame.draw.circle(screen, RED, rect.center, GRID_SIZE // 3)
                pygame.draw.circle(screen, DARK_RED, rect.center, GRID_SIZE // 3, 2)
        
        # Draw player (flashing if invincible)
        if player.invincible_timer == 0 or (player.invincible_timer // 5) % 2 == 0:
            player_rect = pygame.Rect(
                player.x * GRID_SIZE + 3,
                player.y * GRID_SIZE + 3 + UI_TOP_RESERVE,
                GRID_SIZE - 6,
                GRID_SIZE - 6
            )
            pygame.draw.circle(screen, player.color, player_rect.center, GRID_SIZE // 3)
            pygame.draw.circle(screen, WHITE, player_rect.center, GRID_SIZE // 3, 2)
        
        # UI
        if test_mode:
            level_text = font.render("TEST MODE", True, ORANGE)
            # Add reset hint in test mode
            reset_hint = small_font.render("Press R to reset items", True, ORANGE)
            screen.blit(reset_hint, (15, 50))
        else:
            level_text = font.render(f"Level {level}", True, YELLOW)
        screen.blit(level_text, (15, 15))
        
        score_text = small_font.render(f"Score: {player.score}", True, GOLD)
        score_y = 80 if test_mode else 55
        screen.blit(score_text, (15, score_y))
        
        # Health hearts
        heart_y = 125 if test_mode else 100
        for i in range(player.max_health):
            heart_x = 15 + i * 30
            if i < player.health:
                pygame.draw.circle(screen, RED, (heart_x, heart_y), 8)
            else:
                pygame.draw.circle(screen, DARK_GRAY, (heart_x, heart_y), 8)
        
        info_text = small_font.render(f"Enemies: {len([e for e in enemies if not e.dead])}", True, WHITE)
        info_y = 145 if test_mode else 120
        screen.blit(info_text, (15, info_y))
        
        # Inventory UI - Bottom left
        inv_slot_size = 40
        inv_x = 15
        inv_y = WINDOW_HEIGHT - inv_slot_size - 30
        
        inv_label = small_font.render("Inventory", True, WHITE)
        screen.blit(inv_label, (inv_x, inv_y - 25))
        
        for i in range(4):
            slot_x = inv_x + i * (inv_slot_size + 10)
            
            # Slot background
            pygame.draw.rect(screen, DARK_GRAY, (slot_x, inv_y, inv_slot_size, inv_slot_size))
            pygame.draw.rect(screen, WHITE, (slot_x, inv_y, inv_slot_size, inv_slot_size), 2)
            
            # Item in slot
            if player.inventory[i]:
                if player.inventory[i] == "rock":
                    # Draw rock icon
                    rock_rect = pygame.Rect(slot_x + 8, inv_y + 8, inv_slot_size - 16, inv_slot_size - 16)
                    pygame.draw.rect(screen, GRAY, rock_rect)
                    pygame.draw.rect(screen, WHITE, rock_rect, 1)
            
            # Slot number
            num_text = small_font.render(str(i + 1), True, YELLOW)
            screen.blit(num_text, (slot_x + 5, inv_y + inv_slot_size + 3))
        
        # Stamina bar - To the right of inventory
        stamina_bar_width = 200
        stamina_bar_height = 30
        stamina_x = inv_x + (inv_slot_size + 10) * 4 + 30  # Right of the 4 slots with spacing
        stamina_y = inv_y + 5  # Align vertically with inventory
        
        # Background
        pygame.draw.rect(screen, DARK_GRAY, (stamina_x, stamina_y, stamina_bar_width, stamina_bar_height))
        
        # Current stamina
        stamina_fill = int((player.stamina / player.max_stamina) * stamina_bar_width)
        stamina_color = CYAN if player.stamina > 45 else RED
        pygame.draw.rect(screen, stamina_color, (stamina_x, stamina_y, stamina_fill, stamina_bar_height))
        
        # Border
        pygame.draw.rect(screen, WHITE, (stamina_x, stamina_y, stamina_bar_width, stamina_bar_height), 2)
        
        stamina_text = small_font.render("Sprint (SHIFT)", True, WHITE)
        screen.blit(stamina_text, (stamina_x, stamina_y - 25))
        
        # Command line interface - Top right
        cmd_width = 250
        cmd_height = 35
        cmd_x = WINDOW_WIDTH - cmd_width - 15
        cmd_y = 15
        
        if command_active:
            # Active command box (bright)
            pygame.draw.rect(screen, (50, 50, 50), (cmd_x, cmd_y, cmd_width, cmd_height))
            pygame.draw.rect(screen, YELLOW, (cmd_x, cmd_y, cmd_width, cmd_height), 3)
            
            # Command prompt and text
            prompt = f"> {command_text}_"
            cmd_text = small_font.render(prompt, True, WHITE)
            screen.blit(cmd_text, (cmd_x + 10, cmd_y + 8))
        else:
            # Inactive command box (subtle)
            pygame.draw.rect(screen, (30, 30, 30, 128), (cmd_x, cmd_y, cmd_width, cmd_height))
            pygame.draw.rect(screen, GRAY, (cmd_x, cmd_y, cmd_width, cmd_height), 2)
            
            # Hint text
            hint_text = small_font.render("Press ` for commands", True, GRAY)
            screen.blit(hint_text, (cmd_x + 10, cmd_y + 8))
        
        # Game over screen
        if game_over:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (0, 0, 0, 200), (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            screen.blit(overlay, (0, 0))
            
            game_over_text = big_font.render("GAME OVER", True, RED)
            text_rect = game_over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 50))
            screen.blit(game_over_text, text_rect)
            
            score_text = font.render(f"Final Score: {player.score}", True, GOLD)
            score_rect = score_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 10))
            screen.blit(score_text, score_rect)
            
            restart_text = small_font.render("Press R to Restart", True, WHITE)
            restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 60))
            screen.blit(restart_text, restart_rect)
        
        # Level complete transition
        if transition_timer > 0:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            alpha = int((60 - transition_timer) / 60 * 200)
            pygame.draw.rect(overlay, (255, 255, 255, alpha), (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            screen.blit(overlay, (0, 0))
            
            if transition_timer > 30:
                complete_text = big_font.render("LEVEL COMPLETE!", True, GREEN)
                text_rect = complete_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
                screen.blit(complete_text, text_rect)
        
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()
    print(f"\n[EXIT] Final Score: {player.score} | Level Reached: {level}")


if __name__ == "__main__":
    main()

