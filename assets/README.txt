ASSETS FOLDER - How to Add Pixel Art
=====================================

The game will look for these image files:

REQUIRED IMAGES (all PNG format):
----------------------------------
1. coin.png       - Coin sprite (will be scaled to 14x14 pixels)
                    SUPPORTS ANIMATION: Use 8-frame sprite sheet (horizontal row)
2. chest.png      - Treasure chest sprite (will be scaled to 12x12 pixels)
3. rock.png       - Rock item sprite (will be scaled to 8x8 pixels)
4. player.png     - Player character sprite (will be scaled to 14x14 pixels)
                    DIRECTIONAL: Sprite automatically flips when moving left
5. enemy.png      - Enemy sprite (will be scaled to 12x12 pixels)
                    DIRECTIONAL: Sprite automatically flips when moving left
6. exit.png       - Exit portal/door sprite (will be scaled to 16x16 pixels)


WHERE TO GET FREE PIXEL ART:
-----------------------------
- Kenney.nl - https://kenney.nl/assets (huge free collection)
- OpenGameArt.org - https://opengameart.org/
- itch.io - https://itch.io/game-assets/free
- Pixel Frog Assets - https://pixelfrog-assets.itch.io/


MAKE YOUR OWN:
--------------
- Piskel (free, browser): https://www.piskelapp.com/
- Aseprite ($20): https://www.aseprite.org/
- LibreSprite (free): https://libresprite.github.io/


HOW IT WORKS:
-------------
- If an image file is found, the game uses it
- If an image file is NOT found, the game falls back to simple shapes (circles/squares)
- All images are automatically scaled to fit the game's grid size
- Just drop PNG files into this folder with the correct names!


ANIMATION SPRITE SHEETS:
------------------------
The coin supports animation! Instead of a single image, use a sprite sheet:
- Create a PNG with 8 frames in a horizontal row (e.g. 128x16 for 8x 16x16 frames)
- All frames must be the same width
- The game will automatically split and animate at 10 FPS
- Example: [frame1][frame2][frame3][frame4][frame5][frame6][frame7][frame8]


DIRECTIONAL SPRITES:
--------------------
Player and enemy sprites automatically flip when facing left/right!
- Design your sprite facing RIGHT (default direction)
- The game will automatically mirror it horizontally when facing LEFT
- Up/down movement uses the base sprite without flipping
- No extra files needed - just make one good sprite!


TIPS:
-----
- Keep sprites simple and readable at small sizes
- Use transparent backgrounds (PNG with alpha channel)
- Pixel art looks best when it's square (e.g. 16x16, 32x32)
- The game will scale them automatically, but native size doesn't matter much
- For animations, make sure all frames are aligned in a single horizontal row


CURRENT STATUS:
---------------
No images loaded yet - game is using shape fallbacks!
Add PNG files with the names above to see pixel art sprites!

