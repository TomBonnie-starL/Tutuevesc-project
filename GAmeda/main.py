

import pygame
import random
import math
from pathlib import Path
from controls import Controls

pygame.init()

# окно
WIDTH = 960
HEIGHT = 640

# размер карты
MAP_WIDTH = 100
MAP_HEIGHT = 100

TILE_SIZE = 64

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Alconautia")

clock = pygame.time.Clock()


# путь к папке текстур

TEXTURE_DIR = Path(__file__).parent / "textures"

def load_textures(filename):

   path = TEXTURE_DIR / filename

   if not path.exists():
       raise FileNotFoundError(
           f"error иди ищи файлы, их нет {path}"
       )


   image = pygame.image.load(str(path)).convert()

   image = pygame.transform.scale(
       image,
       (TILE_SIZE, TILE_SIZE),
   )

   return image

textures = {
    "grass": load_textures("grass.png"),
    "sand": load_textures("sand.png"),
    "stone": load_textures("stone.png"),
    "water": load_textures("water.png")
}

#генерация

random.seed(42)

    # ширина, высота

islands = [
    (20, 20, 10, 8, "grass"),
    (55, 25, 13, 9, "grass"),
    (35, 65, 11, 10, "grass"),
    (75, 72, 12, 10, "stone")
]

world = []

for y in range(MAP_HEIGHT):
    row = []
    for x in range(MAP_WIDTH):

        tile = "water"

        for cx, cy, rx, ry, biome in islands:

            dx = (x - cx) / rx
            dy = (y - cy) / ry

            distance = math.sqrt(dx ** 2 + dy ** 2)

            # неровность берега

            noise = random.Random(
                x * 1000 + y
            ).uniform(-0.08, 0.08)

            if distance < 1 + noise:

                # берег
                if distance < 0.78:
                    tile = "sand"

                # внутрянка
                else:
                    tile = biome

                break

        row.append(tile)
    world.append(row)


# тут игрок

player_x = 20 * TILE_SIZE
player_y = 20 * TILE_SIZE

player_speed = 80

#PLAYER_SIZE =
#


#камера
camera_x = 0
camera_y = 0
#
#


# Отрисовка карты
def draw_world():

    start_x =max(0, int(camera_x // TILE_SIZE))
    start_y = max(0, int(camera_y // TILE_SIZE))

    end_x = min(
        MAP_WIDTH,
        int((camera_x + WIDTH) // TILE_SIZE) + 2
    )

    end_y = min(
        MAP_WIDTH,
        int((camera_y + HEIGHT) // TILE_SIZE) + 2
    )

    for y in range(start_y, end_y):

        for x in range(start_x, end_x):

            tile = world[y][x]

            screen_x = int(
                x * TILE_SIZE - camera_x
            )

            screen_y = int(
                y * TILE_SIZE - camera_y
            )

            screen.blit(textures[tile], (screen_x, screen_y))

# Ещё один цикл игровой ( только уже главный )

running = True

while running:
   FPS = 60
   PLAYER_SIZE = 48
   dt = clock.tick(FPS) / 1000
      for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False


    # ура камера
    camera_x = player_x - WIDTH / 2
    camera_y = player_y - HEIGHT / 1

    camera_x = max(
        0,
        min(
            camera_x,
            MAP_WIDTH * TILE_SIZE - WIDTH
        )
    )

    camera_y = max(
        0,
        min(
            camera_y,
            MAP_HEIGHT * TILE_SIZE - HEIGHT
        )
    )



    # так дальше отрисовка
    screen.fill((30, 80, 120))

    draw_world()

    # персона
    pygame.draw.circle(
        screen,
        (190, 55, 55),
        (
            int(player_x - camera_x),
            int(player_y - camera_y)
        ),
        PLAYER_SIZE // 2

        )

    pygame.display.flip()

pygame.quit()
