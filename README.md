![Card TCG IA Banner](assets/banner.png)

# Card TCG IA — Multi-TCG AI & Duel Engine

[Español](#español) | [English](#english)

---

## Español

**Card TCG IA** es un motor modular en **Python** orientado a juegos de cartas coleccionables (TCG) con arquitectura basada en plugins, bus de eventos, narración estilo anime, integración con catálogos externos, hub unificado de jugador/torneos y suite de pruebas con `pytest`, manteniendo una separación limpia entre el backend y la futura capa de frontend en una sección independiente.

### Versión, número y etapa

- **Versión actual:** `v0.9.0-alpha`
- **Número de compilación / hito:** Hito 0.9 (Backend multi-TCG con *Duel Monsters* y *Pokémon TCG*, catálogos y validadores, integración con Narrador, Estratega y Hub unificado, y estándares de repositorio/CI).
- **Etapa del proyecto:** **Alpha — Desarrollo activo**. El núcleo del motor, *Duel Monsters* y **Pokémon TCG** están operativos en backend y validados con **23 pruebas en `pytest`**, preparando la construcción del frontend en una capa separada.

### Historial de versiones

- **`v0.9.0-alpha` (Actual):** Implementación completa del backend de **Pokémon TCG** (`PokemonTCGPlugin`, Entrenadores *Item*, *Supporter*, *Stadium* y *Tool*, Habilidades, Pokémon *Rule Box* con premios múltiples, las 5 Condiciones Especiales, cliente de catálogo/expansiones con caché en `.cache/pokemon/`, reglas de formato y validador oficial de mazos de 60 cartas), integración con `AnimeNarrator`, `HeuristicStrategist` y `PlayerHubService` (importación *Pokémon TCG Live* y estadísticas multi-TCG), y expansión de la suite a **23 pruebas en `pytest`**.
- **`v0.8.0-alpha` (Anterior):** Cierre del núcleo de *Duel Monsters* (`DuelMonsterPlugin`, zonas, fases, invocaciones, fichas, Dioses Egipcios, cadena LIFO, efectos y mecánicas avanzadas), catálogo/buscador YGOPRODeck con control de versión (`.cache/ygo/`) y hub unificado de jugador/torneos validado con **12 pruebas en `pytest`**.

### Estado del proyecto

- **Motor base (`GameEngine`, `EventBus`, modelos Pydantic):** núcleo agnóstico de partidas, turnos, fases, recursos/puntos de vida, condiciones de fin de partida y despacho de eventos.
- **Plugin Duel Monsters (`DuelMonsterPlugin`):** zonas de duelo (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), fases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Invocación Normal y Avanzada/por Tributo, Ritual, Fusión, Sincronía, Xyz, Péndulo y Enlace, colocación (`SET`) y activación de Mágicas y Trampas, Fichas (`Token`) que desaparecen al dejar el campo y mecánicas de los **Dioses Egipcios** (Slifer, Ra y Obelisco).
- **Plugin Pokémon TCG (`PokemonTCGPlugin`, `trainers_and_mechanics.py`, `catalog.py`):** zonas (`deck`, `hand`, `active`, `bench`, `prizes`, `discard`, `stadium`, `lost_zone`), fases (`draw`, `main`, `attack`, `end`), preparación con *mulligan* y premios, límite de energía por turno, evolución, retirada, cartas de Entrenador (*Item*, *Supporter*, *Stadium*, *Tool*), Habilidades, Pokémon *Rule Box* (`ex`, `V`, `VMAX`, `Radiant`, `ACE SPEC`) con premios múltiples, las 5 Condiciones Especiales, cliente de catálogo/expansiones con caché en `.cache/pokemon/`, gestión de formatos y rotación, y validador oficial de mazos de 60 cartas.
- **Cadena LIFO, efectos y mecánicas avanzadas (`chain_engine`, `card_effects`, `advanced_mechanics`):** resolución inversa en cadena (*LIFO*) con *Spell Speed* y negaciones, registro de efectos de cartas, escalas de Péndulo, desacople de materiales Xyz, cambios de posición y disparadores de fase/batalla.
- **Narración (`AnimeNarrator`) y Estratega IA (`HeuristicStrategist`):** traducción de eventos de *Duel Monsters* y *Pokémon TCG* a líneas narrativas con etiquetas y estilo dramático, y sugerencias tácticas adaptadas al TCG activo.
- **Catálogo, buscador CLI y detección de versión (`ygo_catalog.py`, `ygo_search_cli.py`, `pokemon/catalog.py`):** conexión a **YGOPRODeck API** (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), caché local en `.cache/ygo/`, descarga/apertura local de arte de cartas, comprobación automática de versión y soporte de catálogo/expansiones de **Pokémon TCG** en `.cache/pokemon/`.
- **Hub unificado de jugador y torneos (`user_hub.py`, `ygo_hub_cli.py`):** perfil del jugador, importación de listas de mazos y colección (compatible con listas de juegos móviles como *Master Duel* y *Pokémon TCG Live*), enriquecimiento de cartas con datos y arte del catálogo, validación de mazos Pokémon, registro de partidas y seguimiento de torneos nacionales e internacionales con rondas y clasificación (`standings`).
- **Pruebas automatizadas y CI (`pytest`, `.github/workflows/tests.yml`):** 23 pruebas unitarias y de integración pasando en verde, ejecutadas automáticamente mediante GitHub Actions.
- **Próximo hito:** construcción de la capa de **frontend** en una sección/módulo separado sobre el backend desacoplado.

### Requisitos

- **Python:** `3.13` o superior (probado en `Python 3.13.1` dentro de entorno virtual `.venv`).
- **Dependencias principales:** `pydantic` y `pytest` (y herramientas de `pyproject.toml` en el entorno del proyecto).
- **Control de versiones:** `Git` para seguimiento de cambios y publicación en repositorio.
- **Red y almacenamiento local:** conexión a internet para consultar catálogos externos o descargar arte, y espacio en disco para las cachés locales en `.cache/ygo/` y `.cache/pokemon/`.

### Compatibilidad en sistemas operativos

- **Windows:** **Compatible y validado** (entorno de desarrollo en Windows con `Python 3.13.1`, `pytest 9.2.0` y PowerShell).
- **Linux:** **Compatible** (el núcleo en Python, modelos Pydantic, `pytest` y clientes HTTP basados en librería estándar funcionan en distribuciones Linux estándar; la apertura de imagen desde CLI usa `xdg-open`).
- **macOS:** **Compatible** (el código Python, pruebas y consultas al catálogo funcionan en macOS; la apertura de imagen desde CLI usa `open`).

### Estructura principal

```text
src/card_tcg_ia/
├── ai/
│   ├── narrator.py               # Narrador multi-TCG estilo anime
│   └── strategist.py             # Estratega heurístico multi-TCG
├── core/
│   ├── engine.py                 # Motor principal de juego
│   ├── events.py                 # Bus de eventos y GameEvent
│   └── models.py                 # Modelos Pydantic (Card, GameState, PlayerState, Zone)
└── plugins/
    ├── __init__.py               # Registro de plugins y get_plugin()
    ├── base.py                   # Interfaz base TCGPlugin
    ├── duel_monsters/            # Plugin y reglas de Duel Monsters
    ├── pokemon/                  # Plugin estándar, entrenadores/condiciones y catálogo Pokémon
    ├── advanced_mechanics.py     # Péndulo, Xyz, Enlace, posiciones y triggers
    ├── chain_engine.py           # Cadena LIFO y Spell Speed
    ├── card_effects.py           # Registro y ejecución de efectos
    ├── ygo_catalog.py            # Cliente API YGOPRODeck, caché e imágenes
    ├── ygo_search_cli.py         # Buscador CLI y visor de arte
    ├── user_hub.py               # Hub multi-TCG: perfil, mazos, stats y torneos
    └── ygo_hub_cli.py            # Vista CLI unificada de hub, catálogo y torneos
tests/                            # Suite de 23 pruebas con pytest

# Ejecutar pruebas
pytest

# Buscar cartas en el catálogo y abrir arte de la primera coincidencia
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

# Abrir la vista unificada de perfil, mazos, catálogo y torneos
python -m card_tcg_ia.plugins.ygo_hub_cli

Legal
Card TCG IA es un proyecto independiente, no afiliado, patrocinado ni respaldado oficialmente por Konami, The Pokémon Company, Nintendo, Game Freak, Creatures ni por YGOPRODeck.

Los nombres de franquicias, juegos, mecánicas, cartas, mazos, personajes y marcas registradas pertenecen a sus respectivos titulares.

Este repositorio no aloja bases de datos oficiales propietarias de Konami ni de The Pokémon Company, ni accede de forma automatizada a cuentas privadas de juegos móviles.

Los datos de catálogo y enlaces de ilustraciones consultados mediante los clientes de catálogo provienen de fuentes públicas como YGOPRODeck API y Pokémon TCG API, sujetas a sus propios términos y límites de uso.

Derechos de autor
Copyright (c) 2026 los autores de Card TCG IA (según cada autor registrado en el historial de commits de Git).

El código fuente propio desarrollado para el motor, plugins, narrador, estratega, catálogos, hub y pruebas pertenece a sus respectivos autores en el repositorio.

Las ilustraciones, diseños oficiales de cartas, logotipos de terceros y datos de catálogo permanecen bajo los derechos de autor y políticas de sus respectivos propietarios o proveedores.

Licencia
El código fuente del proyecto se distribuye bajo la licencia MIT incluida en el archivo LICENSE en la raíz del repositorio.

Esta licencia no otorga derechos sobre marcas comerciales, logotipos ni ilustraciones oficiales de terceros.

Las contribuciones al repositorio siguen la licencia MIT aplicable al proyecto.

English
Card TCG IA is a modular Python engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external catalog integration, a unified player/tournament hub, and automated tests with pytest, keeping a clean separation between the backend and a future frontend layer in a dedicated section.

Version, Number & Stage
Current version: v0.9.0-alpha

Build / milestone number: Milestone 0.9 (Multi-TCG backend with Duel Monsters and Pokémon TCG, catalogs and validators, Narrator/Strategist/Hub integration, and repository/CI standards).

Project stage: Alpha — Active Development. The core engine, Duel Monsters, and Pokémon TCG backend modules are operational and verified with 23 passing pytest tests, preparing the frontend layer in a separate section.

Version History
v0.9.0-alpha (Current): Full implementation of the Pokémon TCG backend (PokemonTCGPlugin, Item, Supporter, Stadium, and Tool Trainers, Abilities, multi-prize Rule Box Pokémon, all 5 Special Conditions, catalog/set client with .cache/pokemon/ cache, format rules, and 60-card deck validator), integration with AnimeNarrator, HeuristicStrategist, and PlayerHubService (Pokémon TCG Live import and multi-TCG stats), and test suite expanded to 23 passing pytest tests.

v0.8.0-alpha (Previous): Completion of core Duel Monsters (DuelMonsterPlugin, zones, phases, summons, tokens, Egyptian Gods, LIFO chain, effects, and advanced mechanics), YGOPRODeck catalog/search with version checks (.cache/ygo/), and unified player/tournament hub verified with 12 passing pytest tests.

Project Status
Core Engine (GameEngine, EventBus, Pydantic models): TCG-agnostic game loop, turns, phases, resources/life points, game-over handling, and event dispatching.

Duel Monsters Plugin (DuelMonsterPlugin): duel zones (deck, extra_deck, hand, field, spell_trap_zone, field_spell, graveyard, banished), phases (draw, standby, main_1, battle, main_2, end), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap SET and activation rules, Token cards vanishing when leaving the field, and Egyptian God mechanics (Slifer, Ra, and Obelisk).

Pokémon TCG Plugin (PokemonTCGPlugin, trainers_and_mechanics.py, catalog.py): zones (deck, hand, active, bench, prizes, discard, stadium, lost_zone), phases (draw, main, attack, end), opening setup with mulligan and prizes, per-turn energy limit, evolution, retreat, Trainer cards (Item, Supporter, Stadium, Tool), Abilities, Rule Box Pokémon (ex, V, VMAX, Radiant, ACE SPEC) with multi-prize knockouts, all 5 Special Conditions, catalog/set client with .cache/pokemon/ cache, format and rotation management, and a 60-card deck validator.

LIFO Chain, Card Effects & Advanced Mechanics (chain_engine, card_effects, advanced_mechanics): reverse chain resolution (LIFO) with Spell Speed and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.

Narration (AnimeNarrator) & AI Strategist (HeuristicStrategist): converts Duel Monsters and Pokémon TCG events into styled narration lines with tags, and proposes tactical moves tailored to the active TCG.

Catalog, Search CLI & DB Version Check (ygo_catalog.py, ygo_search_cli.py, pokemon/catalog.py): YGOPRODeck API client (cardinfo.php, cardsets.php, checkDBVer.php), local .cache/ygo/ caching, local card artwork download/opening, automatic catalog version checking, and Pokémon TCG catalog/set support in .cache/pokemon/.

Unified Player & Tournament Hub (user_hub.py, ygo_hub_cli.py): player profile, decklist and collection import (supporting lists exported from mobile games such as Master Duel and Pokémon TCG Live), card enrichment with catalog stats and artwork, Pokémon deck validation, match tracking, and national/international tournament rounds and standings.

Automated Tests & CI (pytest, .github/workflows/tests.yml): 23 unit and integration tests passing, running automatically via GitHub Actions.

Next Milestone: building the frontend layer in a separate section/module on top of the decoupled backend.

Requirements
Python: 3.13 or newer (tested on Python 3.13.1 inside a .venv virtual environment).

Core dependencies: pydantic and pytest (along with the project packages configured in pyproject.toml).

Version control: Git for tracking commits and pushing to the repository.

Network & local cache: internet access to query external catalogs or download artwork, and local disk space for .cache/ygo/ and .cache/pokemon/.

Operating System Compatibility
Windows: Supported and verified (active development environment on Windows with Python 3.13.1, pytest 9.2.0, and PowerShell).

Linux: Supported (the Python engine, Pydantic models, pytest, and standard-library HTTP catalog clients run on standard Linux distributions; CLI artwork opening uses xdg-open).

macOS: Supported (the Python code, test suite, and catalog queries run on macOS; CLI artwork opening uses open).

src/card_tcg_ia/
├── ai/
│   ├── narrator.py               # Multi-TCG anime-style narrator
│   └── strategist.py             # Multi-TCG heuristic strategist
├── core/
│   ├── engine.py                 # Core game engine
│   ├── events.py                 # Event bus and GameEvent
│   └── models.py                 # Pydantic models (Card, GameState, PlayerState, Zone)
└── plugins/
    ├── __init__.py               # Plugin registry and get_plugin()
    ├── base.py                   # TCGPlugin base interface
    ├── duel_monsters/            # Duel Monsters plugin and rules
    ├── pokemon/                  # Pokémon standard plugin, trainers/conditions, and catalog
    ├── advanced_mechanics.py     # Pendulum, Xyz, Link, positions, and triggers
    ├── chain_engine.py           # LIFO chain and Spell Speed
    ├── card_effects.py           # Card effect registry and execution
    ├── ygo_catalog.py            # YGOPRODeck client, cache, and artwork
    ├── ygo_search_cli.py         # Search CLI and artwork viewer
    ├── user_hub.py               # Multi-TCG hub: profile, decks, stats, and tournaments
    └── ygo_hub_cli.py            # Unified CLI view for hub, catalog, and tournaments
tests/                            # Suite of 23 pytest tests

# Run test suite
pytest

# Search cards in the catalog and open artwork for the top match
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art

# Launch the unified player, deck, catalog, and tournament CLI view
python -m card_tcg_ia.plugins.ygo_hub_cli

Legal
Card TCG IA is an independent project, not affiliated with, sponsored by, or endorsed by Konami, The Pokémon Company, Nintendo, Game Freak, Creatures, or YGOPRODeck.

All game names, franchises, card names, decks, mechanics, characters, and trademarks are the property of their respective owners.

This repository does not bundle proprietary Konami or The Pokémon Company databases or automate access to private mobile game accounts.

Card catalog data and artwork URLs retrieved by the catalog clients come from public sources such as the YGOPRODeck API and Pokémon TCG API, subject to their own terms and rate limits.

Copyright
Copyright (c) 2026 the Card TCG IA authors (as recorded per commit author in the Git history).

Original code written for the engine, plugins, narrator, strategist, catalogs, hub, and test suite belongs to its respective authors in the repository.

Card artwork, official designs, third-party trademarks, and catalog data remain subject to the copyrights and terms of their respective owners or providers.

License
Project source code is licensed under the MIT license included in the LICENSE file at the repository root.

This license grants no rights over third-party trademarks, logos, or official card artwork.

Contributions to the repository follow the MIT license applicable to the project.
