"""Отдельный модуль здоровья игрока и мобов."""


class Health:
    def __init__(self, max_health):
        self.max_health = max_health
        self.current = max_health

    @property
    def alive(self):
        return self.current > 0

    def take_damage(self, amount):
        """Уменьшает здоровье и возвращает фактически полученный урон."""
        amount = max(0, amount)
        old_health = self.current
        self.current = max(0, self.current - amount)
        return old_health - self.current

    def heal(self, amount):
        """Восстанавливает здоровье, не превышая максимум."""
        amount = max(0, amount)
        old_health = self.current
        self.current = min(self.max_health, self.current + amount)
        return self.current - old_health

    def __repr__(self):
        return f"Health({self.current}/{self.max_health})"
