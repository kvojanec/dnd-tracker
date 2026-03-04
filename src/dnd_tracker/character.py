"""Data models for D&D characters."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Character:
    """Base class for all characters in combat."""

    name: str
    initiative: int

    def modify_initiative(self, delta: int) -> None:
        """Modify the character's initiative by the given delta."""
        self.initiative += delta

    def set_initiative(self, value: int) -> None:
        """Set the character's initiative to the given value."""
        self.initiative = value


@dataclass
class PlayerCharacter(Character):
    """Represents a player character in the campaign."""

    pass


@dataclass
class NPC(Character):
    """Represents a non-player character (monster, enemy, ally NPC)."""

    health: int
    max_health: int

    def modify_health(self, delta: int) -> None:
        """Modify the NPC's health by the given delta."""
        self.health += delta
        # Cap health at max_health
        if self.health > self.max_health:
            self.health = self.max_health

    def set_health(self, value: int) -> None:
        """Set the NPC's health to the given value."""
        self.health = min(value, self.max_health)

    def is_alive(self) -> bool:
        """Check if the NPC is still alive."""
        return self.health > 0

    def is_bloodied(self) -> bool:
        """Check if the NPC is at half health or below."""
        return self.health <= (self.max_health // 2)