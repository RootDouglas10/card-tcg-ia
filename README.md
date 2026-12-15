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

Card TCG IA is a modular Python engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external card catalog integration, a player/tournament hub, and automated tests with pytest.

Project Status
Core Engine (GameEngine, EventBus, Pydantic models): TCG-agnostic game loop, turns, phases, damage/life points, game-over handling, and event dispatching.

Duel Monsters Plugin (DuelMonsterPlugin): duel zones (deck, extra_deck, hand, field, spell_trap_zone, field_spell, graveyard, banished), phases (draw, standby, main_1, battle, main_2, end), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap SET and activation rules, Token cards vanishing when leaving the field, and Egyptian God mechanics (Slifer, Ra, and Obelisk).

LIFO Chain, Card Effects & Advanced Mechanics (chain_engine, card_effects, advanced_mechanics): reverse chain resolution (LIFO) with Spell Speed and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.

Narration (AnimeNarrator): converts game events into styled narration lines with tags.

Catalog, Search CLI & DB Version Check (ygo_catalog.py, ygo_search_cli.py): YGOPRODeck API client (cardinfo.php, cardsets.php, checkDBVer.php), local .cache/ygo/ caching, local card artwork download/opening, and automatic catalog version checking.

Unified Player & Tournament Hub (user_hub.py, ygo_hub_cli.py): player profile, decklist and collection import (supporting lists exported from mobile games such as Master Duel), card enrichment with catalog stats and artwork, match tracking, and national/international tournament rounds and standings.

Automated Tests (pytest): 12 unit and integration tests passing.

Next Milestone: implementing the base Pokémon TCG plugin (src/card_tcg_ia/plugins/pokemon.py).

Key Layout

src/card_tcg_ia/
├── ai/
│   └── narrator.py               # Duel event narrator
├── core/
│   ├── engine.py                 # Core game engine
│   ├── events.py                 # Event bus and GameEvent
│   └── models.py                 # Pydantic models (Card, GameState, PlayerState, Zone)
└── plugins/
    ├── base.py                   # TCGPlugin base interface
    ├── duel_monsters/            # Duel Monsters plugin and rules
    ├── advanced_mechanics.py     # Pendulum, Xyz, Link, positions, and triggers
    ├── chain_engine.py           # LIFO chain and Spell Speed
    ├── card_effects.py           # Card effect registry and execution
    ├── ygo_catalog.py            # YGOPRODeck client, cache, and artwork
    ├── ygo_search_cli.py         # Search CLI and artwork viewer
    ├── user_hub.py               # Profile, mobile decks/collection, stats, and tournaments
    └── ygo_hub_cli.py            # Unified CLI view for hub, catalog, and tournaments
tests/                            # pytest test suite

# Run test suite
pytest

# Search cards in the catalog and open artwork for the top match
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

# Launch the unified player, deck, catalog, and tournament CLI view
python -m card_tcg_ia.plugins.ygo_hub_cli

---

## Cómo guardar y publicar `README.md` en GitHub

