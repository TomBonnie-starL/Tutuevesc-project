"""Боевая система: атаки игрока, выстрелы мобов и попадания."""
import math
from pathlib import Path

import pygame

from mobs import (
    TILE_SIZE, MOB_SIZE, HOSTILE_DETECT_RADIUS,
    PLAYER_ATTACK_RADIUS, PLAYER_DAMAGE, HOSTILE_DAMAGE,
)

# ---------------- НАСТРОЙКИ БОЯ ----------------
HOSTILE_SHOT_COOLDOWN = 1.8   # Пауза между выстрелами, секунды
PROJECTILE_SPEED = 260        # Скорость снаряда, пикселей в секунду
PROJECTILE_RADIUS = 7         # Размер снаряда
PROJECTILE_LIFETIME = 3.0     # Максимальное время жизни снаряда
PLAYER_HIT_RADIUS = 18        # Радиус проверки попадания в игрока

# Укажи пути относительно папки, где лежит combat.py.
SOUND_PATHS = {
    "player_attack": None,   # Например: "sounds/combat/player_attack.wav"
    "projectile_hit": None,  # Например: "sounds/combat/projectile_hit.wav"
}

TEXTURE_PATHS = {
    "hostile_projectile": None,  # Например: "textures/projectiles/hostile.png"
}


def _load_assets(paths, sound=False):
    assets = {}
    base = Path(__file__).parent
    for name, relative_path in paths.items():
        if not relative_path:
            assets[name] = None
            continue
        path = base / relative_path
        try:
            if not path.is_file():
                print(f"[COMBAT] Файл не найден: {path}")
                assets[name] = None
            elif sound:
                assets[name] = pygame.mixer.Sound(str(path)) if pygame.mixer.get_init() else None
            else:
                assets[name] = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, OSError) as error:
            print(f"[COMBAT] Не удалось загрузить {path}: {error}")
            assets[name] = None
    return assets


class Projectile:
    def __init__(self, x, y, dx, dy, damage):
        self.x = float(x)
        self.y = float(y)
        length = math.hypot(dx, dy) or 1
        self.dx = dx / length
        self.dy = dy / length
        self.damage = damage
        self.life = PROJECTILE_LIFETIME

    def update(self, dt):
        self.x += self.dx * PROJECTILE_SPEED * dt
        self.y += self.dy * PROJECTILE_SPEED * dt
        self.life -= dt


class CombatManager:
    """Создаётся один раз после MobManager и обновляется каждый кадр."""
    def __init__(self, mob_manager):
        self.mob_manager = mob_manager
        self.projectiles = []
        self.shoot_timers = {}
        self.sounds = _load_assets(SOUND_PATHS, sound=True)
        self.textures = _load_assets(TEXTURE_PATHS)

    def play_sound(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def player_attack(self, screen_pos, camera_x, camera_y, player_x, player_y):
        """Атака по мобу под курсором в пределах 1.5 блоков."""
        wx = screen_pos[0] + camera_x
        wy = screen_pos[1] + camera_y
        target = None
        nearest = float("inf")
        for mob in self.mob_manager.mobs:
            if not mob.alive:
                continue
            pd = mob.get_distance(player_x, player_y)
            md = mob.get_distance(wx, wy)
            if pd <= PLAYER_ATTACK_RADIUS and md <= TILE_SIZE * 0.8 and md < nearest:
                target, nearest = mob, md
        if target is None:
            return False
        target.health_component.take_damage(PLAYER_DAMAGE)
        self.mob_manager.play_sound("hostile_hit" if target.mob_type == "hostile" else "peaceful_hit")
        self.play_sound("player_attack")
        return True

    def _fire_at_player(self, mob, player_x, player_y):
        dx = player_x - mob.x
        dy = player_y - mob.y
        self.projectiles.append(Projectile(mob.x, mob.y, dx, dy, HOSTILE_DAMAGE))

    def update(self, dt, player_x, player_y):
        """Враждебные мобы стреляют по текущей позиции игрока; снаряд дальше летит прямо."""
        alive_ids = set()
        for mob in self.mob_manager.mobs:
            if mob.mob_type != "hostile" or not mob.alive:
                continue
            key = id(mob)
            alive_ids.add(key)
            timer = max(0.0, self.shoot_timers.get(key, 0.0) - dt)
            distance = mob.get_distance(player_x, player_y)
            if distance <= HOSTILE_DETECT_RADIUS and timer <= 0:
                self._fire_at_player(mob, player_x, player_y)
                timer = HOSTILE_SHOT_COOLDOWN
            self.shoot_timers[key] = timer

        self.shoot_timers = {k: v for k, v in self.shoot_timers.items() if k in alive_ids}

        for shot in self.projectiles:
            shot.update(dt)
            if math.hypot(shot.x - player_x, shot.y - player_y) <= PLAYER_HIT_RADIUS + PROJECTILE_RADIUS:
                self.mob_manager.damage_player(shot.damage)
                self.play_sound("projectile_hit")
                shot.life = 0
            elif not self.mob_manager.is_walkable(shot.x, shot.y):
                shot.life = 0
        self.projectiles = [p for p in self.projectiles if p.life > 0]

    def draw(self, screen, camera_x, camera_y):
        texture = self.textures.get("hostile_projectile")
        for shot in self.projectiles:
            x, y = int(shot.x - camera_x), int(shot.y - camera_y)
            if texture:
                rect = texture.get_rect(center=(x, y))
                screen.blit(texture, rect)
            else:
                pygame.draw.circle(screen, (245, 135, 45), (x, y), PROJECTILE_RADIUS)
