from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card, GameState, PlayerState, Zone
from card_tcg_ia.plugins.base import TCGPlugin


class DuelMonsterPlugin(TCGPlugin):
    """Perfil de Yu-Gi-Oh! con zonas, fases e invocaciones Normal, Avanzada, Ritual y Extra Deck."""

    tcg_id = "duel_monsters"
    display_name = "Duelo de Monstruos"

    _PHASES = ["draw", "standby", "main_1", "battle", "main_2", "end"]
    _LABELS = {
        "lp": "Puntos de Vida",
        "deck": "Deck Principal",
        "extra_deck": "Deck Extra",
        "hand": "Mano",
        "field": "Zona de Monstruos",
        "graveyard": "Cementerio",
        "banished": "Destierro",
        "draw": "Fase de Robo",
        "standby": "Fase de Espera",
        "main_1": "Fase Principal 1",
        "battle": "Fase de Batalla",
        "main_2": "Fase Principal 2",
        "end": "Fase Final",
    }

    def _build_zones(self) -> dict[str, Zone]:
        return {
            "deck": Zone(name="deck", cards=[]),
            "extra_deck": Zone(name="extra_deck", cards=[]),
            "hand": Zone(name="hand", cards=[]),
            "field": Zone(name="field", cards=[]),
            "graveyard": Zone(name="graveyard", cards=[]),
            "banished": Zone(name="banished", cards=[]),
        }

    def create_initial_state(
        self,
        game_id: str,
        p1_name: str = "Jugador 1",
        p2_name: str = "Rival IA",
    ) -> GameState:
        p1 = PlayerState(
            player_id="p1",
            name=p1_name,
            resources={"lp": 8000},
            zones=self._build_zones(),
        )
        p2 = PlayerState(
            player_id="p2",
            name=p2_name,
            resources={"lp": 8000},
            zones=self._build_zones(),
        )
        return GameState(
            game_id=game_id,
            tcg_id=self.tcg_id,
            turn=1,
            phase="draw",
            active_player_id="p1",
            players={"p1": p1, "p2": p2},
        )

    def next_phase(self, current_phase: str) -> str:
        if current_phase not in self._PHASES:
            return self._PHASES[0]
        idx = self._PHASES.index(current_phase)
        return self._PHASES[(idx + 1) % len(self._PHASES)]

    def format_label(self, key: str) -> str:
        return self._LABELS.get(key, key)

    def required_tributes(self, card: Card) -> int:
        """Calcula los tributos requeridos según el Nivel del monstruo."""
        if card.level <= 4:
            return 0
        if card.level <= 6:
            return 1
        return 2

    def can_normal_summon(self, state: GameState, player_id: str, card: Card) -> bool:
        """Verifica fase principal, límite de 1 Invocación Normal/Avanzada por turno y tributos."""
        if state.phase not in ("main_1", "main_2"):
            return False
        player = state.players.get(player_id)
        if player is None:
            return False
        if player.flags.get("normal_summoned_turn") == state.turn:
            return False
        needed = self.required_tributes(card)
        field_zone = player.zones.get("field")
        available = len(field_zone.cards) if field_zone else 0
        return available >= needed

    def summon_monster(
        self,
        state: GameState,
        player_id: str,
        card_id: str,
        tribute_card_ids: list[str] | None = None,
        position: str = "ATK",
        event_bus: EventBus | None = None,
    ) -> bool:
        """Ejecuta una Invocación Normal o Avanzada (por Tributo) desde la mano al campo."""
        player = state.players.get(player_id)
        if player is None:
            return False
        hand_zone = player.zones.get("hand")
        field_zone = player.zones.get("field")
        if hand_zone is None or field_zone is None:
            return False

        card_idx = next((i for i, c in enumerate(hand_zone.cards) if c.card_id == card_id), None)
        if card_idx is None:
            return False

        card = hand_zone.cards[card_idx]
        if not self.can_normal_summon(state, player_id, card):
            return False

        needed = self.required_tributes(card)
        tributes = list(tribute_card_ids or [])
        if len(tributes) != needed:
            return False

        tribute_set = set(tributes)
        if len(tribute_set) != len(tributes):
            return False

        graveyard = player.zones.get("graveyard")
        remaining_field: list[Card] = []
        tributed_names: list[str] = []

        for fc in field_zone.cards:
            if fc.card_id in tribute_set:
                tributed_names.append(fc.name)
                if graveyard is not None:
                    graveyard.cards.append(fc)
            else:
                remaining_field.append(fc)

        if len(tributed_names) != needed:
            return False

        field_zone.cards = remaining_field
        hand_zone.cards.pop(card_idx)
        card.position = position if position in ("ATK", "DEF") else "ATK"
        field_zone.cards.append(card)
        player.flags["normal_summoned_turn"] = state.turn

        if event_bus is not None:
            summon_kind = "tribute_summon" if needed > 0 else "normal_summon"
            event_bus.publish(
                GameEvent(
                    event_type="MONSTER_SUMMONED",
                    actor_id=player_id,
                    payload={
                        "card_id": card.card_id,
                        "card_name": card.name,
                        "level": card.level,
                        "position": card.position,
                        "summon_type": summon_kind,
                        "tributes": tributed_names,
                        "to_zone": "field",
                    },
                )
            )
        return True

    def _collect_and_send_materials(
        self,
        player: PlayerState,
        material_ids: list[str],
        source_zones: tuple[str, ...],
        destination_zone: str = "graveyard",
    ) -> list[Card] | None:
        """Busca materiales únicos en las zonas indicadas y los mueve a destination_zone."""
        if not material_ids or len(set(material_ids)) != len(material_ids):
            return None
        dest = player.zones.get(destination_zone)
        found: list[Card] = []
        for mid in material_ids:
            located = False
            for zname in source_zones:
                zone = player.zones.get(zname)
                if zone is None:
                    continue
                idx = next((i for i, c in enumerate(zone.cards) if c.card_id == mid), None)
                if idx is not None:
                    found.append(zone.cards.pop(idx))
                    located = True
                    break
            if not located:
                # Revertir si faltó algún material
                for item in found:
                    orig = player.zones.get(source_zones[0])
                    if orig is not None:
                        orig.cards.append(item)
                return None
        if dest is not None:
            dest.cards.extend(found)
        return found

    def summon_ritual(
        self,
        state: GameState,
        player_id: str,
        ritual_card_id: str,
        tribute_ids: list[str],
        position: str = "ATK",
        event_bus: EventBus | None = None,
    ) -> bool:
        """Invoca por Ritual desde la mano si la suma de niveles tributados >= nivel del monstruo."""
        if state.phase not in ("main_1", "main_2"):
            return False
        player = state.players.get(player_id)
        if player is None:
            return False
        hand = player.zones.get("hand")
        field = player.zones.get("field")
        if hand is None or field is None:
            return False
        idx = next((i for i, c in enumerate(hand.cards) if c.card_id == ritual_card_id), None)
        if idx is None:
            return False
        card = hand.cards[idx]
        materials = self._collect_and_send_materials(player, tribute_ids, ("hand", "field"), "graveyard")
        if not materials:
            return False
        if sum(max(0, m.level) for m in materials) < max(0, card.level):
            graveyard = player.zones.get("graveyard")
            for m in materials:
                if graveyard:
                    graveyard.cards.remove(m)
                field.cards.append(m)
            return False

        hand.cards.pop(idx)
        card.position = position if position in ("ATK", "DEF") else "ATK"
        field.cards.append(card)
        if event_bus is not None:
            event_bus.publish(
                GameEvent(
                    event_type="MONSTER_SUMMONED",
                    actor_id=player_id,
                    payload={
                        "card_id": card.card_id,
                        "card_name": card.name,
                        "summon_type": "ritual_summon",
                        "position": card.position,
                        "to_zone": "field",
                    },
                )
            )
        return True

    def summon_extra_deck(
        self,
        state: GameState,
        player_id: str,
        extra_card_id: str,
        material_ids: list[str],
        summon_type: str = "fusion_summon",
        position: str = "ATK",
        event_bus: EventBus | None = None,
    ) -> bool:
        """Invoca desde extra_deck (fusion, synchro, xyz, pendulum, link) validando materiales."""
        if state.phase not in ("main_1", "main_2"):
            return False
        player = state.players.get(player_id)
        if player is None:
            return False
        extra = player.zones.get("extra_deck")
        field = player.zones.get("field")
        if extra is None or field is None:
            return False
        idx = next((i for i, c in enumerate(extra.cards) if c.card_id == extra_card_id), None)
        if idx is None:
            return False
        card = extra.cards[idx]

        # Validación básica por mecánica
        if summon_type == "synchro_summon":
            # Requiere al menos 2 materiales y suma de niveles igual al nivel del Sincronía
            if len(material_ids) < 2:
                return False
        elif summon_type == "xyz_summon":
            if len(material_ids) < 2:
                return False
        elif summon_type == "link_summon":
            required_links = max(1, int(card.link_rating or card.metadata.get("link_rating", 1)))
            if len(material_ids) < 1 or len(material_ids) > required_links + 2:
                return False
        elif summon_type == "pendulum_summon":
            scale_min = card.metadata.get("scale_min")
            scale_max = card.metadata.get("scale_max")
            if scale_min is not None and scale_max is not None and not (scale_min < card.level < scale_max):
                return False

        dest_zone = "graveyard" if summon_type != "xyz_summon" else "banished"
        materials = self._collect_and_send_materials(player, material_ids, ("field", "hand"), dest_zone)
        if not materials:
            return False

        if summon_type == "synchro_summon":
            if sum(max(0, m.level) for m in materials) != max(0, card.level):
                return False
        elif summon_type == "xyz_summon":
            target_rank = max(1, int(card.rank or card.level or 1))
            if any(m.level != target_rank for m in materials):
                return False

        extra.cards.pop(idx)
        card.position = "ATK" if summon_type == "link_summon" else (position if position in ("ATK", "DEF") else "ATK")
        field.cards.append(card)

        if event_bus is not None:
            event_bus.publish(
                GameEvent(
                    event_type="MONSTER_SUMMONED",
                    actor_id=player_id,
                    payload={
                        "card_id": card.card_id,
                        "card_name": card.name,
                        "summon_type": summon_type,
                        "position": card.position,
                        "to_zone": "field",
                    },
                )
            )
        return True