# Card TCG IA — Multi-TCG AI & Duel Engine

[Español](#español) | [English](#english)

---

## Español

**Card TCG IA** es un motor modular en **Python** orientado a juegos de cartas coleccionables (TCG) con arquitectura basada en plugins, bus de eventos, narración estilo anime, integración con catálogo externo, hub de jugador/torneos y suite de pruebas con `pytest`[cite: 9, 10].

### Versión, número y etapa

* **Versión actual:** `v0.8.0-alpha`
* **Número de compilación / hito:** Hito 0.8 (Cierre del núcleo de *Duel Monsters*, catálogo/buscador YGOPRODeck con control de versión y hub unificado de jugador/torneos).
* **Etapa del proyecto:** **Alpha — Desarrollo activo**. El módulo de *Duel Monsters* y su buscador/hub están operativos y validados con **12 pruebas en `pytest`**, mientras se inicia la transición hacia el plugin base de **Pokémon TCG**.[cite: 9]

### Estado del proyecto

* **Motor base (`GameEngine`, `EventBus`, modelos Pydantic):** núcleo agnóstico de partidas, turnos, fases, daño/puntos de vida, condiciones de fin de partida y despacho de eventos.
* **Plugin Duel Monsters (`DuelMonsterPlugin`):** zonas de duelo (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), fases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Invocación Normal y Avanzada/por Tributo, Ritual, Fusión, Sincronía, Xyz, Péndulo y Enlace, colocación (`SET`) y activación de Mágicas y Trampas, Fichas (`Token`) que desaparecen al dejar el campo y mecánicas de los **Dioses Egipcios** (Slifer, Ra y Obelisco).
* **Cadena LIFO, efectos y mecánicas avanzadas (`chain_engine`, `card_effects`, `advanced_mechanics`):** resolución inversa en cadena (*LIFO*) con *Spell Speed* y negaciones, registro de efectos de cartas, escalas de Péndulo, desacople de materiales Xyz, cambios de posición y disparadores de fase/batalla.
* **Narración (`AnimeNarrator`):** traducción de eventos del duelo a líneas narrativas con etiquetas y estilo dramático.
* **Catálogo, buscador CLI y detección de versión (`ygo_catalog.py`, `ygo_search_cli.py`):** conexión a **YGOPRODeck API** (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), caché local en `.cache/ygo/`, descarga/apertura local de arte de cartas y comprobación automática de versión de base de datos.
* **Hub unificado de jugador y torneos (`user_hub.py`, `ygo_hub_cli.py`):** perfil del duelista, importación de listas de mazos y colección (compatible con listas exportadas de juegos móviles como *Master Duel*), enriquecimiento de cartas con datos y arte del catálogo, registro de partidas y seguimiento de torneos nacionales e internacionales con rondas y clasificación (`standings`).
* **Pruebas automatizadas (`pytest`):** 12 pruebas unitarias y de integración pasando en verde.
* **Próximo hito:** implementación del plugin base de **Pokémon TCG** (`src/card_tcg_ia/plugins/pokemon.py`).[cite: 9, 10]

### Requisitos

* **Python:** `3.13` o superior (probado en `Python 3.13.1` dentro de entorno virtual `.venv`).
* **Dependencias principales:** `pydantic` y `pytest` (y herramientas de `pyproject.toml` en el entorno del proyecto).
* **Control de versiones:** `Git` para seguimiento de cambios y publicación en repositorio.
* **Red y almacenamiento local:** conexión a internet para consultar la API de YGOPRODeck o descargar arte, y espacio en disco para la caché local en `.cache/ygo/`.

### Compatibilidad en sistemas operativos

* **Windows:** **Compatible y validado** (entorno de desarrollo en Windows con `Python 3.13.1`, `pytest 9.2.0` y PowerShell).
* **Linux:** **Compatible** (el núcleo en Python, modelos Pydantic, `pytest` y clientes HTTP basados en librería estándar funcionan en distribuciones Linux estándar; la apertura de imagen desde CLI usa `xdg-open`).
* **macOS:** **Compatible** (el código Python, pruebas y consultas al catálogo funcionan en macOS; la apertura de imagen desde CLI usa `open`).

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

### Legal

**Card TCG IA** es un proyecto independiente, no afiliado, patrocinado ni respaldado oficialmente por Konami, The Pokémon Company, Nintendo, Game Freak, Creatures ni por YGOPRODeck.

* Los nombres de franquicias, juegos, mecánicas, cartas, mazos, personajes y marcas registradas pertenecen a sus respectivos titulares.
* Este repositorio no aloja bases de datos oficiales propietarias de Konami ni accede de forma automatizada a cuentas privadas de juegos móviles.
* Los datos de catálogo y enlaces de ilustraciones consultados mediante el cliente de catálogo provienen de la API pública de **YGOPRODeck**, sujeta a sus propios términos y límites de uso.[cite: 8]

---

### Derechos de autor

Copyright (c) 2026 los autores de **Card TCG IA** (según cada autor registrado en el historial de commits de Git).

* El código fuente propio desarrollado para el motor, plugins, narrador, catálogo, hub y pruebas pertenece a sus respectivos autores en el repositorio.
* Las ilustraciones, diseños oficiales de cartas, logotipos de terceros y datos de catálogo permanecen bajo los derechos de autor y políticas de sus respectivos propietarios o proveedores.[cite: 8]

---

### Licencia

Los términos de licencia del código del proyecto se rigen por el archivo `LICENSE` incluido en la raíz del repositorio (si aún no está creado o actualizado en el repositorio, se recomienda añadir un archivo `LICENSE` explícito antes de distribuir).

* Esta sección de licencia no otorga derechos sobre marcas comerciales, logotipos ni ilustraciones oficiales de terceros.
* Las contribuciones al repositorio siguen la licencia aplicable de los archivos modificados.[cite: 8]

---

## English

**Card TCG IA** is a modular **Python** engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external card catalog integration, a player/tournament hub, and automated tests with `pytest`[cite: 9, 10].

### Version, Number & Stage

* **Current version:** `v0.8.0-alpha`
* **Build / milestone number:** Milestone 0.8 (Completion of core *Duel Monsters* rules, YGOPRODeck catalog/search with version checks, and unified player/tournament hub).
* **Project stage:** **Alpha — Active Development**. The *Duel Monsters* module, catalog searcher, and hub are operational and verified with **12 passing `pytest` tests**, while work transitions toward the base **Pokémon TCG** plugin.[cite: 9]

### Project Status

* **Core Engine (`GameEngine`, `EventBus`, Pydantic models):** TCG-agnostic game loop, turns, phases, damage/life points, game-over handling, and event dispatching.
* **Duel Monsters Plugin (`DuelMonsterPlugin`):** duel zones (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), phases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap `SET` and activation rules, `Token` cards vanishing when leaving the field, and **Egyptian God** mechanics (Slifer, Ra, and Obelisk).
* **LIFO Chain, Card Effects & Advanced Mechanics (`chain_engine`, `card_effects`, `advanced_mechanics`):** reverse chain resolution (*LIFO*) with *Spell Speed* and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.
* **Narration (`AnimeNarrator`):** converts game events into styled narration lines with tags.
* **Catalog, Search CLI & DB Version Check (`ygo_catalog.py`, `ygo_search_cli.py`):** **YGOPRODeck API** client (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), local `.cache/ygo/` caching, local card artwork download/opening, and automatic catalog version checking.
* **Unified Player & Tournament Hub (`user_hub.py`, `ygo_hub_cli.py`):** player profile, decklist and collection import (supporting lists exported from mobile games such as *Master Duel*), card enrichment with catalog stats and artwork, match tracking, and national/international tournament rounds and standings.
* **Automated Tests (`pytest`):** 12 unit and integration tests passing.
* **Next Milestone:** implementing the base **Pokémon TCG** plugin (`src/card_tcg_ia/plugins/pokemon.py`).[cite: 9, 10]

### Requirements

* **Python:** `3.13` or newer (tested on `Python 3.13.1` inside a `.venv` virtual environment).
* **Core dependencies:** `pydantic` and `pytest` (along with the project packages configured in `pyproject.toml`).
* **Version control:** `Git` for tracking commits and pushing to the repository.
* **Network & local cache:** internet access to query the YGOPRODeck API or download artwork, and local disk space for `.cache/ygo/`.

### Operating System Compatibility

* **Windows:** **Supported and verified** (active development environment on Windows with `Python 3.13.1`, `pytest 9.2.0`, and PowerShell).
* **Linux:** **Supported** (the Python engine, Pydantic models, `pytest`, and standard-library HTTP catalog client run on standard Linux distributions; CLI artwork opening uses `xdg-open`).
* **macOS:** **Supported** (the Python code, test suite, and catalog queries run on macOS; CLI artwork opening uses `open`).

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

---

### Legal

**Card TCG IA** is an independent project, not affiliated with, sponsored by, or endorsed by Konami, The Pokémon Company, Nintendo, Game Freak, Creatures, or YGOPRODeck.

* All game names, franchises, card names, decks, mechanics, characters, and trademarks are the property of their respective owners.
* This repository does not bundle proprietary Konami databases or automate access to private mobile game accounts.
* Card catalog data and artwork URLs retrieved by the catalog client come from the public **YGOPRODeck API**, subject to its own terms and rate limits.[cite: 8]

---

### Copyright

Copyright (c) 2026 the **Card TCG IA** authors (as recorded per commit author in the Git history).

* Original code written for the engine, plugins, narrator, catalog client, hub, and test suite belongs to its respective authors in the repository.
* Card artwork, official designs, third-party trademarks, and catalog data remain subject to the copyrights and terms of their respective owners or providers.[cite: 8]

---

### License

Project source code licensing is governed by the `LICENSE` file in the repository root (if no `LICENSE` file is present yet, adding an explicit `LICENSE` file is recommended before distribution).

* This license section grants no rights over third-party trademarks, logos, or official card artwork.
* Contributions to the repository follow the license applicable to the files they modify.[cite: 8]
