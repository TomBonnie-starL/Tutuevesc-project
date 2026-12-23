import pygame
import random
import math
import re
import os
import sys
from pathlib import Path

from mobs import MobManager
from combat import CombatManager


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def _hash2(ix, iy, seed):
    n = math.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453
    return n - math.floor(n)


def _smooth(t):
    return t * t * (3 - 2 * t)


def value_noise(x, y, seed):
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy

    v00 = _hash2(ix, iy, seed)
    v10 = _hash2(ix + 1, iy, seed)
    v01 = _hash2(ix, iy + 1, seed)
    v11 = _hash2(ix + 1, iy + 1, seed)

    ux = _smooth(fx)
    uy = _smooth(fy)

    vx0 = v00 * (1 - ux) + v10 * ux
    vx1 = v01 * (1 - ux) + v11 * ux

    return vx0 * (1 - uy) + vx1 * uy


def fbm(x, y, seed, octaves=4, persistence=0.5, lacunarity=2.0):
    total = 0.0
    amplitude = 1.0
    frequency = 1.0
    max_value = 0.0

    for _ in range(octaves):
        total += value_noise(x * frequency, y * frequency, seed) * amplitude
        max_value += amplitude
        amplitude *= persistence
        frequency *= lacunarity

    return total / max_value


def run_game():
    if getattr(sys, "frozen", False):
        LOG_DIR = Path(sys.executable).parent
    else:
        LOG_DIR = Path(__file__).parent

    startup_log = LOG_DIR / "startup.log"

    def log(msg):
        try:
            with open(startup_log, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass

    log("=== run_game start ===")

    pygame.init()
    pygame.display.init()
    if not pygame.mixer.get_init():
        pygame.mixer.init()

    FPS = 60
    MAP_WIDTH = 500
    MAP_HEIGHT = 500
    TILE_SIZE = 64

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    WIDTH, HEIGHT = screen.get_size()
    pygame.display.set_caption("Alconautia")
    log(f"set_mode ok: {WIDTH}x{HEIGHT}")

    clock = pygame.time.Clock()

    TEXTURE_DIR = Path(resource_path("textures"))

    def load_textures(filename):
        path = TEXTURE_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"error иди ищи файлы, их нет {path}")
        image = pygame.image.load(str(path)).convert()
        image = pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
        return image

    textures = {
        "grass": load_textures("grass.png"),
        "sand": load_textures("sand.png"),
        "stone": load_textures("stone.png"),
        "water": load_textures("water.png")
    }
    log("textures loaded")

    # =======================
    # ГЕНЕРАЦИЯ ОСТРОВА
    # =======================

    WORLD_SEED = random.randint(0, 1000000)

    ISLAND_SCALE = 55.0
    BIOME_SCALE = 30.0

    cx = MAP_WIDTH / 2
    cy = MAP_HEIGHT / 2
    max_dist = min(MAP_WIDTH, MAP_HEIGHT) / 2

    world = [["water"] * MAP_WIDTH for _ in range(MAP_HEIGHT)]

    elevation_map = [[0.0] * MAP_WIDTH for _ in range(MAP_HEIGHT)]
    moisture_map = [[0.0] * MAP_WIDTH for _ in range(MAP_HEIGHT)]

    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            dx = (x - cx) / max_dist
            dy = (y - cy) / max_dist
            dist = math.sqrt(dx * dx + dy * dy)

            n = fbm(x / ISLAND_SCALE, y / ISLAND_SCALE, WORLD_SEED, octaves=4)
            e = n * 1.15 - dist * 0.85
            elevation_map[y][x] = e

            m = fbm(x / BIOME_SCALE, y / BIOME_SCALE, WORLD_SEED + 100, octaves=3)
            moisture_map[y][x] = m

    WATER_LEVEL = 0.18
    SAND_LEVEL = 0.26
    STONE_LEVEL = 0.72

    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            e = elevation_map[y][x]
            m = moisture_map[y][x]

            if e < WATER_LEVEL:
                world[y][x] = "water"
            elif e < SAND_LEVEL:
                world[y][x] = "sand"
            elif m > STONE_LEVEL:
                world[y][x] = "stone"
            else:
                world[y][x] = "grass"

    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            if world[y][x] != "sand":
                continue
            has_water = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < MAP_WIDTH and 0 <= ny < MAP_HEIGHT:
                        if world[ny][nx] == "water":
                            has_water = True
                            break
                if has_water:
                    break
            if not has_water:
                world[y][x] = "grass"

    log("world generated")

    mob_manager = MobManager(world)
    combat_manager = CombatManager(mob_manager)
    log("mobs + combat created")

    # =======================
    # АНИМАЦИИ ИГРОКА
    # =======================

    BASE_DIR = Path(resource_path("."))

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
    log("player frames loaded")

    # =======================
    # ИГРОК
    # =======================

    player_x = cx * TILE_SIZE
    player_y = cy * TILE_SIZE

    if world[int(cy)][int(cx)] == "water":
        for r in range(1, 100):
            found = False
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    nx = int(cx) + dx
                    ny = int(cy) + dy
                    if 0 <= nx < MAP_WIDTH and 0 <= ny < MAP_HEIGHT:
                        if world[ny][nx] != "water":
                            player_x = nx * TILE_SIZE
                            player_y = ny * TILE_SIZE
                            found = True
                            break
                if found:
                    break
            if found:
                break

    player_state = "idle"
    player_direction = "down"
    player_frame_index = 0
    player_timer = 0.0
    player_flip = False

    # =======================
    # УДАР СЛАВЫ
    # =======================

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
            target_h = PLAYER_FRAME_HEIGHT
            target_w = max(1, int(
                damage_image.get_width() * (target_h / damage_image.get_height())
            ))
            damage_image = pygame.transform.scale(damage_image, (target_w, target_h))
        except pygame.error as e:
            print(f"[damage] Не удалось загрузить спрайт: {e}")
    else:
        print(f"[damage] Нет файла спрайта: {DAMAGE_IMAGE_PATH}")

    attack_active = False
    attack_timer = 0.0
    ATTACK_DURATION = 2.0
    ATTACK_COOLDOWN = 2.0
    attack_cooldown_timer = 0.0
    attack_angle = 0.0
    ATTACK_FADE_TIME = 0.4

    camera_x = 0
    camera_y = 0

    # =======================
    # Загрузка деревьев
    # =======================

    TREE_DIR = Path(__file__).parent / "textures dereva i drygie"
    if not TREE_DIR.exists():
        TREE_DIR = Path(resource_path("textures dereva i drygie"))

    TREE_TARGET_HEIGHT = int(TILE_SIZE * 7)
    # Коллизия ТОЛЬКО по стволу (крона визуальная)
    TREE_COLLISION_RADIUS = TILE_SIZE * 0.22

    tree_images = []

    for filename in ["trees_1.png", "trees_2.png", "trees_3.png"]:
        path = TREE_DIR / filename

        if not path.exists():
            print(f"[trees] Нет файла: {path}")
            continue

        try:
            image = pygame.image.load(str(path)).convert_alpha()

            w, h = image.get_size()
            scale = TREE_TARGET_HEIGHT / h
            new_w = max(1, int(w * scale))
            new_h = max(1, int(h * scale))
            image = pygame.transform.scale(image, (new_w, new_h))

            tree_images.append(image)
        except pygame.error as e:
            print(f"[trees] Не удалось загрузить {path}: {e}")

    if not tree_images:
        print("[trees] Спрайты деревьев не найдены — используется заглушка")
        placeholder = pygame.Surface(
            (TILE_SIZE * 2, TREE_TARGET_HEIGHT), pygame.SRCALPHA
        )
        pygame.draw.rect(
            placeholder, (80, 160, 80),
            (TILE_SIZE // 2, 0, TILE_SIZE, TREE_TARGET_HEIGHT - TILE_SIZE * 2)
        )
        pygame.draw.rect(
            placeholder, (110, 70, 40),
            (TILE_SIZE - 8, TREE_TARGET_HEIGHT - TILE_SIZE * 2, 16, TILE_SIZE * 2)
        )
        tree_images.append(placeholder)

    # =======================
    # ГЕНЕРАЦИЯ ДЕРЕВЬЕВ
    # =======================

    tree_rng = random.Random(WORLD_SEED)

    trees = []

    TREE_CHANCE = 0.045
    TREE_MIN_DISTANCE = TILE_SIZE * 2

    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            if world[y][x] != "grass":
                continue

            if tree_rng.random() > TREE_CHANCE:
                continue

            tree_x = x * TILE_SIZE + TILE_SIZE // 2
            tree_y = y * TILE_SIZE + TILE_SIZE // 2

            too_close = False
            for tree in trees:
                distance = math.hypot(
                    tree["x"] - tree_x,
                    tree["y"] - tree_y
                )
                if distance < TREE_MIN_DISTANCE:
                    too_close = True
                    break

            if too_close:
                continue

            tree_image = tree_rng.choice(tree_images)

            trees.append({
                "x": tree_x,
                "y": tree_y,
                "image": tree_image,
                "radius": TREE_COLLISION_RADIUS
            })

    log(f"trees generated: {len(trees)}")

    # =======================
    # ПРОВЕРКА ВОДЫ И ПРЕПЯТСТВИЙ
    # =======================

    PLAYER_COLLISION_RADIUS = TILE_SIZE * 0.30

    def is_walkable_player(px, py):
        tile_x = int(px // TILE_SIZE)
        tile_y = int(py // TILE_SIZE)
        if not (0 <= tile_x < MAP_WIDTH and 0 <= tile_y < MAP_HEIGHT):
            return False
        if world[tile_y][tile_x] == "water":
            return False

        for tree in trees:
            if math.hypot(px - tree["x"], py - tree["y"]) < (
                tree["radius"] + PLAYER_COLLISION_RADIUS
            ):
                return False

        if mob_manager is not None:
            for mob in mob_manager.mobs:
                if not mob.alive:
                    continue
                mob_radius = 12
                if math.hypot(px - mob.x, py - mob.y) < (
                    mob_radius + PLAYER_COLLISION_RADIUS
                ):
                    return False

        return True

    # =======================
    # ОТРИСОВКА
    # =======================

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

    def draw_player():
        if attack_active:
            return

        frames = player_frames[(player_state, player_direction)]
        img = frames[player_frame_index % len(frames)]

        if player_flip:
            img = pygame.transform.flip(img, True, False)

        screen_x = int(player_x - camera_x - PLAYER_FRAME_WIDTH // 2)
        screen_y = int(player_y - camera_y - PLAYER_FRAME_HEIGHT)

        screen.blit(img, (screen_x, screen_y))

    def draw_attack():
        if not attack_active or damage_image is None:
            return

        screen_x = int(player_x - camera_x)
        screen_y = int(player_y - camera_y)

        image = damage_image

        if math.cos(math.radians(attack_angle)) < 0:
            image = pygame.transform.flip(image, True, False)

        if attack_timer < ATTACK_FADE_TIME:
            alpha = int(255 * (attack_timer / ATTACK_FADE_TIME))
            alpha = max(0, min(255, alpha))
            image = image.copy()
            image.set_alpha(alpha)

        rect = image.get_rect(midbottom=(screen_x, screen_y))
        screen.blit(image, rect)

    def draw_scene():
        """Единая отрисовка с сортировкой по Y (снизу вверх)."""
        drawables = []

        # Деревья
        for tree in trees:
            drawables.append((tree["y"], "tree", tree))

        # Мобы
        for mob in mob_manager.mobs:
            if mob.alive:
                drawables.append((mob.y, "mob", mob))

        # Игрок
        drawables.append((player_y, "player", None))

        # Сортировка: кто ниже по Y, тот рисуется позже (поверх)
        drawables.sort(key=lambda item: item[0])

        for _, kind, obj in drawables:
            if kind == "tree":
                image = obj["image"]
                sx = int(obj["x"] - camera_x)
                sy = int(obj["y"] - camera_y)
                rect = image.get_rect(midbottom=(sx, sy))
                screen.blit(image, rect)

            elif kind == "mob":
                mob = obj
                screen_x = int(mob.x - camera_x)
                screen_y = int(mob.y - camera_y)

                if mob.mob_type == "hostile":
                    screen_y += int(math.sin(mob.float_phase) * 14.0)
                    screen_x += int(math.sin(mob.float_phase * 1.7) * 6.0)

                frames = mob.get_frames()
                if frames:
                    image = frames[mob.anim_frame % len(frames)]
                    flip = (
                        mob.facing < 0 if mob.mob_type == "peaceful"
                        else mob.facing > 0
                    )
                    if flip:
                        image = pygame.transform.flip(image, True, False)
                    texture_rect = image.get_rect(center=(screen_x, screen_y))
                    screen.blit(image, texture_rect)

            elif kind == "player":
                draw_player()

    log("enter main loop")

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

                    if combat_manager is not None:
                        combat_manager.player_attack(
                            event.pos,
                            camera_x,
                            camera_y,
                            player_x,
                            player_y
                        )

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

        move_x = dx * PLAYER_SPEED * dt
        move_y = dy * PLAYER_SPEED * dt

        new_x = player_x + move_x
        new_y = player_y + move_y

        new_x = max(0, min(new_x, MAP_WIDTH * TILE_SIZE))
        new_y = max(0, min(new_y, MAP_HEIGHT * TILE_SIZE))

        if is_walkable_player(new_x, player_y):
            player_x = new_x
        if is_walkable_player(player_x, new_y):
            player_y = new_y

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

        player_flip = (player_direction == "right")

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

        mob_manager.update(dt, player_x, player_y)
        combat_manager.update(dt, player_x, player_y)

        screen.fill((30, 80, 120))

        draw_world()
        draw_scene()

        combat_manager.draw(screen, camera_x, camera_y)
        draw_attack()
        mob_manager.draw_player_health(screen)

        pygame.display.flip()

    log("=== run_game end ===")
    pygame.quit()


# ура Деревья


if __name__ == "__main__":
    run_game()
