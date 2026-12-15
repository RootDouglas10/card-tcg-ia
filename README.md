# Card TCG IA — Multi-TCG AI & Duel Engine

[Español](#español) | [English](#english)

---

## Español

**Card TCG IA** es un motor modular en **Python** orientado a juegos de cartas coleccionables (TCG) con arquitectura basada en plugins, bus de eventos, narración estilo anime, integración con catálogo externo, hub de jugador/torneos y suite de pruebas con `pytest`.

### Estado del proyecto

* **Motor base (`GameEngine`, `EventBus`, modelos Pydantic):** núcleo agnóstico de partidas, turnos, fases, daño/puntos de vida, condiciones de fin de partida y despacho de eventos.
* **Plugin Duel Monsters (`DuelMonsterPlugin`):** zonas de duelo (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), fases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Invocación Normal y Avanzada/por Tributo, Ritual, Fusión, Sincronía, Xyz, Péndulo y Enlace, colocación (`SET`) y activación de Mágicas y Trampas, Fichas (`Token`) que desaparecen al dejar el campo y mecánicas de los **Dioses Egipcios** (Slifer, Ra y Obelisco).
* **Cadena LIFO, efectos y mecánicas avanzadas (`chain_engine`, `card_effects`, `advanced_mechanics`):** resolución inversa en cadena (*LIFO*) con *Spell Speed* y negaciones, registro de efectos de cartas, escalas de Péndulo, desacople de materiales Xyz, cambios de posición y disparadores de fase/batalla.
* **Narración (`AnimeNarrator`):** traducción de eventos del duelo a líneas narrativas con etiquetas y estilo dramático.
* **Catálogo, buscador CLI y detección de versión (`ygo_catalog.py`, `ygo_search_cli.py`):** conexión a **YGOPRODeck API** (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), caché local en `.cache/ygo/`, descarga/apertura local de arte de cartas y comprobación automática de versión de base de datos.
* **Hub unificado de jugador y torneos (`user_hub.py`, `ygo_hub_cli.py`):** perfil del duelista, importación de listas de mazos y colección (compatible con listas exportadas de juegos móviles como *Master Duel*), enriquecimiento de cartas con datos y arte del catálogo, registro de partidas y seguimiento de torneos nacionales e internacionales con rondas y clasificación (`standings`).
* **Pruebas automatizadas (`pytest`):** 12 pruebas unitarias y de integración pasando en verde.
* **Próximo hito:** implementación del plugin base de **Pokémon TCG** (`src/card_tcg_ia/plugins/pokemon.py`).

### Estructura principal

```text
src/card_tcg_ia/
├── ai/
│   └── narrator.py               # Narrador de eventos del duelo
├── core/
│   ├── engine.py                 # Motor principal de juego
│   ├── events.py                 # Bus de eventos y GameEvent
│   └── models.py                 # Modelos Pydantic (Card, GameState, PlayerState, Zone)
└── plugins/
    ├── base.py                   # Interfaz base TCGPlugin
    ├── duel_monsters/            # Plugin y reglas de Duel Monsters
    ├── advanced_mechanics.py     # Péndulo, Xyz, Enlace, posiciones y triggers
    ├── chain_engine.py           # Cadena LIFO y Spell Speed
    ├── card_effects.py           # Registro y ejecución de efectos
    ├── ygo_catalog.py            # Cliente API YGOPRODeck, caché e imágenes
    ├── ygo_search_cli.py         # Buscador CLI y visor de arte
    ├── user_hub.py               # Perfil, colección/mazos móviles, stats y torneos
    └── ygo_hub_cli.py            # Vista CLI unificada de hub, catálogo y torneos
tests/                            # Suite de pruebas con pytest

# Ejecutar pruebas
pytest

# Buscar cartas en el catálogo y abrir arte de la primera coincidencia
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

# Abrir la vista unificada de perfil, mazos, catálogo y torneos
python -m card_tcg_ia.plugins.ygo_hub_cli
