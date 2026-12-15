from card_tcg_ia.plugins.generic import GenericTCGPlugin


def test_generic_plugin_initial_state_and_phases() -> None:
    plugin = GenericTCGPlugin()
    state = plugin.create_initial_state(game_id="match-1")

    assert state.tcg_id == "generic"
    assert state.players["p1"].resources["lp"] == 4000
    assert plugin.next_phase("draw") == "main"
    assert plugin.format_label("lp") == "Puntos de Vida"