<Steps>
  <Step subtitle="1 min" title="Crear README.md en la raíz del proyecto">
    En la terminal de VS Code (`(.venv) PS D:\card-tcg-ia>`)[cite: 6], ejecuta:
    ```powershell
    @'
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
    ```

    ### Comandos rápidos

    ```bash
    # Ejecutar pruebas
    pytest

    # Buscar cartas en el catálogo y abrir arte de la primera coincidencia
    python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

    # Abrir la vista unificada de perfil, mazos, catálogo y torneos
    python -m card_tcg_ia.plugins.ygo_hub_cli
    ```

    ---

    ## English

    **Card TCG IA** is a modular **Python** engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external card catalog integration, a player/tournament hub, and automated tests with `pytest`.

    ### Project Status

    * **Core Engine (`GameEngine`, `EventBus`, Pydantic models):** TCG-agnostic game loop, turns, phases, damage/life points, game-over handling, and event dispatching.
    * **Duel Monsters Plugin (`DuelMonsterPlugin`):** duel zones (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), phases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap `SET` and activation rules, `Token` cards vanishing when leaving the field, and **Egyptian God** mechanics (Slifer, Ra, and Obelisk).
    * **LIFO Chain, Card Effects & Advanced Mechanics (`chain_engine`, `card_effects`, `advanced_mechanics`):** reverse chain resolution (*LIFO*) with *Spell Speed* and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.
    * **Narration (`AnimeNarrator`):** converts game events into styled narration lines with tags.
    * **Catalog, Search CLI & DB Version Check (`ygo_catalog.py`, `ygo_search_cli.py`):** **YGOPRODeck API** client (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), local `.cache/ygo/` caching, local card artwork download/opening, and automatic catalog version checking.
    * **Unified Player & Tournament Hub (`user_hub.py`, `ygo_hub_cli.py`):** player profile, decklist and collection import (supporting lists exported from mobile games such as *Master Duel*), card enrichment with catalog stats and artwork, match tracking, and national/international tournament rounds and standings.
    * **Automated Tests (`pytest`):** 12 unit and integration tests passing.
    * **Next Milestone:** implementing the base **Pokémon TCG** plugin (`src/card_tcg_ia/plugins/pokemon.py`).

    ### Key Layout

    ```text
    src/card_tcg_ia/
    ├── ai/
    │   └── narrator.py               # Duel event narrator
    ├── core/
    │   ├── engine.py                 # Core game engine
    │   ├── events.py                 # Event bus and GameEvent
    │   └── models.py                 # Pydantic models (Card, GameState, PlayerState, Zone)
    └── plugins/
        ├── base.py                   # TCGPlugin base interface
        ├── duel_monsters/            # Duel Monsters plugin and rules
        ├── advanced_mechanics.py     # Pendulum, Xyz, Link, positions, and triggers
        ├── chain_engine.py           # LIFO chain and Spell Speed
        ├── card_effects.py           # Card effect registry and execution
        ├── ygo_catalog.py            # YGOPRODeck client, cache, and artwork
        ├── ygo_search_cli.py         # Search CLI and artwork viewer
        ├── user_hub.py               # Profile, mobile decks/collection, stats, and tournaments
        └── ygo_hub_cli.py            # Unified CLI view for hub, catalog, and tournaments
    tests/                            # pytest test suite
    ```

    ### Quick Commands

    ```bash
    # Run test suite
    pytest

    # Search cards in the catalog and open artwork for the top match
    python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

    # Launch the unified player, deck, catalog, and tournament CLI view
    python -m card_tcg_ia.plugins.ygo_hub_cli
    ```
    '@ | Set-Content -Path "README.md" -Encoding utf8
    ```
    *Verification:* Ejecuta `Test-Path "README.md"` y confirma que devuelve `True`.
  </Step>
  <Step subtitle="1 min" title="Subir README.md a GitHub">
    Ejecuta en la terminal (`(.venv) PS D:\card-tcg-ia>`)[cite: 6]:
    ```powershell
    git add README.md
    git commit -m "docs: agrega README bilingue en espanol e ingles con el estado del proyecto"
    git push
    ```
    *Verification:* `git push` actualiza `origin/master` y al recargar la página principal del repositorio en GitHub aparece el `README` renderizado.
  </Step>
</Steps>

<ElicitationsGroup message="¿Cómo quedó el README en tu repositorio?">
  <Elicitation label="README publicado en GitHub" query="¡Listo! Ya subí el README.md a GitHub y se ve en el repositorio."/>
  <Elicitation label="Ajustar algo del README" query="Quiero agregar o cambiar algún detalle en el README antes de continuar."/>
  <Elicitation label="Arrancar plugin de Pokémon" query="Ya quedó publicado el README; arranquemos con el plugin base de Pokémon TCG."/>
</ElicitationsGroup>
