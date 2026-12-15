from pydantic import BaseModel, Field
from card_tcg_ia.core.events import EventBus, GameEvent


class NarrationLine(BaseModel):
    """Línea narrativa generada a partir de un evento de la partida."""

    event_type: str
    style: str = "shonen_duel"
    headline: str
    body: str
    tags: list[str] = Field(default_factory=list)


class AnimeNarrator:
    """Traduce eventos de GameEngine en anuncios y narración dramática estilo anime."""

    def __init__(self, event_bus: EventBus, style: str = "shonen_duel") -> None:
        self.event_bus = event_bus
        self.style = style
        self.history: list[NarrationLine] = []
        self._register_handlers()

    def _register_handlers(self) -> None:
        for event_type in ("TURN_STARTED", "CARD_DRAWN", "CARD_PLAYED", "DECK_EMPTY", "TURN_ENDED"):
            self.event_bus.subscribe(event_type, self._handle_event)

    def _handle_event(self, event: GameEvent) -> None:
        line = self.narrate(event)
        self.history.append(line)

    def narrate(self, event: GameEvent) -> NarrationLine:
        actor = event.actor_id or "El duelo"
        payload = event.payload

        if event.event_type == "TURN_STARTED":
            turn = payload.get("turn", "?")
            phase = str(payload.get("phase", "")).upper()
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡TURNO {turn} — FASE {phase}!",
                body=f"El viento cambia en la arena: {actor} toma el centro del escenario y el duelo entra en su siguiente acto.",
                tags=["turno", "tension"],
            )

        if event.event_type == "CARD_DRAWN":
            card_name = payload.get("card_name", "una carta misteriosa")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡ROBO DECISIVO!",
                body=f"Con determinación, {actor} extrae **{card_name}** del mazo: ¿será la llave para dar vuelta al combate?",
                tags=["robo", "climax"],
            )

        if event.event_type == "CARD_PLAYED":
            card_name = payload.get("card_name", "una carta")
            to_zone = payload.get("to_zone", "campo")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡INVOCACIÓN EN {str(to_zone).upper()}!",
                body=f"¡Un destello recorre el tablero! {actor} despliega **{card_name}** y sacude el rumbo de la batalla.",
                tags=["jugada", "impacto"],
            )

        if event.event_type == "DECK_EMPTY":
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡EL MAZO SE HA AGOTADO!",
                body=f"No quedan más cartas en la reserva de {actor}; cada segundo pesa como un abismo.",
                tags=["limite", "dramatico"],
            )

        return NarrationLine(
            event_type=event.event_type,
            style=self.style,
            headline="¡CIERRE DE MOVIMIENTO!",
            body=f"{actor} detiene su ofensiva por un instante, pero la mirada del rival anticipa lo que viene.",
            tags=["cierre"],
        )