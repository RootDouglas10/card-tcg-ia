from card_tcg_ia.plugins.base import TCGPlugin
from card_tcg_ia.plugins.duel_monsters import DuelMonsterPlugin
from card_tcg_ia.plugins.pokemon import PokemonTCGPlugin

PLUGIN_REGISTRY: dict[str, type[TCGPlugin]] = {
    DuelMonsterPlugin.tcg_id: DuelMonsterPlugin,
    PokemonTCGPlugin.tcg_id: PokemonTCGPlugin,
}


def get_plugin(tcg_id: str) -> TCGPlugin:
    """Instancia el plugin registrado según su identificador ('duel_monsters', 'pokemon', etc.)."""
    key = tcg_id.strip().lower()
    plugin_cls = PLUGIN_REGISTRY.get(key)
    if plugin_cls is None:
        available = ", ".join(sorted(PLUGIN_REGISTRY.keys()))
        raise KeyError(f"Plugin TCG no registrado: '{tcg_id}'. Disponibles: {available}")
    return plugin_cls()


__all__ = [
    "DuelMonsterPlugin",
    "PLUGIN_REGISTRY",
    "PokemonTCGPlugin",
    "TCGPlugin",
    "get_plugin",
]
