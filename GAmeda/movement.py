import pygame
import math


class Controls:

    def __init__(self, player, inventory=None):

        # Персонаж
        self.player = player
        self.speed = 250

        # Направление движения (для анимации)
        self.dx = 0
        self.dy = 0

        # Инвентарь
        self.inventory = inventory if inventory is not None else [
            "Дерево", "Камень", "Земля", None, None,
            None, None, None, None, None,
            None, None, None, None, None,
            None, None, None, None, None
        ]

        self.inventory_open = False
        self.settings_open = False

        # Предмет в руках мышки
        self.held_item = None

        # Параметры ячеек
        self.slot_size = 65
        self.slot_gap = 8
        self.columns = 5

        self.inventory_x = 0
        self.inventory_y = 0

        # Шрифт
        self.font = pygame.font.SysFont("arial", 22)

        # Действия для игровой логики
        self.actions = []

    # Получение текста
    def draw_text(self, screen, text, x, y, color=(255, 255, 255)):

        image = self.font.render(str(text), True, color)
        screen.blit(image, (x, y))

    # Обработка клавиатуры и мышки
    def handle_event(self, event, screen_size):

        if event.type == pygame.KEYDOWN:

            # ESC - настройки
            if event.key == pygame.K_ESCAPE:

                self.settings_open = not self.settings_open
                self.inventory_open = False
                self.held_item = None

            # E - инвентарь
            elif event.key == pygame.K_e:

                if not self.settings_open:
                    self.inventory_open = not self.inventory_open
                    self.held_item = None

        # Нажатие мышки
        if event.type == pygame.MOUSEBUTTONDOWN:

            # Работа с инвентарём
            if self.inventory_open and not self.settings_open:

                if event.button == 1:
                    self.move_item(event.pos, screen_size)

            # Работа в игровом мире
            elif not self.inventory_open and not self.settings_open:

                if event.button == 1:
                    self.actions.append(("mine", event.pos))

                elif event.button == 3:
                    self.actions.append(("place", event.pos))

    # Перемещение предметов в инвентаре
    def move_item(self, mouse_pos, screen_size):

        slot = self.get_slot(mouse_pos, screen_size)

        if slot is None:
            return

        # Берём предмет
        if self.held_item is None:

            self.held_item = self.inventory[slot]
            self.inventory[slot] = None

        # Кладём предмет или меняем местами
        else:

            self.inventory[slot], self.held_item = (
                self.held_item,
                self.inventory[slot]
            )

    # Определение ячейки под курсором
    def get_slot(self, mouse_pos, screen_size):

        mx, my = mouse_pos

        x_start, y_start = self.get_inventory_position(screen_size)

        for i in range(len(self.inventory)):

            x = x_start + (i % self.columns) * (
                self.slot_size + self.slot_gap
            )

            y = y_start + (i // self.columns) * (
                self.slot_size + self.slot_gap
            )

            rect = pygame.Rect(
                x, y,
                self.slot_size,
                self.slot_size
            )

            if rect.collidepoint(mx, my):
                return i

        return None

    # Положение инвентаря
    def get_inventory_position(self, screen_size):

        width, height = screen_size

        inventory_width = self.columns * (
            self.slot_size + self.slot_gap
        )

        x = (width - inventory_width) // 2
        y = (height - 300) // 2

        return x, y

    # Перемещение персонажа
    def update(self, dt, screen_size):

        if self.inventory_open or self.settings_open:
            self.dx = 0
            self.dy = 0
            return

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

        # Скорость по диагонали
        if dx != 0 and dy != 0:

            dx /= math.sqrt(2)
            dy /= math.sqrt(2)

        self.dx = dx
        self.dy = dy

        # Перемещение
        self.player.x += dx * self.speed * dt
        self.player.y += dy * self.speed * dt

        # Не даём выйти за границы окна
        self.player.clamp_ip(
            pygame.Rect(0, 0, screen_size[0], screen_size[1])
        )

    # Отрисовка инвентаря
    def draw_inventory(self, screen):

        width, height = screen.get_size()

        x_start, y_start = self.get_inventory_position(
            screen.get_size()
        )

        inventory_width = self.columns * (
            self.slot_size + self.slot_gap
        )

        pygame.draw.rect(
            screen,
            (35, 35, 35),
            (x_start - 20, y_start - 65,
             inventory_width + 40, 390)
        )

        self.draw_text(
            screen, "ИНВЕНТАРЬ",
            x_start, y_start - 45
        )

        for i in range(len(self.inventory)):

            x = x_start + (i % self.columns) * (
                self.slot_size + self.slot_gap
            )

            y = y_start + (i // self.columns) * (
                self.slot_size + self.slot_gap
            )

            rect = pygame.Rect(
                x, y,
                self.slot_size,
                self.slot_size
            )

            pygame.draw.rect(
                screen, (100, 100, 100), rect
            )

            pygame.draw.rect(
                screen, (255, 255, 255), rect, 2
            )

            item = self.inventory[i]

            if item is not None:

                self.draw_text(
                    screen, item,
                    x + 3, y + 20
                )

        # Предмет следует за курсором
        if self.held_item is not None:

            mx, my = pygame.mouse.get_pos()

            self.draw_text(
                screen, self.held_item,
                mx + 10, my + 10
            )

    # Отрисовка настроек
    def draw_settings(self, screen):

        width, height = screen.get_size()

        pygame.draw.rect(
            screen,
            (35, 35, 35),
            (width // 2 - 200, height // 2 - 150, 400, 300)
        )

        self.draw_text(
            screen, "НАСТРОЙКИ",
            width // 2 - 65,
            height // 2 - 110
        )

        self.draw_text(
            screen, "WASD - движение",
            width // 2 - 120,
            height // 2 - 50
        )

        self.draw_text(
            screen, "E - инвентарь",
            width // 2 - 120,
            height // 2
        )

        self.draw_text(
            screen, "ESC - закрыть",
            width // 2 - 120,
            height // 2 + 50
        )

    # Отрисовка интерфейса
    def draw(self, screen):

        if self.inventory_open:
            self.draw_inventory(screen)

        if self.settings_open:
            self.draw_settings(screen)

    # Получение действий для игровой логики
    def get_actions(self):

        actions = self.actions.copy()
        self.actions.clear()

        return actions
