import argparse
from rich.console import Console
from card_tcg_ia import __version__
from card_tcg_ia.ai.narrator import AnimeNarrator
from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.core.engine import GameEngine
from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card
from card_tcg_ia.plugins.base import TCGPlugin
from card_tcg_ia.plugins.duel_monsters import DuelMonsterPlugin
from card_tcg_ia.plugins.generic import GenericTCGPlugin
from card_tcg_ia.ui.cli import DuelCLI

console = Console()

PLUGINS: dict[str, type[TCGPlugin]] = {
    "generic": GenericTCGPlugin,
    "duel_monsters": DuelMonsterPlugin,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulación CLI multi-TCG con IA.")
    parser.add_argument(
        "--tcg",
        choices=sorted(PLUGINS.keys()),
        default="duel_monsters",
        help="Plugin de TCG a utilizar (por defecto: duel_monsters).",
    )
    return parser.parse_args()


def _advance_until_battle(engine: GameEngine, plugin: TCGPlugin) -> None:
    """Avanza fases hasta llegar a batalla (o 'end' si el plugin no usa fase de batalla)."""
    visited: set[str] = set()
    while engine.state.phase not in ("battle", "combat", "end") and engine.state.phase not in visited:
        visited.add(engine.state.phase)
        engine.advance_phase(plugin.next_phase(engine.state.phase))


def main() -> None:
    args = parse_args()
    cli = DuelCLI(console=console)
    plugin = PLUGINS[args.tcg]()
    bus = EventBus()
    strategist = HeuristicStrategist()

    state = plugin.create_initial_state(game_id="duel-003", p1_name="Akira", p2_name="Kuro")
    state.players["p1"].zones["deck"].cards.append(
        Card(card_id="c-01", name="Dragón del Alba", card_type="unit", atk=1500, defense=1200)
    )
    state.players["p2"].zones["deck"].cards.append(
        Card(card_id="c-02", name="Sombra de Medianoche", card_type="unit", atk=1300, defense=1000)
    )

    def enrich_event(event: GameEvent) -> None:
        if event.actor_id and event.actor_id in state.players:
            event.payload.setdefault("actor_name", state.players[event.actor_id].name)
        if "to_zone" in event.payload:
            event.payload.setdefault("zone_label", plugin.format_label(str(event.payload["to_zone"])))
        if "to_phase" in event.payload:
            event.payload.setdefault("phase_label", plugin.format_label(str(event.payload["to_phase"])))
        if "phase" in event.payload:
            event.payload.setdefault("phase_label", plugin.format_label(str(event.payload["phase"])))

    for ev_type in (
        "TURN_STARTED",
        "PHASE_CHANGED",
        "CARD_DRAWN",
        "CARD_PLAYED",
        "DECK_EMPTY",
        "DAMAGE_DEALT",
        "TURN_ENDED",
    ):
        bus.subscribe(ev_type, enrich_event)

    narrator = AnimeNarrator(event_bus=bus)
    engine = GameEngine(state=state, event_bus=bus)
    cli.render_header("SISTEMA DE DUELO MULTI-TCG INICIADO", __version__)

    # Turno 1: Akira (p1) roba, juega carta y ataca en fase de batalla
    engine.draw_card("p1")
    engine.advance_phase(plugin.next_phase(engine.state.phase))
    suggestion = strategist.suggest_move(engine.state, "p1")
    if suggestion.action_type == "PLAY_CARD" and suggestion.card_id:
        engine.play_card("p1", suggestion.card_id)

    _advance_until_battle(engine, plugin)
    if engine.state.phase in ("battle", "combat") and suggestion.card_id:
        engine.attack("p1", suggestion.card_id, "p2")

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