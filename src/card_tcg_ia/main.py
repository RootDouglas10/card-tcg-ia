from rich.console import Console
from card_tcg_ia import __version__
from card_tcg_ia.ai.narrator import AnimeNarrator
from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.core.engine import GameEngine
from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card
from card_tcg_ia.plugins.generic import GenericTCGPlugin
from card_tcg_ia.ui.cli import DuelCLI

console = Console()


def main() -> None:
    cli = DuelCLI(console=console)
    plugin = GenericTCGPlugin()
    bus = EventBus()
    narrator = AnimeNarrator(event_bus=bus)
    strategist = HeuristicStrategist()

    state = plugin.create_initial_state(game_id="duel-001", p1_name="Akira", p2_name="Kuro")
    state.players["p1"].zones["deck"].cards.append(
        Card(card_id="c-01", name="Dragón del Alba", card_type="unit")
    )

    # Enriquecer eventos del motor con nombres y etiquetas traducidas por el plugin
    def enrich_event(event: GameEvent) -> None:
        if event.actor_id and event.actor_id in state.players:
            event.payload.setdefault("actor_name", state.players[event.actor_id].name)
        if "to_zone" in event.payload:
            event.payload.setdefault("zone_label", plugin.format_label(str(event.payload["to_zone"])))
        if "to_phase" in event.payload:
            event.payload.setdefault("phase_label", plugin.format_label(str(event.payload["to_phase"])))

    for ev_type in ("TURN_STARTED", "PHASE_CHANGED", "CARD_DRAWN", "CARD_PLAYED", "DECK_EMPTY", "TURN_ENDED"):
        bus.subscribe(ev_type, enrich_event)

    engine = GameEngine(state=state, event_bus=bus)
    cli.render_header("SISTEMA DE DUELO MULTI-TCG INICIADO", __version__)

    engine.draw_card("p1")
    suggestion = strategist.suggest_move(engine.state, "p1")
    if suggestion.action_type == "PLAY_CARD" and suggestion.card_id:
        engine.play_card("p1", suggestion.card_id)

    cli.render_state_summary(engine.state)
    for line in narrator.history:
        cli.render_narration(line)


if __name__ == "__main__":
    main()