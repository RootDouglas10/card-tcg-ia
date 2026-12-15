from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import GameState


class GameEngine:
    """Motor agnóstico que muta el estado de la partida y emite eventos."""

    def __init__(self, state: GameState, event_bus: EventBus | None = None) -> None:
        self.state = state
        self.event_bus = event_bus or EventBus()

    def draw_card(self, player_id: str, deck_zone: str = "deck", hand_zone: str = "hand") -> str | None:
        player = self.state.players[player_id]
        deck = player.zones[deck_zone]
        if not deck.cards:
            self.event_bus.publish(
                GameEvent(
                    event_type="DECK_EMPTY",
                    actor_id=player_id,
                    payload={"zone": deck_zone},
                )
            )
            return None

        card = deck.cards.pop(0)
        player.zones[hand_zone].cards.append(card)
        self.event_bus.publish(
            GameEvent(
                event_type="CARD_DRAWN",
                actor_id=player_id,
                payload={"card_id": card.card_id, "card_name": card.name},
            )
        )
        return card.card_id

    def play_card(self, player_id: str, card_id: str, hand_zone: str = "hand", field_zone: str = "field") -> bool:
        player = self.state.players[player_id]
        hand = player.zones[hand_zone]
        for idx, card in enumerate(hand.cards):
            if card.card_id == card_id:
                moved = hand.cards.pop(idx)
                player.zones[field_zone].cards.append(moved)
                self.event_bus.publish(
                    GameEvent(
                        event_type="CARD_PLAYED",
                        actor_id=player_id,
                        payload={
                            "card_id": moved.card_id,
                            "card_name": moved.name,
                            "to_zone": field_zone,
                        },
                    )
                )
                return True
        return False

    def advance_phase(self, next_phase: str) -> str:
        previous_phase = self.state.phase
        self.state.phase = next_phase
        self.event_bus.publish(
            GameEvent(
                event_type="PHASE_CHANGED",
                actor_id=self.state.active_player_id,
                payload={
                    "turn": self.state.turn,
                    "from_phase": previous_phase,
                    "to_phase": next_phase,
                },
            )
        )
        return self.state.phase

    def attack(self, attacker_id: str, card_id: str, defender_id: str, field_zone: str = "field") -> int:
        attacker_player = self.state.players[attacker_id]
        defender_player = self.state.players[defender_id]

        field = attacker_player.zones.get(field_zone)
        card = next((c for c in (field.cards if field else []) if c.card_id == card_id), None)
        if card is None:
            return 0

        damage = max(0, int(card.atk))
        current_lp = int(defender_player.resources.get("lp", 0))
        new_lp = max(0, current_lp - damage)
        defender_player.resources["lp"] = new_lp

        self.event_bus.publish(
            GameEvent(
                event_type="DAMAGE_DEALT",
                actor_id=attacker_id,
                payload={
                    "target_player_id": defender_id,
                    "card_id": card.card_id,
                    "card_name": card.name,
                    "damage": damage,
                    "remaining_lp": new_lp,
                },
            )
        )
        return damage

    def end_turn(self, next_player_id: str, first_phase: str = "draw") -> int:
        previous_player = self.state.active_player_id
        self.event_bus.publish(
            GameEvent(
                event_type="TURN_ENDED",
                actor_id=previous_player,
                payload={"turn": self.state.turn},
            )
        )
        self.state.turn += 1
        self.state.active_player_id = next_player_id
        self.state.phase = first_phase
        self.event_bus.publish(
            GameEvent(
                event_type="TURN_STARTED",
                actor_id=next_player_id,
                payload={"turn": self.state.turn, "phase": self.state.phase},
            )
        )
        return self.state.turn