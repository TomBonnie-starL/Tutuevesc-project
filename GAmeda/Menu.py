import pygame
import random
import sys
import math
import os
import traceback
from pathlib import Path

from main import run_game

pygame.init()

# -------------- ПУТИ К РЕСУРСАМ ---------------

def resource_path(relative_path):
    """Возвращает абсолютный путь к ресурсу, работает и в .exe, и при запуске .py"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# -------------- МЕНЮ ---------------

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Alconautia")

# --- безопасная загрузка фона ---
bg_path = resource_path("images/background.png")
if os.path.exists(bg_path):
    background = pygame.image.load(bg_path)
    background = pygame.transform.scale(background, (WIDTH, HEIGHT))
else:
    print(f"[MENU] Нет фона: {bg_path}")
    background = pygame.Surface((WIDTH, HEIGHT))
    background.fill((20, 30, 60))

# --- безопасная инициализация музыки ---
if not pygame.mixer.get_init():
    pygame.mixer.init()

music_path = resource_path("sounds/menu_music.mp3")
if os.path.exists(music_path):
    pygame.mixer.music.load(music_path)
    pygame.mixer.music.set_volume(0.3)
    pygame.mixer.music.play(-1)
else:
    print(f"[MENU] Нет музыки: {music_path}")

click_path = resource_path("sounds/button_click.mp3")
if os.path.exists(click_path):
    button_click_sound = pygame.mixer.Sound(click_path)
    button_click_sound.set_volume(1.0)
else:
    print(f"[MENU] Нет звука кнопки: {click_path}")
    button_click_sound = None


class Button:
    def __init__(self, x, y, w, h, text, size=36):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = pygame.font.SysFont("Arial", size)
        self.timer = 0

    def draw(self):
        color = (200, 200, 200)

        if self.rect.collidepoint(pygame.mouse.get_pos()):
            color = (255, 255, 255)

        if self.timer > 0:
            color = (100, 255, 100)

        pygame.draw.rect(screen, color, self.rect, border_radius=12)
        pygame.draw.rect(screen, (50, 50, 50), self.rect, 2, border_radius=12)

        text = self.font.render(self.text, True, (30, 30, 30))
        text_rect = text.get_rect(center=self.rect.center)
        screen.blit(text, text_rect)

    def update(self):
        if self.timer > 0:
            self.timer -= 1

    def click(self, mouse_pos):
        if self.rect.collidepoint(mouse_pos):
            self.timer = 10
            if button_click_sound:
                button_click_sound.play()
            return True
        return False


class Sparkle:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(0, HEIGHT)
        self.size = random.randint(1, 3)
        self.alpha = 100
        self.speed_x = random.uniform(-0.3, 0.3)
        self.speed_y = random.uniform(-0.3, 0.3)
        self.time = random.random() * 6

    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.time += 0.05

        self.alpha = int(128 + 127 * math.sin(self.time))

        if self.x < 0:
            self.x = WIDTH
        if self.x > WIDTH:
            self.x = 0

        if self.y < 0:
            self.y = HEIGHT
        if self.y > HEIGHT:
            self.y = 0

    def draw(self):
        sparkle = pygame.Surface((self.size * 4, self.size * 4), pygame.SRCALPHA)

        pygame.draw.circle(
            sparkle,
            (255, 255, 200, self.alpha),
            (self.size * 2, self.size * 2),
            self.size
        )

        screen.blit(sparkle, (int(self.x), int(self.y)))


sparkles = []
for i in range(150):
    sparkles.append(Sparkle())

btn_w = 380
btn_h = 75
left_x = 80
start_y = HEIGHT - 480

btn_play = Button(left_x, start_y, btn_w, btn_h, "Играть", 40)
btn_settings = Button(left_x, start_y + 100, btn_w, btn_h, "Настройки", 40)
btn_exit = Button(left_x, start_y + 200, btn_w, btn_h, "Выход", 40)

btn_authors = Button(WIDTH - 160, HEIGHT - 60, 130, 40, "Авторы", 20)

buttons = [btn_play, btn_settings, btn_exit, btn_authors]

running = True
clock = pygame.time.Clock()

title_font = pygame.font.SysFont("Arial", 88, bold=True)


def run_menu():
    """Возвращает True, если нужно запустить игру, False — если выйти."""
    global running
    running = True

    # Перезапускаем музыку меню при возврате из игры
    if os.path.exists(music_path):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.3)
            pygame.mixer.music.play(-1)
        except pygame.error as e:
            print(f"[MENU] Не удалось включить музыку: {e}")

    while running:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    for btn in buttons:
                        if btn.click(mouse_pos):
                            print("Нажата кнопка:", btn.text)

                            if btn == btn_exit:
                                running = False

                            if btn == btn_play:
                                pygame.mixer.music.stop()
                                return True  # запустить игру

                            if btn == btn_settings:
                                print("Настройки")

                            if btn == btn_authors:
                                print("Авторы")

        for btn in buttons:
            btn.update()

        screen.blit(background, (0, 0))

        for sp in sparkles:
            sp.update()
            sp.draw()

        title = title_font.render("Alconautia", True, (255, 255, 255))
        screen.blit(title, (left_x, start_y - 240))

        for btn in buttons:
            btn.draw()

        pygame.display.flip()
        clock.tick(60)

    return False


# ---------------- ГЛАВНЫЙ ЦИКЛ ----------------

while True:
    want_play = run_menu()
    if not want_play:
        break

    # Запуск игры
    if getattr(sys, "frozen", False):
        log_dir = Path(sys.executable).parent
    else:
        log_dir = Path(__file__).parent

    log_file = log_dir / "error.log"

    try:
        run_game()
    except BaseException:
        error_text = traceback.format_exc()
        print(error_text)
        try:
            with open(log_file, "w", encoding="utf-8") as f:
                f.write(error_text)
        except Exception:
            pass

    # После выхода из игры — возвращаемся в меню
    # (pygame остаётся инициализированным, main.py вызывает pygame.quit(),
    #  поэтому переинициализируем при необходимости)
    pygame.init()
    if not pygame.mixer.get_init():
        pygame.mixer.init()

    # Пересоздаём экран, т.к. pygame.quit() его убил
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    WIDTH, HEIGHT = screen.get_size()

pygame.quit()
sys.exit()
