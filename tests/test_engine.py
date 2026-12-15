from card_tcg_ia.core.engine import GameEngine
from card_tcg_ia.core.events import EventBus
from card_tcg_ia.core.models import Card, GameState, PlayerState, Zone


def _build_sample_state() -> GameState:
    c1 = Card(card_id="c1", name="Mago Inicial", card_type="unit")
    c2 = Card(card_id="c2", name="Chispa de Duelo", card_type="spell")
    p1 = PlayerState(
        player_id="p1",
        name="Jugador 1",
        zones={
            "deck": Zone(name="deck", cards=[c1]),
            "hand": Zone(name="hand", cards=[c2]),
            "field": Zone(name="field", cards=[]),
        },
    )
    p2 = PlayerState(
        player_id="p2",
        name="Rival IA",
        zones={
            "deck": Zone(name="deck", cards=[]),
            "hand": Zone(name="hand", cards=[]),
            "field": Zone(name="field", cards=[]),
        },
    )
    return GameState(game_id="g1", active_player_id="p1", players={"p1": p1, "p2": p2})


def test_draw_play_and_end_turn_emit_events() -> None:
    bus = EventBus()
    events: list[str] = []
    for name in ("CARD_DRAWN", "CARD_PLAYED", "TURN_STARTED"):
        bus.subscribe(name, lambda ev, n=name: events.append(n))

    engine = GameEngine(_build_sample_state(), event_bus=bus)
    drawn_id = engine.draw_card("p1")
    played = engine.play_card("p1", "c2")
    new_turn = engine.end_turn("p2")

    assert drawn_id == "c1"
    assert played is True
    assert new_turn == 2
    assert engine.state.active_player_id == "p2"
    assert events == ["CARD_DRAWN", "CARD_PLAYED", "TURN_STARTED"]