import math
import random
import re
import os
import sys
from pathlib import Path

import pygame

from health import Health


# ============================================================
# НАСТРОЙКИ МОБОВ
# ============================================================

TILE_SIZE = 64  # Размер одного блока в вашем main.py

SPAWN_RADIUS = 15 * TILE_SIZE       # Мобы появляются не дальше 15 блоков
DESPAWN_RADIUS = 20 * TILE_SIZE     # Удаляются, если игрок дальше 20 блоков
MIN_SPAWN_DISTANCE = 4 * TILE_SIZE  # Не появляются прямо рядом с игроком

MAX_MOBS = 8                       # Максимальное количество мобов одновременно
SPAWN_INTERVAL = 5.0               # Проверка появления каждые 5 секунд

HOSTILE_DETECT_RADIUS = 7 * TILE_SIZE
PLAYER_ATTACK_RADIUS = 1.5 * TILE_SIZE

PLAYER_MAX_HEALTH = 100
PLAYER_DAMAGE = 10

HOSTILE_MAX_HEALTH = 60
PEACEFUL_MAX_HEALTH = 30
HOSTILE_DAMAGE = 8

MOB_SIZE = 24                     # Размер коллизионной области моба


# ============================================================
# ЗВУКИ МОБОВ — ВСТАВЬТЕ ПУТИ К СВОИМ ФАЙЛАМ ЗДЕСЬ
# Оставьте None, если звук пока не готов.
# ============================================================

SOUND_PATHS = {
    "hostile_hit": None,
    "peaceful_hit": None,
    "hostile_idle": None,
    "peaceful_idle": None,
}


# ============================================================
# ТЕКСТУРЫ МОБОВ
# ============================================================

