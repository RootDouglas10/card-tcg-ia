from card_tcg_ia.plugins.duel_monsters import DuelMonsterPlugin
from card_tcg_ia.plugins.generic import GenericTCGPlugin


def test_generic_plugin_initial_state_and_phases() -> None:
    plugin = GenericTCGPlugin()
    state = plugin.create_initial_state(game_id="match-1")

    assert state.tcg_id == "generic"
    assert state.players["p1"].resources["lp"] == 4000
    assert plugin.next_phase("draw") == "main"
    assert plugin.format_label("lp") == "Puntos de Vida"


def test_duel_monster_plugin_initial_state_and_phases() -> None:
    plugin = DuelMonsterPlugin()
    state = plugin.create_initial_state(game_id="dm-1")

    assert state.tcg_id == "duel_monsters"
    assert state.players["p1"].resources["lp"] == 8000
    assert plugin.next_phase("draw") == "standby"
    assert plugin.format_label("field") == "Zona de Monstruos"