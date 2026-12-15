from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card, GameState, PlayerState, Zone
from card_tcg_ia.plugins.base import TCGPlugin

SPELL_SUBTYPES = {"normal", "continuous", "equip", "quick_play", "ritual", "field"}
TRAP_SUBTYPES = {"normal", "continuous", "counter"}


class DuelMonsterPlugin(TCGPlugin):
    """Perfil de Yu-Gi-Oh! con zonas, fases, invocaciones y reglas de Mágicas y Trampas."""

    tcg_id = "duel_monsters"
    display_name = "Duelo de Monstruos"

    _PHASES = ["draw", "standby", "main_1", "battle", "main_2", "end"]
    _LABELS = {
        "lp": "Puntos de Vida",
        "deck": "Deck Principal",
        "extra_deck": "Deck Extra",
        "hand": "Mano",
        "field": "Zona de Monstruos",
        "spell_trap_zone": "Zona de Magias y Trampas",
        "field_spell": "Zona de Campo",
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
            "spell_trap_zone": Zone(name="spell_trap_zone", cards=[]),
            "field_spell": Zone(name="field_spell", cards=[]),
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

    def set_card(
        self,
        state: GameState,
        player_id: str,
        card_id: str,
        event_bus: EventBus | None = None,
    ) -> bool:
        """Coloca boca abajo (Set) una Mágica o Trampa desde la mano a su zona correspondiente."""
        if state.phase not in ("main_1", "main_2"):
            return False
        player = state.players.get(player_id)
        if player is None:
            return False
        hand = player.zones.get("hand")
        st_zone = player.zones.get("spell_trap_zone")
        field_spell_zone = player.zones.get("field_spell")
        if hand is None or st_zone is None:
            return False

        idx = next((i for i, c in enumerate(hand.cards) if c.card_id == card_id), None)
        if idx is None:
            return False

        card = hand.cards[idx]
        if card.card_type not in ("spell", "trap"):
            return False

        subtype = (card.card_subtype or "normal").lower()
        graveyard = player.zones.get("graveyard")

        if card.card_type == "spell" and subtype == "field" and field_spell_zone is not None:
            if len(field_spell_zone.cards) >= 1:
                old_field = field_spell_zone.cards.pop(0)
                if graveyard is not None:
                    graveyard.cards.append(old_field)
            hand.cards.pop(idx)
            card.position = "SET"
            card.metadata["set_turn"] = state.turn
            field_spell_zone.cards.append(card)
            dest_name = "field_spell"
        else:
            if len(st_zone.cards) >= 5:
                return False
            hand.cards.pop(idx)
            card.position = "SET"
            card.metadata["set_turn"] = state.turn
            st_zone.cards.append(card)
            dest_name = "spell_trap_zone"

        if event_bus is not None:
            event_bus.publish(
                GameEvent(
                    event_type="CARD_SET",
                    actor_id=player_id,
                    payload={
                        "card_id": card.card_id,
                        "card_name": card.name,
                        "card_type": card.card_type,
                        "card_subtype": subtype,
                        "to_zone": dest_name,
                        "zone_label": self.format_label(dest_name),
                    },
                )
            )
        return True

    def can_activate_spell_trap(
        self,
        state: GameState,
        player_id: str,
        card: Card,
        from_zone: str,
        in_response_to: str | None = None,
    ) -> bool:
        """Evalúa si una Mágica o Trampa puede activarse en el estado y fase actuales."""
        if card.card_type not in ("spell", "trap"):
            return False

        is_owner_turn = state.active_player_id == player_id
        subtype = (card.card_subtype or "normal").lower()
        set_turn = card.metadata.get("set_turn")

        if card.card_type == "spell":
            if subtype not in SPELL_SUBTYPES:
                return False
            if subtype == "quick_play":
                if from_zone == "hand":
                    return is_owner_turn and state.phase in ("main_1", "main_2", "battle")
                if from_zone == "spell_trap_zone":
                    return set_turn is None or set_turn < state.turn
                return False

            # Mágicas normal, continuous, equip, ritual y field se activan en fases principales del turno propio
            if not is_owner_turn or state.phase not in ("main_1", "main_2"):
                return False
            if from_zone == "spell_trap_zone" and set_turn == state.turn:
                return False
            return from_zone in ("hand", "spell_trap_zone", "field_spell")

        # Trampas (normal, continuous, counter)
        if subtype not in TRAP_SUBTYPES:
            return False
        if from_zone != "spell_trap_zone":
            return False
        if set_turn is not None and set_turn >= state.turn:
            return False
        if subtype == "counter":
            return in_response_to is not None
        return True

    def detect_playable_spells_traps(
        self,
        state: GameState,
        player_id: str,
        in_response_to: str | None = None,
    ) -> list[dict[str, str]]:
        """Detecta en tiempo real qué Mágicas o Trampas del jugador son activables ahora."""
        player = state.players.get(player_id)
        if player is None:
            return []

        playable: list[dict[str, str]] = []
        for zname in ("hand", "spell_trap_zone", "field_spell"):
            zone = player.zones.get(zname)
            if not zone:
                continue
            for card in zone.cards:
                if self.can_activate_spell_trap(
                    state=state,
                    player_id=player_id,
                    card=card,
                    from_zone=zname,
                    in_response_to=in_response_to,
                ):
                    playable.append(
                        {
                            "card_id": card.card_id,
                            "card_name": card.name,
                            "card_type": card.card_type,
                            "card_subtype": (card.card_subtype or "normal").lower(),
                            "zone": zname,
                        }
                    )
        return playable

    def activate_spell_trap(
        self,
        state: GameState,
        player_id: str,
        card_id: str,
        target_card_id: str | None = None,
        in_response_to: str | None = None,
        event_bus: EventBus | None = None,
    ) -> bool:
        """Activa una Mágica o Trampa según su subtipo y gestiona su zona final."""
        player = state.players.get(player_id)
        if player is None:
            return False

        source_zone_name: str | None = None
        card_idx: int | None = None
        for zname in ("spell_trap_zone", "field_spell", "hand"):
            zone = player.zones.get(zname)
            if not zone:
                continue
            found_idx = next((i for i, c in enumerate(zone.cards) if c.card_id == card_id), None)
            if found_idx is not None:
                source_zone_name = zname
                card_idx = found_idx
                break

        if source_zone_name is None or card_idx is None:
            return False

        source_zone = player.zones[source_zone_name]
        card = source_zone.cards[card_idx]

        if not self.can_activate_spell_trap(
            state=state,
            player_id=player_id,
            card=card,
            from_zone=source_zone_name,
            in_response_to=in_response_to,
        ):
            return False

        subtype = (card.card_subtype or "normal").lower()
        graveyard = player.zones.get("graveyard")
        st_zone = player.zones.get("spell_trap_zone")
        field_spell_zone = player.zones.get("field_spell")

        if card.card_type == "spell" and subtype == "field" and field_spell_zone is not None:
            if source_zone is not field_spell_zone:
                if len(field_spell_zone.cards) >= 1:
                    old_field = field_spell_zone.cards.pop(0)
                    if graveyard is not None:
                        graveyard.cards.append(old_field)
                source_zone.cards.pop(card_idx)
                card.position = "ATK"
                card.metadata.pop("set_turn", None)
                field_spell_zone.cards.append(card)
            else:
                card.position = "ATK"
                card.metadata.pop("set_turn", None)
            final_zone = "field_spell"
        elif subtype in ("continuous", "equip"):
            if source_zone is not st_zone and st_zone is not None:
                if len(st_zone.cards) >= 5:
                    return False
                source_zone.cards.pop(card_idx)
                st_zone.cards.append(card)
            card.position = "ATK"
            card.metadata.pop("set_turn", None)
            if subtype == "equip" and target_card_id:
                card.metadata["equipped_to"] = target_card_id
            final_zone = "spell_trap_zone"
        else:
            # normal, quick_play, ritual o trampas normal/counter van al cementerio tras resolverse
            source_zone.cards.pop(card_idx)
            card.position = "ATK"
            card.metadata.pop("set_turn", None)
            if graveyard is not None:
                graveyard.cards.append(card)
            final_zone = "graveyard"

        if event_bus is not None:
            event_bus.publish(
                GameEvent(
                    event_type="SPELL_TRAP_ACTIVATED",
                    actor_id=player_id,
                    payload={
                        "card_id": card.card_id,
                        "card_name": card.name,
                        "card_type": card.card_type,
                        "card_subtype": subtype,
                        "target_card_id": target_card_id,
                        "to_zone": final_zone,
                        "zone_label": self.format_label(final_zone),
                    },
                )
            )
        return True