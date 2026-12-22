import math
import random
import re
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

SOUND_PATHS = {
    # Звук враждебного моба при получении урона:
    "hostile_hit": None,  # Например: "sounds/mobs/hostile_hit.wav"

    # Звук мирного моба при получении урона:
    "peaceful_hit": None,  # Например: "sounds/mobs/peaceful_hit.wav"

    # Базовый/обычный звук враждебного моба:
    "hostile_idle": None,  # Например: "sounds/mobs/hostile_idle.wav"

    # Базовый/обычный звук мирного моба:
    "peaceful_idle": None,  # Например: "sounds/mobs/peaceful_idle.wav"
}


# ============================================================
# ТЕКСТУРЫ МОБОВ
# ============================================================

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

# Размер, до которого масштабируется спрайт моба.
MOB_SPRITE_SIZE = MOB_SIZE * 2

# Скорость анимации ходьбы (кадров в секунду).
MOB_ANIM_SPEED = 8.0


# ============================================================
# ЗАГРУЗКА ЗВУКОВ
# ============================================================


def load_sounds():
    """Загружает звуки. Отсутствующие или неуказанные файлы пропускаются."""
    sounds = {}
    base_dir = Path(__file__).parent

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
        self.mob_type = mob_type  # "hostile" или "peaceful"

        self.speed = 105 if mob_type == "hostile" else 65

        max_health = (
            HOSTILE_MAX_HEALTH if mob_type == "hostile"
            else PEACEFUL_MAX_HEALTH
        )
        self.health_component = Health(max_health)

        # Таймер атаки и случайного перемещения
        self.wander_timer = 0.0
        self.ambient_timer = random.uniform(3.0, 8.0)

        # Точка, к которой моб пытается подойти
        self.target_x = self.x
        self.target_y = self.y

        # Направление движения
        self.direction_x = 0.0
        self.direction_y = 0.0

        # Направление взгляда: 1 — вправо, -1 — влево.
        # В спрайте курица смотрит направо, Эдуард — налево.
        self.facing = 1

        # Анимация
        self.state = "idle"
        self.anim_timer = 0.0
        self.anim_frame = 0

        # Небольшое случайное смещение, чтобы мобы не двигались одинаково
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
        """Выбирает случайное направление для свободного перемещения."""
        angle = random.uniform(0, math.tau)
        self.direction_x = math.cos(angle)
        self.direction_y = math.sin(angle)

        self.wander_timer = random.uniform(1.0, 3.5)

    def get_distance(self, x, y):
        return math.hypot(self.x - x, self.y - y)

    def get_rect(self):
        """Небольшой прямоугольник для проверки столкновений с водой."""
        return pygame.Rect(
            int(self.x - MOB_SIZE / 2),
            int(self.y - MOB_SIZE / 2),
            MOB_SIZE,
            MOB_SIZE
        )

    def update_facing(self, dx):
        """Обновляет направление взгляда по горизонтальной составляющей."""
        if dx > 0.01:
            self.facing = 1
        elif dx < -0.01:
            self.facing = -1

    def move(self, dx, dy, dt, manager):
        """Пробует переместиться. Если путь перекрыт, ищет свободное направление."""
        if dx == 0 and dy == 0:
            return False

        length = math.hypot(dx, dy)
        if length == 0:
            return False

        dx /= length
        dy /= length

        distance = self.speed * dt

        # Сначала пробуем нужное направление.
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

        # Если упёрлись в препятствие, пробуем направления вокруг.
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
        """Обновляет состояние и кадр анимации."""
        # Эдуард всегда «летит»: используем одно состояние.
        if self.mob_type == "hostile":
            self.state = "idle"
            self.anim_frame = 0
            return

        # Курица: idle, когда стоит; walk, когда движется.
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
        """Обновляет поведение моба."""
        if not self.alive:
            return

        self.ambient_timer -= dt

        # Периодический обычный звук моба.
        if self.ambient_timer <= 0:
            sound_name = (
                "hostile_idle" if self.mob_type == "hostile"
                else "peaceful_idle"
            )
            manager.play_sound(sound_name)
            self.ambient_timer = random.uniform(7.0, 13.0)

        distance = self.get_distance(player_x, player_y)

        moved = False

        # ---------------- ВРАЖДЕБНЫЙ МОБ ----------------
        if self.mob_type == "hostile":

            if distance <= HOSTILE_DETECT_RADIUS:
                # Игрок замечен: моб идёт прямо к нему.
                dx = player_x - self.x
                dy = player_y - self.y

                # Моб сближается с игроком; стрельбой занимается combat.py.
                moved = self.move(dx, dy, dt, manager)

            else:
                # Игрок далеко: моб спокойно бродит.
                self.wander_timer -= dt

                if self.wander_timer <= 0:
                    self.choose_new_direction()

                moved = self.move(
                    self.direction_x,
                    self.direction_y,
                    dt,
                    manager
                )

        # ---------------- МИРНЫЙ МОБ ----------------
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
        """
        world — двумерный список карты из main.py.
        player_health — начальное здоровье игрока.
        """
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

    # --------------------------------------------------------
    # ЗВУКИ И ЗДОРОВЬЕ ИГРОКА
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # ПРОВЕРКА КАРТЫ И СТОЛКНОВЕНИЙ
    # --------------------------------------------------------

    def is_walkable(self, world_x, world_y):
        """Вода и выход за карту считаются непроходимыми."""
        tile_x = int(world_x // TILE_SIZE)
        tile_y = int(world_y // TILE_SIZE)

        if not (0 <= tile_x < self.map_width):
            return False
        if not (0 <= tile_y < self.map_height):
            return False

        return self.world[tile_y][tile_x] != "water"

    def can_move(self, x, y):
        """Проверяет несколько точек вокруг моба, чтобы он не заходил в воду."""
        half = MOB_SIZE / 2 - 2

        points = [
            (x - half, y - half),
            (x + half, y - half),
            (x - half, y + half),
            (x + half, y + half),
            (x, y)
        ]

        return all(self.is_walkable(px, py) for px, py in points)

    # --------------------------------------------------------
    # ПОЯВЛЕНИЕ МОБОВ
    # --------------------------------------------------------

    def find_spawn_position(self, player_x, player_y):
        """Ищет случайную точку на суше в радиусе 15 блоков."""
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
        # Привязываем кадры анимации из менеджера.
        mob._frames = self.textures.get(mob_type, {})
        self.mobs.append(mob)
        return True

    # --------------------------------------------------------
    # УДАЛЕНИЕ ДАЛЁКИХ МОБОВ
    # --------------------------------------------------------

    def remove_far_mobs(self, player_x, player_y):
        self.mobs = [
            mob for mob in self.mobs
            if mob.get_distance(player_x, player_y) <= DESPAWN_RADIUS
        ]

    # --------------------------------------------------------
    # ОБНОВЛЕНИЕ ВСЕХ МОБОВ
    # --------------------------------------------------------

    def update(self, dt, player_x, player_y):
        """Вызывать один раз за кадр из основного игрового цикла."""

        # Удаляем мобов, которые далеко ушли от игрока.
        self.remove_far_mobs(player_x, player_y)

        # Таймер появления новых мобов.
        self.spawn_timer -= dt

        if self.spawn_timer <= 0:
            if len(self.mobs) < MAX_MOBS:
                self.spawn_mob(player_x, player_y)

            self.spawn_timer = SPAWN_INTERVAL

        # Обновляем поведение существующих мобов.
        for mob in self.mobs:
            mob.update(dt, self, player_x, player_y)

        # Убираем погибших мобов.
        self.mobs = [mob for mob in self.mobs if mob.alive]

    # --------------------------------------------------------
    # ОТРИСОВКА МОБОВ И ПОЛОСОК ЗДОРОВЬЯ
    # --------------------------------------------------------

    def draw(self, screen, camera_x, camera_y):
        for mob in self.mobs:
            if not mob.alive:
                continue

            screen_x = int(mob.x - camera_x)
            screen_y = int(mob.y - camera_y)

            frames = mob.get_frames()

            if frames:
                image = frames[mob.anim_frame % len(frames)]

                # Горизонтальное отражение:
                # Курица смотрит направо в спрайте,
                # Эдуард смотрит налево в спрайте.
                flip = False
                if mob.mob_type == "peaceful":
                    # Курица: если идёт влево — отражаем.
                    flip = (mob.facing < 0)
                else:
                    # Эдуард: если идёт вправо — отражаем.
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

            # Полоска здоровья показывается, если моб ранен.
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
        """Простое отображение здоровья игрока."""
        font = pygame.font.SysFont("arial", 24)
        text = font.render(
            f"HP: {self.player_health}/{self.player_max_health}",
            True,
            (255, 255, 255)
        )
        screen.blit(text, (x, y))
