from typing import Any
from pydantic import BaseModel, Field


class Card(BaseModel):
    """Representa una carta genérica dentro del motor agnóstico."""

    card_id: str
    name: str
    card_type: str = "generic"
    attributes: dict[str, Any] = Field(default_factory=dict)


class Zone(BaseModel):
    """Representa una zona del tablero o área de juego."""

    name: str
    cards: list[Card] = Field(default_factory=list)


class PlayerState(BaseModel):
    """Estado actual de un jugador o rival."""

    player_id: str
    name: str
    resources: dict[str, int | float] = Field(default_factory=dict)
    zones: dict[str, Zone] = Field(default_factory=dict)


class GameState(BaseModel):
    """Fotografía completa de la partida en un momento dado."""

    game_id: str
    tcg_id: str = "generic"
    turn: int = 1
    phase: str = "main"
    active_player_id: str
    players: dict[str, PlayerState] = Field(default_factory=dict)