import pygame
import random
import sys
import math
import subprocess
from pathlib import Path

pygame.init()

# -------------- МЕНЮ ---------------

# Создаём окно
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)  # Полноэкранный режим
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("The Forgotten Bloom")  # Заголовок окна

# Загружаем фон
background = pygame.image.load("images/background.png")
background = pygame.transform.scale(background, (WIDTH, HEIGHT))  # Растягиваем под экран

# Загружаем и запускаем музыку
pygame.mixer.init()
pygame.mixer.music.load("sounds/menu_music.mp3")
pygame.mixer.music.set_volume(0.3)  # Громкость
pygame.mixer.music.play(-1)  # играем по кругу

# Загружаем звук нажатия кнопки
button_click_sound = pygame.mixer.Sound("sounds/button_click.mp3")
button_click_sound.set_volume(1.6)


# Класс кнопки
class Button:
    def __init__(self, x, y, w, h, text, size=36):
        self.rect = pygame.Rect(x, y, w, h)  # Прямоугольные кнопки
        self.text = text
        self.font = pygame.font.SysFont("Arial", size)
        self.timer = 0  # Таймер подсветки после нажатия

    # Обычный цвет кнопки
    def draw(self):
        color = (200, 200, 200)

        # Подсветка
        if self.rect.collidepoint(pygame.mouse.get_pos()):
            color = (255, 255, 255)

        # Зелёная подсветка
        if self.timer > 0:
            color = (100, 255, 100)

        pygame.draw.rect(screen, color, self.rect, border_radius=12)  # заливка кнопки
        pygame.draw.rect(screen, (50, 50, 50), self.rect, 2, border_radius=12)  # рамка кнопки

        text = self.font.render(self.text, True, (30, 30, 30))
        text_rect = text.get_rect(center=self.rect.center)
        screen.blit(text, text_rect)

    def update(self):
        if self.timer > 0:
            self.timer -= 1

    def click(self, mouse_pos):
        if self.rect.collidepoint(mouse_pos):
            self.timer = 10
            button_click_sound.play()  # Проигрываем звук нажатия
            return True
        return False


# Класс искр (случайные)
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


# Создаём искры
sparkles = []

for i in range(150):
    sparkles.append(Sparkle())

# Создаём кнопки
btn_w = 380
btn_h = 75
left_x = 80
start_y = HEIGHT - 480

btn_play = Button(left_x, start_y, btn_w, btn_h, "Играть", 40)
btn_settings = Button(left_x, start_y + 100, btn_w, btn_h, "Настройки", 40)
btn_exit = Button(left_x, start_y + 200, btn_w, btn_h, "Выход", 40)

btn_authors = Button(WIDTH - 160, HEIGHT - 60, 130, 40, "Авторы", 20)

buttons = [btn_play, btn_settings, btn_exit, btn_authors]

# Основной цикл
running = True
clock = pygame.time.Clock()

title_font = pygame.font.SysFont("Arial", 64, bold=True)

while running:

    mouse_pos = pygame.mouse.get_pos()

    # Проверяем события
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
                            pygame.quit()

                            main_path = Path(__file__).parent / "main.py"

                            try:
                                result = subprocess.run(
                                    [sys.executable, str(main_path)],
                                    cwd=str(Path(__file__).parent),
                                    capture_output=True,
                                    text=True
                                )

                                if result.returncode != 0:
                                    print("=== main.py упал ===")
                                    print("STDOUT:")
                                    print(result.stdout)
                                    print("STDERR:")
                                    print(result.stderr)
                            except Exception as e:
                                print("Не удалось запустить main.py:", e)

                            sys.exit()

                        if btn == btn_settings:
                            print("Настройки")

                        if btn == btn_authors:
                            print("Авторы")

    # Обновляем кнопки
    for btn in buttons:
        btn.update()

    # Рисуем фон
    screen.blit(background, (0, 0))

    # Рисуем искры
    for sp in sparkles:
        sp.update()
        sp.draw()

    # Рисуем название игры
    title = title_font.render("The Forgotten Bloom", True, (255, 255, 255))
    screen.blit(title, (left_x, start_y - 300))

    # Рисуем кнопки
    for btn in buttons:
        btn.draw()

    pygame.display.flip()
    clock.tick(60)

# Закрываем программу
pygame.quit()
sys.exit()
