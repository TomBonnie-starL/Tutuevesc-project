import pygame
import random
import math
from pathlib import Path
from movement import Controls

pygame.init()

# окно
WIDTH = 960
HEIGHT = 640
FPS = 60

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

# генерация

random.seed(42)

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


# анимации персонажа

BASE_DIR = Path(__file__).parent

PLAYER_FRAME_SIZE = (48, 86)
ANIM_SPEED = 0.12
PLAYER_SPEED = 250

player_folders = {
    ("idle", "down"):  "Slava_Idle/Front_Idle",
    ("idle", "up"):    "Slava_Idle/Back_Idle",
    ("idle", "left"):  "Slava_Idle/Side_Idle",
    ("idle", "right"): "Slava_Idle/Side_Idle",

    ("walk", "down"):  "Slava_walk/Front_Walk",
    ("walk", "up"):    "Slava_walk/Back_Walk",
    ("walk", "left"):  "Slava_walk/Side_Walk",
    ("walk", "right"): "Slava_walk/Side_Walk",
}


def load_frames(folder_name):

    folder = BASE_DIR / folder_name

    if not folder.exists():
        raise FileNotFoundError(
            f"Нет папки с анимацией: {folder}"
        )

    files = sorted(folder.glob("*.png"))

    if not files:
        raise FileNotFoundError(
            f"В папке нет png: {folder}"
        )

    frames = []

    for f in files:
        img = pygame.image.load(str(f)).convert_alpha()
        img = pygame.transform.scale(img, PLAYER_FRAME_SIZE)
        frames.append(img)

    return frames


player_frames = {}

for key, folder_name in player_folders.items():
    player_frames[key] = load_frames(folder_name)


# игрок

player_x = 20 * TILE_SIZE
player_y = 20 * TILE_SIZE

player_state = "idle"
player_direction = "down"
player_frame_index = 0
player_timer = 0.0
player_flip = False


# камера

camera_x = 0
camera_y = 0


# Отрисовка карты

def draw_world():

    start_x = max(0, int(camera_x // TILE_SIZE))
    start_y = max(0, int(camera_y // TILE_SIZE))

    end_x = min(
        MAP_WIDTH,
        int((camera_x + WIDTH) // TILE_SIZE) + 2
    )

    end_y = min(
        MAP_HEIGHT,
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


# Отрисовка персонажа

def draw_player():

    frames = player_frames[(player_state, player_direction)]

    img = frames[player_frame_index % len(frames)]

    if player_flip:
        img = pygame.transform.flip(img, True, False)

    screen_x = int(
        player_x - camera_x - img.get_width() // 2
    )

    screen_y = int(
        player_y - camera_y - img.get_height() // 2
    )

    screen.blit(img, (screen_x, screen_y))


# Ещё один цикл игровой ( только уже главный )

running = True

while running:

    dt = clock.tick(FPS) / 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # движение

    keys = pygame.key.get_pressed()

    dx = 0
    dy = 0

    if keys[pygame.K_w]:
        dy -= 1

    if keys[pygame.K_s]:
        dy += 1

    if keys[pygame.K_a]:
        dx -= 1

    if keys[pygame.K_d]:
        dx += 1

    if dx != 0 and dy != 0:
        dx /= math.sqrt(2)
        dy /= math.sqrt(2)

    player_x += dx * PLAYER_SPEED * dt
    player_y += dy * PLAYER_SPEED * dt

    player_x = max(
        0,
        min(player_x, MAP_WIDTH * TILE_SIZE)
    )

    player_y = max(
        0,
        min(player_y, MAP_HEIGHT * TILE_SIZE)
    )

    # выбор анимации

    if dx == 0 and dy == 0:
        new_state = "idle"
        new_direction = player_direction
    else:
        new_state = "walk"

        if abs(dy) >= abs(dx):
            new_direction = "down" if dy > 0 else "up"
        else:
            new_direction = "right" if dx > 0 else "left"

    if new_state != player_state or new_direction != player_direction:
        player_state = new_state
        player_direction = new_direction
        player_frame_index = 0
        player_timer = 0.0

    frames = player_frames[(player_state, player_direction)]

    player_timer += dt

    if player_timer >= ANIM_SPEED:
        player_timer = 0.0
        player_frame_index = (
            player_frame_index + 1
        ) % len(frames)

    # боковой спрайт смотрит налево,
    # значит вправо нужно зеркалить

    player_flip = (player_direction == "right")

    # ура камера

    camera_x = player_x - WIDTH / 2
    camera_y = player_y - HEIGHT / 2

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

    draw_player()

    pygame.display.flip()

pygame.quit()
