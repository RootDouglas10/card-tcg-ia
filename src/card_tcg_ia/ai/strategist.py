from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from card_tcg_ia.core.models import GameState


class MoveSuggestion(BaseModel):
    """Propuesta de acción generada por la capa estratégica."""

    action_type: str
    player_id: str
    card_id: str | None = None
    target_id: str | None = None
    reason: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class BaseStrategist(ABC):
    """Contrato base para distintos estrategas de partida."""

    @abstractmethod
    def suggest_move(self, state: GameState, player_id: str) -> MoveSuggestion:
        """Evalúa el estado actual y propone la siguiente acción."""


class HeuristicStrategist(BaseStrategist):
    """Estratega heurístico que prioriza jugar mayor ATK en mano, luego atacar y luego robar."""

    def suggest_move(self, state: GameState, player_id: str) -> MoveSuggestion:
        player = state.players.get(player_id)
        if player is None:
            return MoveSuggestion(
                action_type="END_TURN",
                player_id=player_id,
                reason="Jugador no encontrado en el estado.",
                confidence=1.0,
            )

        hand_zone = player.zones.get("hand")
        if hand_zone and hand_zone.cards:
            best_card = max(hand_zone.cards, key=lambda c: c.atk)
            return MoveSuggestion(
                action_type="PLAY_CARD",
                player_id=player_id,
                card_id=best_card.card_id,
                reason=f"Jugar '{best_card.name}' (ATK {best_card.atk}) desde la mano.",
                confidence=0.8,
            )

        field_zone = player.zones.get("field")
        if field_zone and field_zone.cards:
            attacker = max(field_zone.cards, key=lambda c: c.atk)
            opponent_id = next((pid for pid in state.players if pid != player_id), None)
            return MoveSuggestion(
                action_type="ATTACK",
                player_id=player_id,
                card_id=attacker.card_id,
                target_id=opponent_id,
                reason=f"Atacar con '{attacker.name}' (ATK {attacker.atk}).",
                confidence=0.75,
            )

        deck_zone = player.zones.get("deck")
        if deck_zone and deck_zone.cards:
            return MoveSuggestion(
                action_type="DRAW_CARD",
                player_id=player_id,
                reason="Robar una carta para ampliar opciones.",
                confidence=0.6,
            )

        return MoveSuggestion(
            action_type="END_TURN",
            player_id=player_id,
            reason="Sin cartas disponibles para jugar, atacar o robar.",
            confidence=0.9,
        )