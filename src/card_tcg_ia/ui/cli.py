from rich.console import Console
from rich.panel import Panel
from card_tcg_ia.ai.narrator import NarrationLine
from card_tcg_ia.core.models import GameState


class DuelCLI:
    """Interfaz base en consola para visualizar el duelo y la narración."""

    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    def render_header(self, title: str, version: str) -> None:
        self.console.print(
            Panel.fit(
                f"[bold cyan]{title}[/bold cyan]\n[dim]Versión del núcleo: {version}[/dim]",
                border_style="bright_blue",
            )
        )

    def render_state_summary(self, state: GameState) -> None:
        active_name = (
            state.players[state.active_player_id].name
            if state.active_player_id in state.players
            else state.active_player_id
        )
        lines = [
            f"[bold]Partida:[/bold] {state.game_id} | [bold]TCG:[/bold] {state.tcg_id}",
            f"[bold]Turno:[/bold] {state.turn} | [bold]Fase:[/bold] {state.phase} | [bold]Turno de:[/bold] {active_name}",
        ]
        for pid, player in state.players.items():
            deck_count = len(player.zones["deck"].cards) if "deck" in player.zones else 0
            hand_count = len(player.zones["hand"].cards) if "hand" in player.zones else 0
            field_count = len(player.zones["field"].cards) if "field" in player.zones else 0
            lp = player.resources.get("lp", "-")
            lines.append(
                f"• [bold]{player.name}[/bold] ({pid}) [dim]LP: {lp}[/dim] — "
                f"mazo={deck_count}, mano={hand_count}, campo={field_count}"
            )
        self.console.print(Panel("\n".join(lines), title="Estado del Duelo", border_style="green"))

    def render_narration(self, line: NarrationLine) -> None:
        self.console.print(
            Panel(
                f"[bold yellow]{line.headline}[/bold yellow]\n[white]{line.body}[/white]",
                title=f"Narrador [{line.style}]",
                border_style="magenta",
            )
        )