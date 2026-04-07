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


# Image Loader - loads pixel art with fallback to shapes
class ImageLoader:
    """Handles loading and managing sprite images"""
    def __init__(self):
        self.images = {}
        self.animations = {}  # Store animated sprite frames
        self.load_all_images()
    
    def load_image(self, name, filename, size=(GRID_SIZE, GRID_SIZE)):
        """Try to load an image, return None if not found"""
        try:
            img = pygame.image.load(f'assets/{filename}')
            # Scale to grid size and keep pixel art crisp
            img = pygame.transform.scale(img, size)
            self.images[name] = img
            print(f"[LOADED] {name} sprite from assets/{filename}")
            return img
        except:
            self.images[name] = None
            return None
    
    def load_sprite_sheet(self, name, filename, frame_count, target_size=(GRID_SIZE, GRID_SIZE)):
        """Load a sprite sheet and split it into frames"""
        try:
            sheet = pygame.image.load(f'assets/{filename}')
            sheet_width = sheet.get_width()
            sheet_height = sheet.get_height()
            frame_width = sheet_width // frame_count
            
            frames = []
            for i in range(frame_count):
                # Extract each frame
                frame_rect = pygame.Rect(i * frame_width, 0, frame_width, sheet_height)
                frame = sheet.subsurface(frame_rect).copy()
                # Scale to target size
                frame = pygame.transform.scale(frame, target_size)
                frames.append(frame)
            
            self.animations[name] = frames
            print(f"[LOADED] {name} animation ({frame_count} frames) from assets/{filename}")
            return frames
        except:
            self.animations[name] = None
            return None
    
    def load_all_images(self):
        """Load all game sprites"""
        # Try to load item sprites (with animation support)
        self.load_sprite_sheet('coin', 'coin.png', 8, (GRID_SIZE - 6, GRID_SIZE - 6))
        self.load_image('chest', 'chest.png', (GRID_SIZE - 8, GRID_SIZE - 8))
        self.load_image('rock', 'rock.png', (GRID_SIZE - 12, GRID_SIZE - 12))
        self.load_image('player', 'player.png', (GRID_SIZE - 4, GRID_SIZE - 4))
        self.load_image('enemy', 'enemy.png', (GRID_SIZE - 4, GRID_SIZE - 4))
        self.load_image('exit', 'exit.png', (GRID_SIZE - 4, GRID_SIZE - 4))
    
    def get(self, name):
        """Get an image (returns None if not loaded)"""
        return self.images.get(name, None)
    
    def get_animation_frame(self, name, frame_index):
        """Get a specific frame from an animation"""
        frames = self.animations.get(name, None)
        if frames:
            return frames[frame_index % len(frames)]
        return None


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
    """Treasure chest with rarity system"""
    def __init__(self, x, y, level):
        self.x = x
        self.y = y
        self.collected = False
        
        # Rarity-based value system
        # Roll for rarity tier
        roll = random.random() * 100
        
        if roll < 10:  # 10% - Legendary
            self.value = 200
            self.rarity = "LEGENDARY"
            self.color = (255, 165, 0)  # Orange
        elif roll < 25:  # 15% - Epic
            self.value = 100
            self.rarity = "EPIC"
            self.color = (186, 85, 211)  # Purple
        elif roll < 50:  # 25% - Rare
            self.value = 50
            self.rarity = "RARE"
            self.color = (0, 191, 255)  # Blue
        else:  # 50% - Common
            self.value = 25
            self.rarity = "COMMON"
            self.color = (192, 192, 192)  # Silver


