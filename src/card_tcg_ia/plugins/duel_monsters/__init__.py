from card_tcg_ia.core.events import EventBus, GameEvent
from card_tcg_ia.core.models import Card, GameState, PlayerState, Zone
from card_tcg_ia.plugins.base import TCGPlugin
from card_tcg_ia.plugins.advanced_mechanics import AdvancedDuelMechanics
from card_tcg_ia.plugins.chain_engine import ChainResolver
from card_tcg_ia.plugins.card_effects import CardEffectRegistry
from card_tcg_ia.plugins.advanced_mechanics import AdvancedDuelMechanics
from card_tcg_ia.plugins.chain_engine import ChainResolver
from card_tcg_ia.plugins.card_effects import CardEffectRegistry

SPELL_SUBTYPES = {"normal", "continuous", "equip", "quick_play", "ritual", "field"}
TRAP_SUBTYPES = {"normal", "continuous", "counter"}
EGYPTIAN_GODS = {"slifer", "ra", "obelisk"}


class DuelMonsterPlugin(TCGPlugin):
    """Perfil de Yu-Gi-Oh! con zonas, invocaciones, Mágicas/Trampas, Tokens y Dioses Egipcios."""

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

    def _is_token(self, card: Card) -> bool:
        return card.card_type.lower() == "token" or bool(card.metadata.get("is_token"))

    def _send_card_to_graveyard_or_vanish(self, player: PlayerState, card: Card) -> None:
        """Las fichas (Token) nunca van al cementerio; desaparecen al dejar el campo."""
        if self._is_token(card):
            return
        graveyard = player.zones.get("graveyard")
        if graveyard is not None:
            graveyard.cards.append(card)

    def create_token(
        self,
        state: GameState,
        player_id: str,
        token_id: str,
        name: str = "Ficha",
        atk: int = 0,
        defense: int = 0,
        level: int = 1,
        position: str = "ATK",
        event_bus: EventBus | None = None,
    ) -> bool:
        """Crea una carta de tipo Token en la zona de monstruos (field)."""
        player = state.players.get(player_id)
        if player is None:
            return False
        field_zone = player.zones.get("field")
        if field_zone is None:
            return False
        token = Card(
            card_id=token_id,
            name=name,
            card_type="token",
            card_subtype="token",
            atk=atk,
            defense=defense,
            level=level,
            position=position if position in ("ATK", "DEF") else "ATK",
            metadata={"is_token": True},
        )
        field_zone.cards.append(token)
        if event_bus is not None:
            event_bus.publish(
                GameEvent(
                    event_type="TOKEN_CREATED",
                    actor_id=player_id,
                    payload={
                        "card_id": token.card_id,
                        "card_name": token.name,
                        "position": token.position,
                    },
                )
            )
        return True

    def _god_key(self, card: Card) -> str | None:
        raw = str(card.metadata.get("god_key") or card.card_subtype or "").lower()
        if raw in EGYPTIAN_GODS:
            return raw
        cname = card.name.lower()
        if "slifer" in cname or "cielo" in cname:
            return "slifer"
        if "ra" in cname or "alado" in cname:
            return "ra"
        if "obelisk" in cname or "obelisco" in cname:
            return "obelisk"
        return None

    def required_tributes(self, card: Card) -> int:
        """Calcula los tributos requeridos: 3 para Dioses Egipcios, o según nivel."""
        if self._god_key(card) is not None:
            return 3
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

        remaining_field: list[Card] = []
        tributed_names: list[str] = []

        for fc in field_zone.cards:
            if fc.card_id in tribute_set:
                tributed_names.append(fc.name)
                self._send_card_to_graveyard_or_vanish(player, fc)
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

    def summon_or_activate_egyptian_god(
        self,
        state: GameState,
        player_id: str,
        god_card_id: str,
        tribute_card_ids: list[str] | None = None,
        effect_mode: str = "summon",
        lp_cost: int = 0,
        target_player_id: str | None = None,
        position: str = "ATK",
        event_bus: EventBus | None = None,
    ) -> bool:
        """Función exclusiva para invocar y activar efectos de Slifer, Ra y Obelisco."""
        player = state.players.get(player_id)
        if player is None:
            return False
        hand_zone = player.zones.get("hand")
        field_zone = player.zones.get("field")
        if hand_zone is None or field_zone is None:
            return False

        if effect_mode == "summon":
            idx = next((i for i, c in enumerate(hand_zone.cards) if c.card_id == god_card_id), None)
            if idx is None:
                return False
            god_card = hand_zone.cards[idx]
            god_key = self._god_key(god_card)
            if god_key is None:
                return False

            ok = self.summon_monster(
                state=state,
                player_id=player_id,
                card_id=god_card_id,
                tribute_card_ids=tribute_card_ids,
                position=position,
                event_bus=event_bus,
            )
            if not ok:
                return False

            if god_key == "obelisk":
                god_card.atk = 4000
                god_card.defense = 4000
            elif god_key == "slifer":
                hand_count = len(hand_zone.cards)
                god_card.atk = hand_count * 1000
                god_card.defense = hand_count * 1000
            elif god_key == "ra":
                god_card.atk = max(0, int(god_card.atk))
                god_card.defense = max(0, int(god_card.defense))

            if event_bus is not None:
                event_bus.publish(
                    GameEvent(
                        event_type="EGYPTIAN_GOD_EFFECT",
                        actor_id=player_id,
                        payload={
                            "god": god_key,
                            "card_id": god_card.card_id,
                            "card_name": god_card.name,
                            "effect": "divine_summon",
                            "atk": god_card.atk,
                            "defense": god_card.defense,
                        },
                    )
                )
            return True

        # Activar efecto de un Dios Egipcio ya en campo
        god_card = next((c for c in field_zone.cards if c.card_id == god_card_id), None)
        if god_card is None:
            return False
        god_key = self._god_key(god_card)
        if god_key is None:
            return False

        if god_key == "obelisk" and effect_mode == "tribute_destroy_all":
            tributes = list(tribute_card_ids or [])
            if len(tributes) < 2:
                return False
            tribute_set = set(tributes[:2])
            kept_own: list[Card] = []
            removed_count = 0
            for fc in field_zone.cards:
                if fc.card_id in tribute_set and fc.card_id != god_card.card_id:
                    removed_count += 1
                    self._send_card_to_graveyard_or_vanish(player, fc)
                else:
                    kept_own.append(fc)
            if removed_count < 2:
                return False
            field_zone.cards = kept_own

            rival_id = target_player_id or next((pid for pid in state.players if pid != player_id), "")
            rival = state.players.get(rival_id)
            destroyed_names: list[str] = []
            if rival is not None and "field" in rival.zones:
                for rc in rival.zones["field"].cards:
                    destroyed_names.append(rc.name)
                    self._send_card_to_graveyard_or_vanish(rival, rc)
                rival.zones["field"].cards.clear()

            if event_bus is not None:
                event_bus.publish(
                    GameEvent(
                        event_type="EGYPTIAN_GOD_EFFECT",
                        actor_id=player_id,
                        payload={
                            "god": "obelisk",
                            "card_id": god_card.card_id,
                            "card_name": god_card.name,
                            "effect": "tribute_destroy_all",
                            "destroyed_cards": destroyed_names,
                        },
                    )
                )
            return True

        if god_key == "slifer" and effect_mode == "refresh_stats":
            hand_count = len(hand_zone.cards)
            god_card.atk = hand_count * 1000
            god_card.defense = hand_count * 1000
            if event_bus is not None:
                event_bus.publish(
                    GameEvent(
                        event_type="EGYPTIAN_GOD_EFFECT",
                        actor_id=player_id,
                        payload={
                            "god": "slifer",
                            "card_id": god_card.card_id,
                            "card_name": god_card.name,
                            "effect": "refresh_stats",
                            "atk": god_card.atk,
                            "defense": god_card.defense,
                        },
                    )
                )
            return True

        if god_key == "ra" and effect_mode == "lp_to_atk":
            current_lp = int(player.resources.get("lp", 0))
            max_payable = max(0, current_lp - 1)
            paid = min(max(0, int(lp_cost)), max_payable)
            if paid <= 0:
                return False
            player.resources["lp"] = current_lp - paid
            god_card.atk += paid
            god_card.defense += paid
            if event_bus is not None:
                event_bus.publish(
                    GameEvent(
                        event_type="EGYPTIAN_GOD_EFFECT",
                        actor_id=player_id,
                        payload={
                            "god": "ra",
                            "card_id": god_card.card_id,
                            "card_name": god_card.name,
                            "effect": "lp_to_atk",
                            "lp_paid": paid,
                            "remaining_lp": player.resources["lp"],
                            "atk": god_card.atk,
                        },
                    )
                )
            return True

        return False

    def _collect_and_send_materials(
        self,
        player: PlayerState,
        material_ids: list[str],
        source_zones: tuple[str, ...],
        destination_zone: str = "graveyard",
    ) -> list[Card] | None:
        """Busca materiales únicos en las zonas indicadas y los mueve (tokens desaparecen)."""
        if not material_ids or len(set(material_ids)) != len(material_ids):
            return None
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
                for item in found:
                    orig = player.zones.get(source_zones[0])
                    if orig is not None:
                        orig.cards.append(item)
                return None
        for mat in found:
            if self._is_token(mat):
                continue
            dest = player.zones.get(destination_zone)
            if dest is not None:
                dest.cards.append(mat)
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
                if graveyard and m in graveyard.cards:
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

        if summon_type == "synchro_summon":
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
                if graveyard is not None and not self._is_token(old_field):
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

            if not is_owner_turn or state.phase not in ("main_1", "main_2"):
                return False
            if from_zone == "spell_trap_zone" and set_turn == state.turn:
                return False
            return from_zone in ("hand", "spell_trap_zone", "field_spell")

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
                    if graveyard is not None and not self._is_token(old_field):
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

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.chains = ChainResolver(event_bus=event_bus)
        self.effects = CardEffectRegistry()
        self.advanced = AdvancedDuelMechanics()

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.chains = ChainResolver(event_bus=event_bus)
        self.effects = CardEffectRegistry()
        self.advanced = AdvancedDuelMechanics()