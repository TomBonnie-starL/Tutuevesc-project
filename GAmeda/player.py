import pygame
from pathlib import Path

# Папки Slava_Idle и Slava_walk 
BASE_DIR = Path(__file__).parent

# Исходный кадр уменьшаем 
FRAME_SIZE = (48, 86)
ANIM_SPEED = 0.12  # сек на кадр

class PlayerAnimator:
# Стартовая позиция
    def __init__(self, pos):
        self.x, self.y = pos
    # Скорость персонажа
        self.speed = 250

        # Сопоставление (состояние, направление) 
        self.folders = {
            ("idle", "down"):  "Slava_Idle/Front_Idle",
            ("idle", "up"):    "Slava_Idle/Back_Idle",
            ("idle", "left"):  "Slava_Idle/Side_Idle",
            ("idle", "right"): "Slava_Idle/Side_Idle",

            ("walk", "down"):  "Slava_walk/Front_Walk",
            ("walk", "up"):    "Slava_walk/Back_Walk",
            ("walk", "left"):  "Slava_walk/Side_Walk",
            ("walk", "right"): "Slava_walk/Side_Walk",
        }

        self.frames = {}
        for key, folder in self.folders.items():
            self.frames[key] = self._load_frames(BASE_DIR / folder)
# Стоит и смотрит вниз по умолчанию
        self.state = "idle"
        self.direction = "down"
        self.frame_index = 0
        self.timer = 0.0
        self.flip = False

    def _load_frames(self, folder: Path):
    # Если нетпапки - ошибка
        if not folder.exists():
            raise FileNotFoundError(f"Нет папки: {folder}")

        files = sorted(folder.glob("*.png"))
       # Если нет картинок - ошибка
        if not files:
            raise FileNotFoundError(f"В папке нет png: {folder}")

    # Пустой список, куда будем складывать готовые кадры.
        frames = []
        for f in files:
            img = pygame.image.load(str(f)).convert_alpha()
            img = pygame.transform.scale(img, FRAME_SIZE)
            frames.append(img)
        return frames

# Смена состояния и сохранение
    def set_state(self, state, direction):
        if state != self.state or direction != self.direction:
            self.state = state
            self.direction = direction
            self.frame_index = 0
            self.timer = 0.0

    def update(self, dt, dx, dy):
    # Если dx и dy равны нулю - персонаж не двигается
        if dx == 0 and dy == 0:
            state = "idle"
            direction = self.direction
        else:
            state = "walk"
            if abs(dy) >= abs(dx):
                direction = "down" if dy > 0 else "up"
            else:
                direction = "right" if dx > 0 else "left"

        self.set_state(state, direction)

        frames = self.frames[(self.state, self.direction)]
        self.timer += dt
        if self.timer >= ANIM_SPEED:
            self.timer = 0.0
            self.frame_index = (self.frame_index + 1) % len(frames)

        # Отзеркалить.
        self.flip = (self.direction == "right")

    def draw(self, screen, camera_x, camera_y):
        frames = self.frames[(self.state, self.direction)]
        img = frames[self.frame_index % len(frames)]

        if self.flip:
            img = pygame.transform.flip(img, True, False)

        screen_x = int(self.x - camera_x - img.get_width() // 2)
        screen_y = int(self.y - camera_y - img.get_height() // 2)
        screen.blit(img, (screen_x, screen_y))
