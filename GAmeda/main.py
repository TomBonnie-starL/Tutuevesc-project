import pygame
import random
import math
import reimport pygame
import math
import re
import noise
from pathlib import Path

pygame.init()

# окно
FPS = 60

# размер карты
MAP_WIDTH = 500
MAP_HEIGHT = 500

TILE_SIZE = 64

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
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
    image = pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
    return image


textures = {
    "grass": load_textures("grass.png"),
    "sand": load_textures("sand.png"),
    "stone": load_textures("stone.png"),
    "water": load_textures("water.png")
}
# =======================
# генерация

# перегенерируем генерацию
# случайное значение для новых карт
WORLD_SEED = random.randint(0, 1000000)

# Шум на шуме

TERRAIN_SCALE = 55.0
MOISTURE_SCALE = 35.0

# генерик мира
world = []

for y in range(MAP_HEIGHT):
    row = []

    for x in range(MAP_WIDTH):

        # шум высоты
        elevation = noise.pnoise2(
            x / MOISTURE_SCALE,
            y / MOISTURE_SCALE,
            octaves=4,
            persistence=0.5,
            lacunarity=2.0,
            base=WORLD_SEED
        )

        # шум влажности
        moisture = noise.pnoise2(
            x / MOISTURE_SCALE,
            y / MOISTURE_SCALE,
            octaves=3,
            persistence=0.5,
            lacunarity=2.0,
            base=WORLD_SEED + 100
        )

        # определение типа поверхности

        if elevation < -0.08:
            tile = "water"

        elif elevation < 0.0015:
            tile = "sand"

        elif moisture < -0.25 and elevation < 0.05:
            tile = "stone"

        else:
            tile = "grass"

        row.append(tile)

    world.append(row)


# ==========
# старьё
#random.seed(42)
#
#islands = [
#    (20, 20, 10, 8, "grass"),
#    (55, 25, 13, 9, "grass"),
#    (35, 65, 11, 10, "grass"),
#    (75, 72, 12, 10, "stone")
#]
#
#world = []
#
#for y in range(MAP_HEIGHT):
#   row = []
#    for x in range(MAP_WIDTH):
#        tile = "water"
#        for cx, cy, rx, ry, biome in islands:
#            dx = (x - cx) / rx
#            dy = (y - cy) / ry
#            distance = math.sqrt(dx ** 2 + dy ** 2)
#
#            noise = random.Random(x * 1000 + y).uniform(-0.08, 0.08)
#
#            if distance < 1 + noise:
#                if distance < 0.78:
#                    tile = "sand"
#                else:
#                    tile = biome
#                break
#
#        row.append(tile)
#    world.append(row)
# ===========================================

# анимации персонажа

BASE_DIR = Path(__file__).parent

TARGET_PLAYER_HEIGHT = int(TILE_SIZE * 5)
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


def natural_key(path):
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", path.stem)
    ]


def list_pngs(folder_name):
    folder = BASE_DIR / folder_name
    if not folder.exists():
        raise FileNotFoundError(f"Нет папки с анимацией: {folder}")
    files = sorted(folder.glob("*.png"), key=natural_key)
    if not files:
        raise FileNotFoundError(f"В папке нет png: {folder}")
    return files


reference_files = list_pngs(player_folders[("idle", "down")])
reference_img = pygame.image.load(str(reference_files[0])).convert_alpha()
SCALE = TARGET_PLAYER_HEIGHT / reference_img.get_height()

max_w = 0
max_h = 0
for folder_name in player_folders.values():
    for f in list_pngs(folder_name):
        img = pygame.image.load(str(f)).convert_alpha()
        w = max(1, int(img.get_width() * SCALE))
        h = max(1, int(img.get_height() * SCALE))
        if w > max_w:
            max_w = w
        if h > max_h:
            max_h = h

CANVAS_W = max_w
CANVAS_H = max_h

print(f"[anim] эталон: {reference_files[0].name} "
      f"{reference_img.get_width()}x{reference_img.get_height()}, "
      f"scale={SCALE:.3f}, canvas={CANVAS_W}x{CANVAS_H}")


def load_frames(folder_name):
    files = list_pngs(folder_name)
    frames = []
    for f in files:
        img = pygame.image.load(str(f)).convert_alpha()
        new_size = (
            max(1, int(img.get_width() * SCALE)),
            max(1, int(img.get_height() * SCALE)),
        )
        img = pygame.transform.scale(img, new_size)

        canvas = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        ox = (CANVAS_W - img.get_width()) // 2
        oy = CANVAS_H - img.get_height()
        canvas.blit(img, (ox, oy))
        frames.append(canvas)
    return frames


player_frames = {}
for key, folder_name in player_folders.items():
    player_frames[key] = load_frames(folder_name)

