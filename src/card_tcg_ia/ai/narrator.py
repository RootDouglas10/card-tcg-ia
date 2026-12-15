from pydantic import BaseModel, Field
from card_tcg_ia.core.events import EventBus, GameEvent


class NarrationLine(BaseModel):
    """Línea narrativa generada a partir de un evento de la partida."""

    event_type: str
    style: str = "shonen_duel"
    headline: str
    body: str
    tags: list[str] = Field(default_factory=list)


_SUMMON_LABELS: dict[str, str] = {
    "normal_summon": "INVOCACIÓN NORMAL",
    "tribute_summon": "INVOCACIÓN AVANZADA",
    "ritual_summon": "INVOCACIÓN DE RITUAL",
    "fusion_summon": "INVOCACIÓN DE FUSIÓN",
    "synchro_summon": "INVOCACIÓN DE SINCRONÍA",
    "xyz_summon": "INVOCACIÓN XYZ",
    "pendulum_summon": "INVOCACIÓN PÉNDULO",
    "link_summon": "INVOCACIÓN DE ENLACE",
}


class AnimeNarrator:
    """Traduce eventos de GameEngine en anuncios y narración dramática estilo anime."""

    def __init__(self, event_bus: EventBus, style: str = "shonen_duel") -> None:
        self.event_bus = event_bus
        self.style = style
        self.history: list[NarrationLine] = []
        self._register_handlers()

    def _register_handlers(self) -> None:
        for event_type in (
            "TURN_STARTED",
            "PHASE_CHANGED",
            "CARD_DRAWN",
            "CARD_PLAYED",
            "DECK_EMPTY",
            "TURN_ENDED",
            "DAMAGE_DEALT",
            "GAME_OVER",
            "MONSTER_SUMMONED",
            "CARD_SET",
            "SPELL_TRAP_ACTIVATED",
            "TOKEN_CREATED",
            "EGYPTIAN_GOD_EFFECT",
            "CHAIN_LINK_ADDED",
            "CHAIN_RESOLVED",
            "CARD_EFFECT_RESOLVED",
            "EXTRA_MONSTER_PLACED",
            "PENDULUM_SCALE_SET",
            "XYZ_MATERIAL_DETACHED",
            "POSITION_CHANGED",
            "PHASE_TRIGGER_ACTIVATED",
            "BATTLE_TRIGGER_ACTIVATED",
        ):
            self.event_bus.subscribe(event_type, self._handle_event)

    def _handle_event(self, event: GameEvent) -> None:
        line = self.narrate(event)
        self.history.append(line)

    def narrate(self, event: GameEvent) -> NarrationLine:
        actor = event.payload.get("actor_name") or event.actor_id or "El duelista"
        payload = event.payload

        if event.event_type == "GAME_OVER":
            winner_id = payload.get("winner_id", actor)
            loser_id = payload.get("loser_id", "el rival")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡DUELO DECIDIDO!",
                body=f"Los LP de {loser_id} llegan a 0. ¡{winner_id} se alza con la victoria!",
                tags=["fin", "victoria"],
            )

        if event.event_type == "TOKEN_CREATED":
            card_name = payload.get("card_name", "una Ficha")
            position = payload.get("position", "ATK")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡FICHA INVOCADA!",
                body=f"{actor} materializa {card_name} en posición {position}.",
                tags=["token", "ficha"],
            )

        if event.event_type == "EGYPTIAN_GOD_EFFECT":
            card_name = payload.get("card_name", "un Dios Egipcio")
            effect = payload.get("effect", "divine_power")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡PODER DIVINO EGIPCIO!",
                body=f"El cielo resuena: {card_name} desata {effect} sobre el duelo.",
                tags=["dios_egipcio", "divino"],
            )

        if event.event_type == "CHAIN_LINK_ADDED":
            link_num = payload.get("chain_link", 1)
            card_name = payload.get("card_name", "un efecto")
            speed = payload.get("spell_speed", 1)
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡ESLABÓN DE CADENA {link_num}!",
                body=f"¡Respuesta inmediata! {actor} encadena {card_name} (Spell Speed {speed}).",
                tags=["cadena", "respuesta"],
            )

        if event.event_type == "CHAIN_RESOLVED":
            count = payload.get("resolved_count", 0)
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡RESOLUCIÓN DE CADENA!",
                body=f"La secuencia inversa concluye tras resolver {count} eslabón(es) en el campo.",
                tags=["cadena", "resolucion"],
            )

        if event.event_type == "CARD_EFFECT_RESOLVED":
            card_name = payload.get("card_name", "una carta")
            effect_key = payload.get("effect_key", "efecto")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡EFECTO RESUELTO!",
                body=f"El poder de {card_name} ({effect_key}) se manifiesta a favor de {actor}.",
                tags=["efecto", "resolucion"],
            )

        if event.event_type == "EXTRA_MONSTER_PLACED":
            card_name = payload.get("card_name", "un monstruo del Deck Extra")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡ZONA DE MONSTRUOS EXTRA!",
                body=f"{actor} posiciona a {card_name} en la Zona de Monstruos Extra.",
                tags=["extra_zone", "invocacion"],
            )

        if event.event_type == "PENDULUM_SCALE_SET":
            card_name = payload.get("card_name", "un monstruo Péndulo")
            side = "izquierda" if payload.get("side") == "left" else "derecha"
            scale = payload.get("scale", "?")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡ESCALA DE PÉNDULO {scale}!",
                body=f"¡El péndulo oscila! {actor} fija a {card_name} en la escala {side} (Escala {scale}).",
                tags=["pendulo", "escala"],
            )

        if event.event_type == "XYZ_MATERIAL_DETACHED":
            xyz_name = payload.get("xyz_card_name", "su monstruo Xyz")
            mat_name = payload.get("material_name", "un material")
            rem = payload.get("remaining_materials", 0)
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡MATERIAL XYZ DESACOPLADO!",
                body=f"{actor} desacopla {mat_name} de {xyz_name} para liberar su habilidad (restantes: {rem}).",
                tags=["xyz", "material"],
            )

        if event.event_type == "POSITION_CHANGED":
            card_name = payload.get("card_name", "su monstruo")
            from_pos = payload.get("from_position", "ATK")
            to_pos = payload.get("to_position", "DEF")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡CAMBIO A POSICIÓN {to_pos}!",
                body=f"{actor} cambia tácticamente a {card_name} de {from_pos} a {to_pos}.",
                tags=["posicion", "tactica"],
            )

        if event.event_type == "PHASE_TRIGGER_ACTIVATED":
            card_name = payload.get("card_name", "una carta")
            phase = str(payload.get("phase", "")).upper()
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡EFECTO DE FASE ({phase})!",
                body=f"Al entrar en {phase}, el efecto latente de {card_name} se dispara para {actor}.",
                tags=["trigger", "fase"],
            )

        if event.event_type == "BATTLE_TRIGGER_ACTIVATED":
            card_name = payload.get("card_name", "un monstruo")
            step = str(payload.get("step", "combate")).upper()
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡DISPARADOR DE BATALLA ({step})!",
                body=f"En pleno choque ({step}), {card_name} activa su habilidad de combate.",
                tags=["trigger", "combate"],
            )

        if event.event_type == "CARD_SET":
            card_name = payload.get("card_name", "una carta")
            to_zone = payload.get("zone_label") or payload.get("to_zone", "zona de magias y trampas")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡CARTA COLOCADA BOCA ABAJO!",
                body=f"{actor} coloca {card_name} boca abajo en {to_zone}.",
                tags=["colocacion", "sigilo"],
            )

        if event.event_type == "SPELL_TRAP_ACTIVATED":
            card_name = payload.get("card_name", "una carta")
            subtype = str(payload.get("card_subtype", "normal")).upper()
            kind_label = "MÁGICA" if payload.get("card_type") == "spell" else "TRAMPA"
            to_zone = payload.get("zone_label") or payload.get("to_zone", "cementerio")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡ACTIVACIÓN {kind_label} ({subtype})!",
                body=f"{actor} activa {card_name} y su efecto resuelve hacia {to_zone}.",
                tags=["magia_trampa", "efecto"],
            )

        if event.event_type == "MONSTER_SUMMONED":
            card_name = payload.get("card_name", "un monstruo")
            summon_type = str(payload.get("summon_type", "normal_summon"))
            headline = f"¡{_SUMMON_LABELS.get(summon_type, summon_type.upper())}!"
            position = payload.get("position", "ATK")
            tributes = payload.get("tributes") or []
            tribute_text = f" Tributando a {', '.join(tributes)}." if tributes else ""
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=headline,
                body=f"{actor} invoca a {card_name} en posición {position}.{tribute_text}",
                tags=["invocacion", summon_type],
            )

        if event.event_type == "TURN_STARTED":
            turn = payload.get("turn", "?")
            phase = str(payload.get("phase_label") or payload.get("phase", "")).upper()
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"TURNO {turn} — FASE {phase}",
                body=f"El aire vibra en la arena: {actor} asume el control y el duelo entra en su siguiente acto.",
                tags=["turno", "tension"],
            )

        if event.event_type == "PHASE_CHANGED":
            phase_label = payload.get("phase_label") or str(payload.get("to_phase", "")).upper()
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"CAMBIO DE FASE: {str(phase_label).upper()}",
                body=f"La tensión sube: {actor} avanza hacia {phase_label} con la mirada fija en su objetivo.",
                tags=["fase", "ritmo"],
            )

        if event.event_type == "CARD_DRAWN":
            card_name = payload.get("card_name", "una carta misteriosa")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡ROBO DECISIVO!",
                body=f"Con determinación, {actor} extrae {card_name} del mazo. ¿Será la carta que cambie el destino?",
                tags=["robo", "climax"],
            )

        if event.event_type == "CARD_PLAYED":
            card_name = payload.get("card_name", "una carta")
            to_zone = payload.get("zone_label") or payload.get("to_zone", "campo")
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡ENTRADA EN {str(to_zone).upper()}!",
                body=f"¡Un destello recorre el tablero! {actor} despliega {card_name} en {to_zone} y sacude el combate.",
                tags=["jugada", "impacto"],
            )

        if event.event_type == "DECK_EMPTY":
            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline="¡SIN CARTAS EN EL MAZO!",
                body=f"El mazo de {actor} ha quedado vacío; cada decisión ahora pesa como un abismo.",
                tags=["limite", "dramatico"],
            )

        if event.event_type == "DAMAGE_DEALT":
            card_name = payload.get("card_name", "su carta")
            defender_card_name = payload.get("defender_card_name")
            destroyed_cards = payload.get("destroyed_cards") or []
            damage = payload.get("damage", 0)
            remaining_lp = payload.get("remaining_lp", "?")

            extra = ""
            if destroyed_cards:
                extra = f" Cartas destruidas: {', '.join(destroyed_cards)}."
            elif defender_card_name:
                extra = f" Enfrentó a {defender_card_name}."

            return NarrationLine(
                event_type=event.event_type,
                style=self.style,
                headline=f"¡IMPACTO DE {damage} PTS!",
                body=f"{actor} ataca con {card_name}, causando {damage} de daño.{extra} LP restantes: {remaining_lp}.",
                tags=["combate", "dano"],
            )

        return NarrationLine(
            event_type=event.event_type,
            style=self.style,
            headline="FIN DE TURNO",
            body=f"{actor} cierra su movimiento por ahora, pero la batalla está lejos de terminar.",
            tags=["cierre"],
        )
