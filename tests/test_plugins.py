from card_tcg_ia.plugins.duel_monsters import DuelMonsterPlugin


def test_duel_monster_plugin_initial_state_and_phases() -> None:
    plugin = DuelMonsterPlugin()
    state = plugin.create_initial_state(game_id="dm-1")

    assert state.tcg_id == "duel_monsters"
    assert state.players["p1"].resources["lp"] == 8000
    assert plugin.next_phase("draw") == "standby"
    assert plugin.format_label("field") == "Zona de Monstruos"