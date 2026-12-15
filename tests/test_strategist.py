from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.core.models import Card, GameState, PlayerState, Zone


def test_strategist_prefers_playing_card_in_hand() -> None:
    card = Card(card_id="c-10", name="Centinela de Luz", card_type="unit")
    p1 = PlayerState(
        player_id="p1",
        name="Jugador 1",
        zones={
            "deck": Zone(name="deck", cards=[]),
            "hand": Zone(name="hand", cards=[card]),
            "field": Zone(name="field", cards=[]),
        },
    )
    state = GameState(game_id="g-skel", active_player_id="p1", players={"p1": p1})

    strategist = HeuristicStrategist()
    suggestion = strategist.suggest_move(state, "p1")

    assert suggestion.action_type == "PLAY_CARD"
    assert suggestion.card_id == "c-10"