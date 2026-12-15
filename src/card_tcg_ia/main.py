from rich.console import Console
from rich.panel import Panel
from card_tcg_ia import __version__

console = Console()


def main() -> None:
    console.print(
        Panel.fit(
            f"[bold cyan]SISTEMA DE DUELO MULTI-TCG INICIADO[/bold cyan]\n"
            f"[dim]Versión del núcleo: {__version__}[/dim]",
            border_style="bright_blue",
        )
    )


if __name__ == "__main__":
    main()