class Rock:
    """Throwable rock item"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False


class FlyingRock:
    """Animated projectile rock"""
    def __init__(self, start_x, start_y, target_x, target_y):
        self.x = start_x
        self.y = start_y
        self.target_x = target_x
        self.target_y = target_y
        self.speed = 0.5  # Tiles per frame (fast!)
        
        # Calculate direction
        dx = target_x - start_x
        dy = target_y - start_y
        dist = math.sqrt(dx**2 + dy**2)
        
        if dist > 0:
            self.vx = (dx / dist) * self.speed
            self.vy = (dy / dist) * self.speed
        else:
            self.vx = 0
            self.vy = 0
        
        self.active = True
    
    def update(self):
        """Move the rock toward target"""
        if not self.active:
            return
        
        # Move toward target
        self.x += self.vx
        self.y += self.vy
        
        # Check if reached target (within 0.5 tiles)
        dist_to_target = math.sqrt((self.target_x - self.x)**2 + (self.target_y - self.y)**2)
        if dist_to_target < 0.5:
            self.active = False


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
        self.facing = 'right'  # Direction enemy is facing
    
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
            self.facing = 'right' if dx > 0 else 'left'
        elif dy != 0 and self.can_move(self.x, self.y + dy, grid):
            self.y += dy
            self.facing = 'down' if dy > 0 else 'up'
    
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
            # Update facing based on patrol direction
            if self.patrol_dir[0] > 0:
                self.facing = 'right'
            elif self.patrol_dir[0] < 0:
                self.facing = 'left'
            elif self.patrol_dir[1] > 0:
                self.facing = 'down'
            elif self.patrol_dir[1] < 0:
                self.facing = 'up'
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
        self.coins = 0  # Currency for shop
        self.invincible_timer = 0  # Invincibility frames after hit
        self.inventory = [None, None, None, None]  # 4 inventory slots
        self.selected_slot = 0
        self.facing = 'right'  # Direction player is facing: 'left', 'right', 'up', 'down'
    
    def move(self, dx, dy, grid, is_sprint_pressed, debug_mode=False):
        """Try to move in a direction"""
        if self.move_delay > 0:
            return False
        
        # Update facing direction
        if dx > 0:
            self.facing = 'right'
        elif dx < 0:
            self.facing = 'left'
        elif dy > 0:
            self.facing = 'down'
        elif dy < 0:
            self.facing = 'up'
        
        # Check if we can sprint (need at least 5 stamina)
        can_sprint = is_sprint_pressed and self.stamina > 5
        self.is_sprinting = can_sprint
        
        new_x = self.x + dx
        new_y = self.y + dy
        
        # Debug mode = no-clip
        if debug_mode:
            if 0 <= new_x < GRID_WIDTH and 0 <= new_y < GRID_HEIGHT:
                self.x = new_x
                self.y = new_y
                self.move_delay = self.sprint_speed  # Fast movement in debug
        elif (0 <= new_x < GRID_WIDTH and 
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
    
    def take_damage(self, debug_mode=False):
        """Take damage if not invincible"""
        if debug_mode:
            return False  # No damage in debug mode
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
    
    def use_item(self, slot_index, world, enemies, flying_rocks):
        """Use item from inventory slot"""
        if 0 <= slot_index < len(self.inventory):
            item = self.inventory[slot_index]
            if item:
                if item == "rock":
                    self.throw_rock(world, enemies, flying_rocks)
                    self.inventory[slot_index] = None
                    return True
        return False
    
    def throw_rock(self, world, enemies, flying_rocks):
        """Throw rock at nearest enemy in the same room"""
        # Find which room player is in
        player_room = None
        for room in world.rooms:
            if room.contains_point(self.x, self.y):
                player_room = room
                break
        
        if not player_room:
            print("[ROCK] Not in a room!")
            return None
        
        # Find enemies in the same room
        targets = []
        for enemy in enemies:
            if not enemy.dead and player_room.contains_point(enemy.x, enemy.y):
                dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                targets.append((dist, enemy))
        
        if targets:
            # Target closest enemy
            targets.sort()
            closest_enemy = targets[0][1]
            
            # Create flying rock projectile
            rock = FlyingRock(self.x, self.y, closest_enemy.x, closest_enemy.y)
            flying_rocks.append(rock)
            print(f"[ROCK] Thrown at enemy!")
            return closest_enemy
        else:
            print("[ROCK] No enemies in this room!")
            return None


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
    
    # Load images
    images = ImageLoader()
    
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
        player.stamina = player.max_stamina
        player.inventory = [None, None, None, None]
        
        print("\n[DEV MODE ACTIVATED] Press R to reset items, Press F3 to exit")
        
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
            pos = get_unique_spawn_pos(room)
            coins.append(Coin(pos[0], pos[1]))
        
        num_rocks = 2 + level
        for _ in range(num_rocks):
            room = random.choice(world.rooms)
            pos = get_unique_spawn_pos(room)
            rocks.append(Rock(pos[0], pos[1]))
        
        num_chests = min(1 + level // 3, 3)
        for _ in range(num_chests):
            room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
            pos = get_unique_spawn_pos(room)
            chests.append(Chest(pos[0], pos[1], level))
        
        num_enemies = min(level, 5)
        for _ in range(num_enemies):
            if len(world.rooms) > 1:
                room = random.choice(world.rooms[1:])
                pos = get_unique_spawn_pos(room)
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
    flying_rocks = []  # Animated projectiles
    
    # Helper function to get a unique spawn position
    def get_unique_spawn_pos(room, max_attempts=50):
        """Get a floor position that doesn't overlap with existing items"""
        for _ in range(max_attempts):
            pos = room.get_random_floor_pos()
            # Check if position is already occupied
            occupied = False
            
            # Check coins
            for coin in coins:
                if coin.x == pos[0] and coin.y == pos[1]:
                    occupied = True
                    break
            # Check rocks
            if not occupied:
                for rock in rocks:
                    if rock.x == pos[0] and rock.y == pos[1]:
                        occupied = True
                        break
            # Check chests
            if not occupied:
                for chest in chests:
                    if chest.x == pos[0] and chest.y == pos[1]:
                        occupied = True
                        break
            # Check enemies
            if not occupied:
                for enemy in enemies:
                    if int(enemy.x) == pos[0] and int(enemy.y) == pos[1]:
                        occupied = True
                        break
            
            if not occupied:
                return pos
        
        # If we can't find a unique spot, return anyway (fallback)
        return room.get_random_floor_pos()
    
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
            pos = get_unique_spawn_pos(room)
            coins.append(Coin(pos[0], pos[1]))
        
        # Spawn rocks (throwable weapons)
        num_rocks = 2 + level
        for _ in range(num_rocks):
            room = random.choice(world.rooms)
            pos = get_unique_spawn_pos(room)
            rocks.append(Rock(pos[0], pos[1]))
        
        # Spawn chests (RARE - chance-based)
        # Base 30% chance, +5% per level (capped at 70%)
        chest_chance = min(30 + (level * 5), 70)
        if random.random() * 100 < chest_chance:
            # Spawn 1 chest (maybe 2 at high levels)
            num_chests = 1 if level < 8 else (2 if random.random() < 0.3 else 1)
            for _ in range(num_chests):
                room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
                pos = get_unique_spawn_pos(room)
                chests.append(Chest(pos[0], pos[1], level))
        
        # Enemies (more in later levels)
        num_enemies = min(level, 5)
        for _ in range(num_enemies):
            if len(world.rooms) > 1:
                room = random.choice(world.rooms[1:])
                pos = get_unique_spawn_pos(room)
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
    
    # Game loop
    running = True
    game_over = False
    level_complete = False
    transition_timer = 0
    shop_active = False
    shop_row = 0  # Selected row (0-2)
    shop_col = 0  # Selected column (0-1)
    debug_mode = False  # P key toggles no-clip + invincibility
    
    # Shop items: 2 columns, 3 rows (name, price, description)
    shop_items = [
        # Left column (col 0)
        [
            ("Health Potion", 50, "Restore 1 heart"),
            ("Max Health Up", 150, "Add 1 max heart"),
            ("Stamina Boost", 100, "+50 max stamina")
        ],
        # Right column (col 1)
        [
            ("Rock Pack (3x)", 30, "3 throwable rocks"),
            ("Speed Boost", 120, "Permanent +20% speed"),
            ("Continue", 0, "Next level")
        ]
    ]
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if shop_active:
                    # Shop controls (W/S for up/down, A/D for left/right)
                    if event.key == pygame.K_w:
                        shop_row = (shop_row - 1) % len(shop_items[shop_col])
                    elif event.key == pygame.K_s:
                        shop_row = (shop_row + 1) % len(shop_items[shop_col])
                    elif event.key == pygame.K_a:
                        shop_col = (shop_col - 1) % len(shop_items)
                        shop_row = min(shop_row, len(shop_items[shop_col]) - 1)  # Adjust row if needed
                    elif event.key == pygame.K_d:
                        shop_col = (shop_col + 1) % len(shop_items)
                        shop_row = min(shop_row, len(shop_items[shop_col]) - 1)  # Adjust row if needed
                    elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        # Try to buy selected item
                        item_name, item_price, item_desc = shop_items[shop_col][shop_row]
                        
                        if item_name == "Continue":
                            # Exit shop and start next level
                            shop_active = False
                            transition_timer = 60
                            print(f"[SHOP] Continuing to level {level}...")
                        elif player.coins >= item_price:
                            player.coins -= item_price
                            
                            if item_name == "Health Potion":
                                if player.health < player.max_health:
                                    player.health += 1
                                    print(f"[SHOP] Bought {item_name}! Health: {player.health}/{player.max_health}")
                                else:
                                    player.coins += item_price  # Refund
                                    print(f"[SHOP] Already at max health!")
                            elif item_name == "Rock Pack (3x)":
                                added = 0
                                for _ in range(3):
                                    if player.add_to_inventory("rock"):
                                        added += 1
                                if added > 0:
                                    print(f"[SHOP] Bought {item_name}! Added {added} rocks")
                                else:
                                    player.coins += item_price  # Refund
                                    print(f"[SHOP] Inventory full!")
                            elif item_name == "Max Health Up":
                                player.max_health += 1
                                player.health = player.max_health
                                print(f"[SHOP] Bought {item_name}! Max health: {player.max_health}")
                            elif item_name == "Stamina Boost":
                                player.max_stamina += 50
                                player.stamina = player.max_stamina
                                print(f"[SHOP] Bought {item_name}! Max stamina: {player.max_stamina}")
                            elif item_name == "Speed Boost":
                                player.move_speed = max(1, player.move_speed - 1)
                                player.sprint_speed = max(1, player.sprint_speed - 1)
                                print(f"[SHOP] Bought {item_name}! You're faster now!")
                        else:
                            print(f"[SHOP] Not enough coins! Need {item_price}, have {player.coins}")
                elif event.key == pygame.K_F3:
                    # Toggle dev mode with F3 key
                    if not test_mode:
                        enter_dev_mode()
                        game_over = False
                        level_complete = False
                    else:
                        exit_dev_mode()
                        game_over = False
                        level_complete = False
                elif event.key == pygame.K_p:
                    # Toggle debug mode (no-clip + invincibility)
                    debug_mode = not debug_mode
                    if debug_mode:
                        print("\n[DEBUG MODE ENABLED] No-clip + Invincibility ON")
                    else:
                        print("\n[DEBUG MODE DISABLED] Normal mode")
                elif event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_1:
                    player.use_item(0, world, enemies, flying_rocks)
                elif event.key == pygame.K_2:
                    player.use_item(1, world, enemies, flying_rocks)
                elif event.key == pygame.K_3:
                    player.use_item(2, world, enemies, flying_rocks)
                elif event.key == pygame.K_4:
                    player.use_item(3, world, enemies, flying_rocks)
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
                        flying_rocks = []
                        
                        # Regenerate level
                        num_coins = 5 + level * 2
                        for _ in range(num_coins):
                            room = random.choice(world.rooms)
                            pos = get_unique_spawn_pos(room)
                            coins.append(Coin(pos[0], pos[1]))
                        
                        num_rocks = 2 + level
                        for _ in range(num_rocks):
                            room = random.choice(world.rooms)
                            pos = get_unique_spawn_pos(room)
                            rocks.append(Rock(pos[0], pos[1]))
                        
                        num_chests = min(1 + level // 3, 3)
                        for _ in range(num_chests):
                            room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
                            pos = get_unique_spawn_pos(room)
                            chests.append(Chest(pos[0], pos[1], level))
                        
                        num_enemies = min(level, 5)
                        for _ in range(num_enemies):
                            if len(world.rooms) > 1:
                                room = random.choice(world.rooms[1:])
                                pos = get_unique_spawn_pos(room)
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
        
        if not game_over and transition_timer == 0 and not shop_active:
            # Update player
            player.update()
            
            # Player movement
            keys = pygame.key.get_pressed()
            is_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                player.move(0, -1, world.grid, is_sprint, debug_mode)
            elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                player.move(0, 1, world.grid, is_sprint, debug_mode)
            elif keys[pygame.K_a] or keys[pygame.K_LEFT]:
                player.move(-1, 0, world.grid, is_sprint, debug_mode)
            elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                player.move(1, 0, world.grid, is_sprint, debug_mode)
            
            # Collect coins
            for coin in coins:
                if not coin.collected and player.x == coin.x and player.y == coin.y:
                    coin.collected = True
                    player.coins += coin.value
                    print(f"[COIN] +{coin.value} | Coins: {player.coins}")
            
            # Collect chests
            for chest in chests:
                if not chest.collected and player.x == chest.x and player.y == chest.y:
                    chest.collected = True
                    player.coins += chest.value
                    print(f"[CHEST] {chest.rarity} - +{chest.value} coins! | Total: {player.coins}")
            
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
                    if player.take_damage(debug_mode):
                        if player.health <= 0:
                            game_over = True
                            print(f"\n[GAME OVER] You died! Total Coins: {player.coins}")
            
            # Update saw blades
            for saw in saw_blades:
                saw.update()
                
                # Check collision with player
                if player.x == saw.x and player.y == saw.y:
                    if player.take_damage(debug_mode):
                        if player.health <= 0:
                            game_over = True
                            print(f"\n[GAME OVER] Sliced by saw! Total Coins: {player.coins}")
            
            # Update flying rocks
            for rock in flying_rocks[:]:  # Use slice to iterate over copy
                rock.update()
                
                # Check collision with enemies while flying
                if rock.active:
                    for enemy in enemies:
                        if not enemy.dead:
                            # Check if rock is close to any enemy
                            dist = math.sqrt((enemy.x - rock.x)**2 + (enemy.y - rock.y)**2)
                            if dist < 0.8:  # Hit detection radius
                                enemy.dead = True
                                rock.active = False  # Rock disappears on hit
                                print(f"[ROCK] Hit enemy! Enemy eliminated!")
                                break
                
                # Remove inactive rocks
                if not rock.active:
                    flying_rocks.remove(rock)
            
            # Check if reached exit (only trigger once)
            if world.exit_pos and player.x == world.exit_pos[0] and player.y == world.exit_pos[1]:
                if not level_complete:  # Only trigger once per level
                    level_complete = True
                    shop_active = True  # Open shop after level
                    shop_row = 0  # Reset shop selection
                    shop_col = 0
                    level += 1
                    print(f"\n[LEVEL COMPLETE] Entering shop...")
        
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
                flying_rocks = []
                
                num_coins = 5 + level * 2
                for _ in range(num_coins):
                    room = random.choice(world.rooms)
                    pos = get_unique_spawn_pos(room)
                    coins.append(Coin(pos[0], pos[1]))
                
                num_rocks = 2 + level
                for _ in range(num_rocks):
                    room = random.choice(world.rooms)
                    pos = get_unique_spawn_pos(room)
                    rocks.append(Rock(pos[0], pos[1]))
                
                num_chests = min(1 + level // 3, 3)
                for _ in range(num_chests):
                    room = random.choice(world.rooms[1:] if len(world.rooms) > 1 else world.rooms)
                    pos = get_unique_spawn_pos(room)
                    chests.append(Chest(pos[0], pos[1], level))
                
                num_enemies = min(level, 5)
                for _ in range(num_enemies):
                    if len(world.rooms) > 1:
                        room = random.choice(world.rooms[1:])
                        pos = get_unique_spawn_pos(room)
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
                x_pos = coin.x * GRID_SIZE + 3
                y_pos = coin.y * GRID_SIZE + 3 + UI_TOP_RESERVE
                
                # Calculate animation frame (8 frames, 100ms per frame)
                frame_index = (pygame.time.get_ticks() // 100) % 8
                coin_img = images.get_animation_frame('coin', frame_index)
                
                if coin_img:
                    # Use animated sprite
                    screen.blit(coin_img, (x_pos, y_pos))
                else:
                    # Fallback to shape
                    rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 6, GRID_SIZE - 6)
                    pygame.draw.circle(screen, GOLD, rect.center, 7)
        
        # Draw chests
        for chest in chests:
            if not chest.collected:
                x_pos = chest.x * GRID_SIZE + 4
                y_pos = chest.y * GRID_SIZE + 4 + UI_TOP_RESERVE
                
                # Pulsing glow effect based on value
                pulse = abs(math.sin(pygame.time.get_ticks() / 400)) * 0.5 + 0.5
                
                # Draw glow layers (larger = outer glow)
                glow_layers = 3 if chest.value >= 100 else 2
                for i in range(glow_layers, 0, -1):
                    glow_rect = pygame.Rect(
                        x_pos - i * 2, 
                        y_pos - i * 2, 
                        GRID_SIZE - 8 + i * 4, 
                        GRID_SIZE - 8 + i * 4
                    )
                    glow_color = chest.color
                    alpha_surface = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
                    alpha = int(80 * pulse / (i + 1))
                    pygame.draw.rect(alpha_surface, (*glow_color, alpha), alpha_surface.get_rect(), border_radius=3)
                    screen.blit(alpha_surface, (glow_rect.x, glow_rect.y))
                
                chest_img = images.get('chest')
                if chest_img:
                    # Use sprite
                    screen.blit(chest_img, (x_pos, y_pos))
                else:
                    # Fallback to shape
                    rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 8, GRID_SIZE - 8)
                    pygame.draw.rect(screen, ORANGE, rect)
                    pygame.draw.rect(screen, chest.color, rect, 3)
        
        # Draw rocks
        for rock in rocks:
            if not rock.collected:
                x_pos = rock.x * GRID_SIZE + 6
                y_pos = rock.y * GRID_SIZE + 6 + UI_TOP_RESERVE
                
                rock_img = images.get('rock')
                if rock_img:
                    # Use sprite
                    screen.blit(rock_img, (x_pos, y_pos))
                else:
                    # Fallback to shape
                    rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 12, GRID_SIZE - 12)
                    pygame.draw.rect(screen, GRAY, rect)
                    pygame.draw.rect(screen, WHITE, rect, 1)
        
        # Draw exit
        if world.exit_pos:
            x_pos = world.exit_pos[0] * GRID_SIZE + 2
            y_pos = world.exit_pos[1] * GRID_SIZE + 2 + UI_TOP_RESERVE
            
            exit_img = images.get('exit')
            if exit_img:
                # Use sprite (with pulse effect)
                pulse = abs(math.sin(pygame.time.get_ticks() / 300)) * 0.4 + 0.6
                pulsed_img = exit_img.copy()
                pulsed_img.set_alpha(int(255 * pulse))
                screen.blit(pulsed_img, (x_pos, y_pos))
            else:
                # Fallback to shape
                exit_rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 4, GRID_SIZE - 4)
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
                x_pos = enemy.x * GRID_SIZE + 4
                y_pos = enemy.y * GRID_SIZE + 4 + UI_TOP_RESERVE
                
                enemy_img = images.get('enemy')
                if enemy_img:
                    # Flip sprite if facing left
                    if enemy.facing == 'left':
                        enemy_img = pygame.transform.flip(enemy_img, True, False)
                    screen.blit(enemy_img, (x_pos, y_pos))
                else:
                    # Fallback to shape
                    rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 8, GRID_SIZE - 8)
                    pygame.draw.circle(screen, RED, rect.center, GRID_SIZE // 3)
                    pygame.draw.circle(screen, DARK_RED, rect.center, GRID_SIZE // 3, 2)
        
        # Draw flying rocks
        for rock in flying_rocks:
            # Draw flying rock
            rock_x = int(rock.x * GRID_SIZE + 6)
            rock_y = int(rock.y * GRID_SIZE + 6 + UI_TOP_RESERVE)
            
            rock_img = images.get('rock')
            if rock_img:
                # Use pixel art rock
                rock_scaled = pygame.transform.scale(rock_img, (GRID_SIZE - 12, GRID_SIZE - 12))
                screen.blit(rock_scaled, (rock_x, rock_y))
            else:
                # Fallback to shape
                pygame.draw.circle(screen, (139, 69, 19), (rock_x + 4, rock_y + 4), 4)
        
        # Draw player (flashing if invincible)
        if player.invincible_timer == 0 or (player.invincible_timer // 5) % 2 == 0:
            x_pos = player.x * GRID_SIZE + 3
            y_pos = player.y * GRID_SIZE + 3 + UI_TOP_RESERVE
            
            player_img = images.get('player')
            if player_img:
                # Flip sprite if facing left
                if player.facing == 'left':
                    player_img = pygame.transform.flip(player_img, True, False)
                screen.blit(player_img, (x_pos, y_pos))
            else:
                # Fallback to shape
                player_rect = pygame.Rect(x_pos, y_pos, GRID_SIZE - 6, GRID_SIZE - 6)
                pygame.draw.circle(screen, player.color, player_rect.center, GRID_SIZE // 3)
                pygame.draw.circle(screen, WHITE, player_rect.center, GRID_SIZE // 3, 2)
        
        # UI
        if test_mode:
            level_text = font.render("TEST MODE", True, ORANGE)
            # Add reset hint in test mode
            reset_hint = small_font.render("Press R to reset | Press F3 to exit", True, ORANGE)
            screen.blit(reset_hint, (15, 50))
        else:
            level_text = font.render(f"Level {level}", True, YELLOW)
        screen.blit(level_text, (15, 15))
        
        coins_text = small_font.render(f"Coins: {player.coins}", True, GOLD)
        coins_y = 80 if test_mode else 55
        screen.blit(coins_text, (15, coins_y))
        
        # Debug mode indicator
        if debug_mode:
            debug_text = small_font.render("[DEBUG MODE] No-Clip + Invincible (P to toggle)", True, CYAN)
            debug_y = coins_y + 30
            screen.blit(debug_text, (15, debug_y))
        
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
                    rock_img = images.get('rock')
                    if rock_img:
                        # Use pixel art sprite (scaled to fit slot)
                        rock_scaled = pygame.transform.scale(rock_img, (inv_slot_size - 16, inv_slot_size - 16))
                        screen.blit(rock_scaled, (slot_x + 8, inv_y + 8))
                    else:
                        # Fallback to shape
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
        
        # Dev mode hint - Top right
        hint_text = small_font.render("Press F3 for dev mode", True, GRAY)
        hint_x = WINDOW_WIDTH - hint_text.get_width() - 15
        screen.blit(hint_text, (hint_x, 15))
        
        # Game over screen
        if game_over:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (0, 0, 0, 200), (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            screen.blit(overlay, (0, 0))
            
            game_over_text = big_font.render("GAME OVER", True, RED)
            text_rect = game_over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 50))
            screen.blit(game_over_text, text_rect)
            
            coins_text = font.render(f"Total Coins: {player.coins}", True, GOLD)
            coins_rect = coins_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 10))
            screen.blit(coins_text, coins_rect)
            
            restart_text = small_font.render("Press R to Restart", True, WHITE)
            restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 60))
            screen.blit(restart_text, restart_rect)
        
        # Shop screen
        if shop_active:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(overlay, (0, 0, 0, 220), (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            screen.blit(overlay, (0, 0))
            
            # Shop title
            shop_title = big_font.render("SHOP", True, GOLD)
            title_rect = shop_title.get_rect(center=(WINDOW_WIDTH // 2, 100))
            screen.blit(shop_title, title_rect)
            
            # Player coins
            coins_text = font.render(f"Coins: {player.coins}", True, GOLD)
            coins_rect = coins_text.get_rect(center=(WINDOW_WIDTH // 2, 160))
            screen.blit(coins_text, coins_rect)
            
            # Shop items (2 columns)
            start_y = 240
            item_spacing = 110
            col_spacing = 350  # Space between columns
            
            for col_idx, column in enumerate(shop_items):
                for row_idx, (name, price, desc) in enumerate(column):
                    # Calculate position
                    x_offset = -col_spacing // 2 if col_idx == 0 else col_spacing // 2
                    x_center = WINDOW_WIDTH // 2 + x_offset
                    y_pos = start_y + row_idx * item_spacing
                    
                    # Highlight selected item
                    is_selected = (col_idx == shop_col and row_idx == shop_row)
                    if is_selected:
                        highlight_rect = pygame.Rect(x_center - 160, y_pos - 10, 320, 80)
                        pygame.draw.rect(screen, (100, 100, 50), highlight_rect)
                        pygame.draw.rect(screen, GOLD, highlight_rect, 3)
                    
                    # Item name and price
                    if price > 0:
                        item_text = font.render(f"{name} - {price} coins", True, WHITE if not is_selected else GOLD)
                    else:
                        item_text = font.render(name, True, WHITE if not is_selected else GOLD)
                    item_rect = item_text.get_rect(center=(x_center, y_pos + 10))
                    screen.blit(item_text, item_rect)
                    
                    # Item description
                    desc_text = small_font.render(desc, True, GRAY if not is_selected else WHITE)
                    desc_rect = desc_text.get_rect(center=(x_center, y_pos + 40))
                    screen.blit(desc_text, desc_rect)
            
            # Controls hint
            controls_text = small_font.render("WASD: Navigate | ENTER/SPACE: Buy/Select", True, WHITE)
            controls_rect = controls_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 50))
            screen.blit(controls_text, controls_rect)
        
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
    print(f"\n[EXIT] Total Coins: {player.coins} | Level Reached: {level}")


if __name__ == "__main__":
    main()

