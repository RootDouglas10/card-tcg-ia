from rich.console import Console
from card_tcg_ia import __version__
from card_tcg_ia.ai.narrator import AnimeNarrator
from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.core.engine import GameEngine
from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card
from card_tcg_ia.plugins.duel_monsters import DuelMonsterPlugin
from card_tcg_ia.ui.cli import DuelCLI

console = Console()


def main() -> None:
    cli = DuelCLI(console=console)
    plugin = DuelMonsterPlugin()
    bus = EventBus()
    strategist = HeuristicStrategist()

    state = plugin.create_initial_state(game_id="duel-002", p1_name="Akira", p2_name="Kuro")
    state.players["p1"].zones["deck"].cards.append(
        Card(card_id="c-01", name="Dragón del Alba", card_type="unit")
    )
    state.players["p2"].zones["deck"].cards.append(
        Card(card_id="c-02", name="Sombra de Medianoche", card_type="unit")
    )

    def enrich_event(event: GameEvent) -> None:
        if event.actor_id and event.actor_id in state.players:
            event.payload.setdefault("actor_name", state.players[event.actor_id].name)
        if "to_zone" in event.payload:
            event.payload.setdefault("zone_label", plugin.format_label(str(event.payload["to_zone"])))
        if "to_phase" in event.payload:
            event.payload.setdefault("phase_label", plugin.format_label(str(event.payload["to_phase"])))

    # Se registra primero para que actor_name, zone_label y phase_label existan al narrar
    for ev_type in ("TURN_STARTED", "PHASE_CHANGED", "CARD_DRAWN", "CARD_PLAYED", "DECK_EMPTY", "TURN_ENDED"):
        bus.subscribe(ev_type, enrich_event)

    narrator = AnimeNarrator(event_bus=bus)
    engine = GameEngine(state=state, event_bus=bus)
    cli.render_header("SISTEMA DE DUELO MULTI-TCG INICIADO", __version__)

    # Turno 1: Akira (p1)
    engine.draw_card("p1")
    engine.advance_phase(plugin.next_phase(engine.state.phase))
    suggestion = strategist.suggest_move(engine.state, "p1")
    if suggestion.action_type == "PLAY_CARD" and suggestion.card_id:
        engine.play_card("p1", suggestion.card_id)
    while engine.state.phase != "end":
        engine.advance_phase(plugin.next_phase(engine.state.phase))

    # Cambio a Turno 2: Kuro (p2)
    engine.end_turn("p2", first_phase="draw")
    engine.draw_card("p2")
    engine.advance_phase(plugin.next_phase(engine.state.phase))
    p2_suggestion = strategist.suggest_move(engine.state, "p2")
    if p2_suggestion.action_type == "PLAY_CARD" and p2_suggestion.card_id:
        engine.play_card("p2", p2_suggestion.card_id)

    cli.render_state_summary(engine.state)
    for line in narrator.history:
        cli.render_narration(line)


if __name__ == "__main__":
    main()