PLAYER_FRAME_HEIGHT = CANVAS_H
PLAYER_FRAME_WIDTH = CANVAS_W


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

    end_x = min(MAP_WIDTH, int((camera_x + WIDTH) // TILE_SIZE) + 2)
    end_y = min(MAP_HEIGHT, int((camera_y + HEIGHT) // TILE_SIZE) + 2)

    for y in range(start_y, end_y):
        for x in range(start_x, end_x):
            tile = world[y][x]
            screen_x = int(x * TILE_SIZE - camera_x)
            screen_y = int(y * TILE_SIZE - camera_y)
            screen.blit(textures[tile], (screen_x, screen_y))




# Отрисовка персонажа

def draw_player():
    frames = player_frames[(player_state, player_direction)]
    img = frames[player_frame_index % len(frames)]

    if player_flip:
        img = pygame.transform.flip(img, True, False)

    screen_x = int(player_x - camera_x - PLAYER_FRAME_WIDTH // 2)
    screen_y = int(player_y - camera_y - PLAYER_FRAME_HEIGHT)

    screen.blit(img, (screen_x, screen_y))


# Ещё один цикл игровой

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

    player_x = max(0, min(player_x, MAP_WIDTH * TILE_SIZE))
    player_y = max(0, min(player_y, MAP_HEIGHT * TILE_SIZE))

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
    while player_timer >= ANIM_SPEED:
        player_timer -= ANIM_SPEED
        player_frame_index = (player_frame_index + 1) % len(frames)

    # боковой спрайт смотрит налево
    player_flip = (player_direction == "right")

    center_y = player_y - PLAYER_FRAME_HEIGHT / 2

    camera_x = player_x - WIDTH / 2
    camera_y = center_y - HEIGHT / 2

    camera_x = max(0, min(camera_x, MAP_WIDTH * TILE_SIZE - WIDTH))
    camera_y = max(0, min(camera_y, MAP_HEIGHT * TILE_SIZE - HEIGHT))

    # отрисовка

    screen.fill((30, 80, 120))

    draw_world()
    mod_manager.draw(screen, camera_x, camera_y)
    combat_manager.draw(screen, camera_x, camera_y)


    draw_player()
    mod_manager.draw_player_health(screen)

    pygame.display.flip()

pygame.quit()

from pathlib import Path

pygame.init()

# окно
FPS = 60

# размер карты
MAP_WIDTH = 100
MAP_HEIGHT = 100

TILE_SIZE = 64

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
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
    image = pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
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

            noise = random.Random(x * 1000 + y).uniform(-0.08, 0.08)

            if distance < 1 + noise:
                if distance < 0.78:
                    tile = "sand"
                else:
                    tile = biome
                break

        row.append(tile)
    world.append(row)


# анимации персонажа

BASE_DIR = Path(__file__).parent

TARGET_PLAYER_HEIGHT = int(TILE_SIZE * 5)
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


def natural_key(path):
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", path.stem)
    ]


def list_pngs(folder_name):
    folder = BASE_DIR / folder_name
    if not folder.exists():
        raise FileNotFoundError(f"Нет папки с анимацией: {folder}")
    files = sorted(folder.glob("*.png"), key=natural_key)
    if not files:
        raise FileNotFoundError(f"В папке нет png: {folder}")
    return files


reference_files = list_pngs(player_folders[("idle", "down")])
reference_img = pygame.image.load(str(reference_files[0])).convert_alpha()
SCALE = TARGET_PLAYER_HEIGHT / reference_img.get_height()

max_w = 0
max_h = 0
for folder_name in player_folders.values():
    for f in list_pngs(folder_name):
        img = pygame.image.load(str(f)).convert_alpha()
        w = max(1, int(img.get_width() * SCALE))
        h = max(1, int(img.get_height() * SCALE))
        if w > max_w:
            max_w = w
        if h > max_h:
            max_h = h

CANVAS_W = max_w
CANVAS_H = max_h

print(f"[anim] эталон: {reference_files[0].name} "
      f"{reference_img.get_width()}x{reference_img.get_height()}, "
      f"scale={SCALE:.3f}, canvas={CANVAS_W}x{CANVAS_H}")


def load_frames(folder_name):
    files = list_pngs(folder_name)
    frames = []
    for f in files:
        img = pygame.image.load(str(f)).convert_alpha()
        new_size = (
            max(1, int(img.get_width() * SCALE)),
            max(1, int(img.get_height() * SCALE)),
        )
        img = pygame.transform.scale(img, new_size)

        canvas = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        ox = (CANVAS_W - img.get_width()) // 2
        oy = CANVAS_H - img.get_height()
        canvas.blit(img, (ox, oy))
        frames.append(canvas)
    return frames


player_frames = {}
for key, folder_name in player_folders.items():
    player_frames[key] = load_frames(folder_name)

PLAYER_FRAME_HEIGHT = CANVAS_H
PLAYER_FRAME_WIDTH = CANVAS_W


# игрок

player_x = 20 * TILE_SIZE
player_y = 20 * TILE_SIZE

player_state = "idle"
player_direction = "down"
player_frame_index = 0
player_timer = 0.0
player_flip = False


# удар Славы

DAMAGE_DIR = BASE_DIR / "Slava damage and sound"
DAMAGE_SOUND_PATH = DAMAGE_DIR / "Slava_dam_sound.mp3"
DAMAGE_IMAGE_PATH = DAMAGE_DIR / "Slava_damage.png"

damage_sound = None
if DAMAGE_SOUND_PATH.exists():
    try:
        damage_sound = pygame.mixer.Sound(str(DAMAGE_SOUND_PATH))
    except pygame.error as e:
        print(f"[damage] Не удалось загрузить звук: {e}")
else:
    print(f"[damage] Нет файла звука: {DAMAGE_SOUND_PATH}")

damage_image = None
if DAMAGE_IMAGE_PATH.exists():
    try:
        damage_image = pygame.image.load(str(DAMAGE_IMAGE_PATH)).convert_alpha()
        damage_image = pygame.transform.scale(
            damage_image,
            (int(TILE_SIZE * 1.6), int(TILE_SIZE * 1.6))
        )
    except pygame.error as e:
        print(f"[damage] Не удалось загрузить спрайт: {e}")
else:
    print(f"[damage] Нет файла спрайта: {DAMAGE_IMAGE_PATH}")

attack_active = False
attack_timer = 0.0
ATTACK_DURATION = 0.18
ATTACK_COOLDOWN = 0.35
attack_cooldown_timer = 0.0
attack_angle = 0.0


# камера

camera_x = 0
camera_y = 0


# Отрисовка карты

def draw_world():
    start_x = max(0, int(camera_x // TILE_SIZE))
    start_y = max(0, int(camera_y // TILE_SIZE))

    end_x = min(MAP_WIDTH, int((camera_x + WIDTH) // TILE_SIZE) + 2)
    end_y = min(MAP_HEIGHT, int((camera_y + HEIGHT) // TILE_SIZE) + 2)

    for y in range(start_y, end_y):
        for x in range(start_x, end_x):
            tile = world[y][x]
            screen_x = int(x * TILE_SIZE - camera_x)
            screen_y = int(y * TILE_SIZE - camera_y)
            screen.blit(textures[tile], (screen_x, screen_y))


# Отрисовка персонажа

def draw_player():
    frames = player_frames[(player_state, player_direction)]
    img = frames[player_frame_index % len(frames)]

    if player_flip:
        img = pygame.transform.flip(img, True, False)

    screen_x = int(player_x - camera_x - PLAYER_FRAME_WIDTH // 2)
    screen_y = int(player_y - camera_y - PLAYER_FRAME_HEIGHT)

    screen.blit(img, (screen_x, screen_y))


# Отрисовка удара

def draw_attack():
    if not attack_active or damage_image is None:
        return

    offset = TILE_SIZE * 0.9
    rad = math.radians(attack_angle)
    hit_x = player_x + math.cos(rad) * offset
    hit_y = player_y + math.sin(rad) * offset

    rotated = pygame.transform.rotate(damage_image, -attack_angle)
    rect = rotated.get_rect(center=(int(hit_x - camera_x), int(hit_y - camera_y)))
    screen.blit(rotated, rect)


# Ещё один цикл игровой

running = True

while running:
    dt = clock.tick(FPS) / 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if attack_cooldown_timer <= 0:
                attack_active = True
                attack_timer = ATTACK_DURATION
                attack_cooldown_timer = ATTACK_COOLDOWN

                mouse_x, mouse_y = event.pos
                world_mouse_x = mouse_x + camera_x
                world_mouse_y = mouse_y + camera_y
                dx_attack = world_mouse_x - player_x
                dy_attack = world_mouse_y - player_y
                attack_angle = math.degrees(math.atan2(dy_attack, dx_attack))

                if damage_sound:
                    damage_sound.play()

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

    player_x = max(0, min(player_x, MAP_WIDTH * TILE_SIZE))
    player_y = max(0, min(player_y, MAP_HEIGHT * TILE_SIZE))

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
    while player_timer >= ANIM_SPEED:
        player_timer -= ANIM_SPEED
        player_frame_index = (player_frame_index + 1) % len(frames)

    # боковой спрайт смотрит налево
    player_flip = (player_direction == "right")

    # таймеры удара
    if attack_cooldown_timer > 0:
        attack_cooldown_timer -= dt

    if attack_active:
        attack_timer -= dt
        if attack_timer <= 0:
            attack_active = False

    center_y = player_y - PLAYER_FRAME_HEIGHT / 2

    camera_x = player_x - WIDTH / 2
    camera_y = center_y - HEIGHT / 2

    camera_x = max(0, min(camera_x, MAP_WIDTH * TILE_SIZE - WIDTH))
    camera_y = max(0, min(camera_y, MAP_HEIGHT * TILE_SIZE - HEIGHT))

    # отрисовка

    screen.fill((30, 80, 120))

    draw_world()
    draw_player()
    draw_attack()

    pygame.display.flip()

pygame.quit()
