from card_tcg_ia.core.models import GameState, PlayerState, Zone
from card_tcg_ia.plugins.base import TCGPlugin


class DuelMonsterPlugin(TCGPlugin):
    """Perfil estilo duelo de monstruos para validar mecánicas y zonas de Yu-Gi-Oh!."""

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