def resource_path(relative_path):
    """Возвращает абсолютный путь к ресурсу, работает и в .exe, и при запуске .py"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


TEXTURE_DIR = Path(resource_path("."))

MOB_ANIM_FOLDERS = {
    "hostile": {
        "idle": "Eduard",
        "walk": "Eduard",
    },
    "peaceful": {
        "idle": "Chicken_Idle",
        "walk": "Chicken_Walk",
    },
}

MOB_SPRITE_SIZE = MOB_SIZE * 2
MOB_ANIM_SPEED = 8.0


# ============================================================
# ЗАГРУЗКА ЗВУКОВ
# ============================================================

def load_sounds():
    """Загружает звуки. Отсутствующие или неуказанные файлы пропускаются."""
    sounds = {}
    base_dir = Path(resource_path("."))

    for sound_name, sound_path in SOUND_PATHS.items():
        if sound_path is None:
            sounds[sound_name] = None
            continue

        path = base_dir / sound_path

        try:
            if path.exists() and pygame.mixer.get_init():
                sounds[sound_name] = pygame.mixer.Sound(str(path))
            else:
                print(f"[MOBS] Звук не найден или mixer не запущен: {path}")
                sounds[sound_name] = None
        except pygame.error as error:
            print(f"[MOBS] Не удалось загрузить звук {path}: {error}")
            sounds[sound_name] = None

    return sounds


# ============================================================
# ЗАГРУЗКА ТЕКСТУР И АНИМАЦИЙ
# ============================================================

def natural_key(path):
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", path.stem)
    ]


def list_pngs(folder_name):
    folder = TEXTURE_DIR / folder_name
    if not folder.exists():
        return []
    files = sorted(folder.glob("*.png"), key=natural_key)
    return files


def load_scaled_image(path):
    image = pygame.image.load(str(path)).convert_alpha()
    return pygame.transform.scale(image, (MOB_SPRITE_SIZE, MOB_SPRITE_SIZE))


def load_textures():
    """
    Загружает кадры анимаций для мобов.
    Возвращает словарь:
        textures[mob_type][state] = [кадр, кадр, ...]
    """
    textures = {}

    for mob_type, states in MOB_ANIM_FOLDERS.items():
        textures[mob_type] = {}
        for state, folder_name in states.items():
            files = list_pngs(folder_name)
            if not files:
                print(f"[MOBS] Нет png в папке: {TEXTURE_DIR / folder_name}")
                textures[mob_type][state] = []
                continue

            frames = []
            for f in files:
                try:
                    frames.append(load_scaled_image(f))
                except (pygame.error, FileNotFoundError) as error:
                    print(f"[MOBS] Не удалось загрузить {f}: {error}")
            textures[mob_type][state] = frames

    return textures


# ============================================================
# КЛАСС ОДНОГО МОБА
# ============================================================

class Mob:

    def __init__(self, x, y, mob_type):
        self.x = float(x)
        self.y = float(y)
        self.mob_type = mob_type

        self.speed = 105 if mob_type == "hostile" else 65

        max_health = (
            HOSTILE_MAX_HEALTH if mob_type == "hostile"
            else PEACEFUL_MAX_HEALTH
        )
        self.health_component = Health(max_health)

        self.wander_timer = 0.0
        self.ambient_timer = random.uniform(3.0, 8.0)

        self.target_x = self.x
        self.target_y = self.y

        self.direction_x = 0.0
        self.direction_y = 0.0

        self.facing = 1

        self.state = "idle"
        self.anim_timer = 0.0
        self.anim_frame = 0

        self._frames = {}

        self.choose_new_direction()

    @property
    def health(self):
        return self.health_component.current

    @health.setter
    def health(self, value):
        self.health_component.current = max(0, min(
            self.health_component.max_health, value
        ))

    @property
    def max_health(self):
        return self.health_component.max_health

    @property
    def alive(self):
        return self.health_component.alive

    @alive.setter
    def alive(self, value):
        if not value:
            self.health_component.current = 0

    def choose_new_direction(self):
        angle = random.uniform(0, math.tau)
        self.direction_x = math.cos(angle)
        self.direction_y = math.sin(angle)

        self.wander_timer = random.uniform(1.0, 3.5)

    def get_distance(self, x, y):
        return math.hypot(self.x - x, self.y - y)

    def get_rect(self):
        return pygame.Rect(
            int(self.x - MOB_SIZE / 2),
            int(self.y - MOB_SIZE / 2),
            MOB_SIZE,
            MOB_SIZE
        )

    def update_facing(self, dx):
        if dx > 0.01:
            self.facing = 1
        elif dx < -0.01:
            self.facing = -1

    def move(self, dx, dy, dt, manager):
        if dx == 0 and dy == 0:
            return False

        length = math.hypot(dx, dy)
        if length == 0:
            return False

        dx /= length
        dy /= length

        distance = self.speed * dt

        if manager.can_move(self.x + dx * distance, self.y):
            self.x += dx * distance
            moved_x = True
        else:
            moved_x = False

        if manager.can_move(self.x, self.y + dy * distance):
            self.y += dy * distance
            moved_y = True
        else:
            moved_y = False

        if moved_x or moved_y:
            self.update_facing(dx)
            return True

        alternatives = [
            (dx, -dy),
            (-dx, dy),
            (-dy, dx),
            (dy, -dx),
            (1, 0), (-1, 0), (0, 1), (0, -1)
        ]

        for alt_x, alt_y in alternatives:
            alt_length = math.hypot(alt_x, alt_y)
            if alt_length == 0:
                continue

            alt_x /= alt_length
            alt_y /= alt_length

            new_x = self.x + alt_x * distance
            new_y = self.y + alt_y * distance

            if manager.can_move(new_x, new_y):
                self.x = new_x
                self.y = new_y
                self.update_facing(alt_x)
                return True

        return False

    def update_animation(self, dt, moving):
        if self.mob_type == "hostile":
            self.state = "idle"
            self.anim_frame = 0
            return

        self.state = "walk" if moving else "idle"

        frames = self.get_frames()
        if not frames:
            return

        self.anim_timer += dt
        step = 1.0 / MOB_ANIM_SPEED
        while self.anim_timer >= step:
            self.anim_timer -= step
            self.anim_frame = (self.anim_frame + 1) % len(frames)

    def get_frames(self):
        return self._frames.get(self.state, [])

    def update(self, dt, manager, player_x, player_y):
        if not self.alive:
            return

        self.ambient_timer -= dt

        if self.ambient_timer <= 0:
            sound_name = (
                "hostile_idle" if self.mob_type == "hostile"
                else "peaceful_idle"
            )
            manager.play_sound(sound_name)
            self.ambient_timer = random.uniform(7.0, 13.0)

        distance = self.get_distance(player_x, player_y)

        moved = False

        if self.mob_type == "hostile":

            if distance <= HOSTILE_DETECT_RADIUS:
                dx = player_x - self.x
                dy = player_y - self.y
                moved = self.move(dx, dy, dt, manager)
            else:
                self.wander_timer -= dt
                if self.wander_timer <= 0:
                    self.choose_new_direction()
                moved = self.move(
                    self.direction_x,
                    self.direction_y,
                    dt,
                    manager
                )
        else:
            self.wander_timer -= dt
            if self.wander_timer <= 0:
                self.choose_new_direction()
            moved = self.move(
                self.direction_x,
                self.direction_y,
                dt,
                manager
            )

        self.update_animation(dt, moved)


# ============================================================
# МЕНЕДЖЕР МОБОВ
# ============================================================

class MobManager:

    def __init__(self, world, player_health=PLAYER_MAX_HEALTH):
        self.world = world
        self.map_height = len(world)
        self.map_width = len(world[0]) if world else 0

        self.mobs = []
        self.spawn_timer = SPAWN_INTERVAL

        self.player_health_component = Health(PLAYER_MAX_HEALTH)
        self.player_health_component.current = max(
            0, min(PLAYER_MAX_HEALTH, player_health)
        )

        self.sounds = load_sounds()
        self.textures = load_textures()

    @property
    def player_health(self):
        return self.player_health_component.current

    @player_health.setter
    def player_health(self, value):
        self.player_health_component.current = max(0, min(
            self.player_health_component.max_health, value
        ))

    @property
    def player_max_health(self):
        return self.player_health_component.max_health

    def play_sound(self, sound_name):
        sound = self.sounds.get(sound_name)
        if sound is not None:
            sound.play()

    def damage_player(self, damage):
        if self.player_health <= 0:
            return

        actual_damage = self.player_health_component.take_damage(damage)
        self.play_sound("player_hit")
        print(
            f"Игрок получил {actual_damage} урона. "
            f"HP: {self.player_health}"
        )

    def heal_player(self, amount):
        self.player_health_component.heal(amount)

    def is_walkable(self, world_x, world_y):
        tile_x = int(world_x // TILE_SIZE)
        tile_y = int(world_y // TILE_SIZE)

        if not (0 <= tile_x < self.map_width):
            return False
        if not (0 <= tile_y < self.map_height):
            return False

        return self.world[tile_y][tile_x] != "water"

    def can_move(self, x, y):
        half = MOB_SIZE / 2 - 2

        points = [
            (x - half, y - half),
            (x + half, y - half),
            (x - half, y + half),
            (x + half, y + half),
            (x, y)
        ]

        return all(self.is_walkable(px, py) for px, py in points)

    def find_spawn_position(self, player_x, player_y):
        for _ in range(50):
            angle = random.uniform(0, math.tau)
            distance = random.uniform(
                MIN_SPAWN_DISTANCE,
                SPAWN_RADIUS
            )

            x = player_x + math.cos(angle) * distance
            y = player_y + math.sin(angle) * distance

            if self.can_move(x, y):
                return x, y

        return None

    def spawn_mob(self, player_x, player_y, mob_type=None):
        if len(self.mobs) >= MAX_MOBS:
            return False

        position = self.find_spawn_position(player_x, player_y)
        if position is None:
            return False

        if mob_type is None:
            mob_type = random.choices(
                ["peaceful", "hostile"],
                weights=[75, 25],
                k=1
            )[0]

        mob = Mob(position[0], position[1], mob_type)
        mob._frames = self.textures.get(mob_type, {})
        self.mobs.append(mob)
        return True

    def remove_far_mobs(self, player_x, player_y):
        self.mobs = [
            mob for mob in self.mobs
            if mob.get_distance(player_x, player_y) <= DESPAWN_RADIUS
        ]

    def update(self, dt, player_x, player_y):
        self.remove_far_mobs(player_x, player_y)

        self.spawn_timer -= dt

        if self.spawn_timer <= 0:
            if len(self.mobs) < MAX_MOBS:
                self.spawn_mob(player_x, player_y)

            self.spawn_timer = SPAWN_INTERVAL

        for mob in self.mobs:
            mob.update(dt, self, player_x, player_y)

        self.mobs = [mob for mob in self.mobs if mob.alive]

    def draw(self, screen, camera_x, camera_y):
        for mob in self.mobs:
            if not mob.alive:
                continue

            screen_x = int(mob.x - camera_x)
            screen_y = int(mob.y - camera_y)

            frames = mob.get_frames()

            if frames:
                image = frames[mob.anim_frame % len(frames)]

                flip = False
                if mob.mob_type == "peaceful":
                    flip = (mob.facing < 0)
                else:
                    flip = (mob.facing > 0)

                if flip:
                    image = pygame.transform.flip(image, True, False)

                texture_rect = image.get_rect(
                    center=(screen_x, screen_y)
                )
                screen.blit(image, texture_rect)
            else:
                color = (
                    (190, 55, 55) if mob.mob_type == "hostile"
                    else (235, 225, 175)
                )
                pygame.draw.circle(
                    screen, color, (screen_x, screen_y), MOB_SIZE // 2
                )

            if mob.health < mob.max_health:
                bar_width = 34
                bar_height = 5
                bar_x = screen_x - bar_width // 2
                bar_y = screen_y - MOB_SIZE // 2 - 10

                pygame.draw.rect(
                    screen, (70, 30, 30),
                    (bar_x, bar_y, bar_width, bar_height)
                )

                health_width = int(
                    bar_width * mob.health / mob.max_health
                )

                pygame.draw.rect(
                    screen, (50, 210, 70),
                    (bar_x, bar_y, health_width, bar_height)
                )

    def draw_player_health(self, screen, x=20, y=20):
        font = pygame.font.Font(resource_path("arial.ttf"), 24)
        text = font.render(
            f"HP: {self.player_health}/{self.player_max_health}",
            True,
            (255, 255, 255)
        )
        screen.blit(text, (x, y))
