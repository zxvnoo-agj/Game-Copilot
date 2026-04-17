from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class PixelPet(BaseModel):
    """Represents the pixel pet state and appearance"""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    state: str = "idle"
    position: tuple[float, float] = (0.0, 0.0)
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    current_animation: str = "idle"
    skin: str = "default"
    unlocked_skins: List[str] = Field(default_factory=lambda: ["default"])
    level: int = Field(default=1, ge=1)
    experience: int = Field(default=0, ge=0)
    mood: str = "neutral"
    last_active: float = Field(default_factory=lambda: datetime.now().timestamp())

    class Config:
        from_attributes = True

    def set_state(self, state: str) -> None:
        """Update pet state and animation"""
        self.state = state
        self.current_animation = state
        self.last_active = datetime.now().timestamp()

    def add_experience(self, amount: int) -> None:
        """Add experience points"""
        self.experience += amount
        level_threshold = self.level * 100
        if self.experience >= level_threshold:
            self.level += 1
            self.experience -= level_threshold

    def unlock_skin(self, skin: str) -> None:
        """Unlock a new pet skin"""
        if skin not in self.unlocked_skins:
            self.unlocked_skins.append(skin)
