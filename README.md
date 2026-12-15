![Card TCG IA Banner](assets/banner.png)

# Card TCG IA — Multi-TCG AI & Duel Engine

**Card TCG IA** is a modular **Python** engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external catalog integration, a unified player/tournament hub, and automated tests with `pytest`, keeping a clean separation between the backend and a future frontend layer in a dedicated section.

### Version, Number & Stage

- **Current version:** `v0.9.0-alpha`
- **Build / milestone number:** Milestone 0.9 (Multi-TCG backend with *Duel Monsters* and *Pokémon TCG*, catalogs and validators, Narrator/Strategist/Hub integration, and repository/CI standards).
- **Project stage:** **Alpha — Active Development**. The core engine, *Duel Monsters*, and **Pokémon TCG** backend modules are operational and verified with **23 passing `pytest` tests**, preparing the frontend layer in a separate section.

### Version History

- **`v0.9.0-alpha` (Current):** Full implementation of the **Pokémon TCG** backend (`PokemonTCGPlugin`, *Item*, *Supporter*, *Stadium*, and *Tool* Trainers, Abilities, multi-prize *Rule Box* Pokémon, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache, format rules, and 60-card deck validator), integration with `AnimeNarrator`, `HeuristicStrategist`, and `PlayerHubService` (*Pokémon TCG Live* import and multi-TCG stats), and test suite expanded to **23 passing `pytest` tests**.
- **`v0.8.0-alpha` (Previous):** Completion of core *Duel Monsters* (`DuelMonsterPlugin`, zones, phases, summons, tokens, Egyptian Gods, LIFO chain, effects, and advanced mechanics), YGOPRODeck catalog/search with version checks (`.cache/ygo/`), and unified player/tournament hub verified with **12 passing `pytest` tests**.

### Project Status

- **Core Engine (`GameEngine`, `EventBus`, Pydantic models):** TCG-agnostic game loop, turns, phases, resources/life points, game-over handling, and event dispatching.
- **Duel Monsters Plugin (`DuelMonsterPlugin`):** duel zones (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), phases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap `SET` and activation rules, `Token` cards vanishing when leaving the field, and **Egyptian God** mechanics (Slifer, Ra, and Obelisk).
- **Pokémon TCG Plugin (`PokemonTCGPlugin`, `trainers_and_mechanics.py`, `catalog.py`):** zones (`deck`, `hand`, `active`, `bench`, `prizes`, `discard`, `stadium`, `lost_zone`), phases (`draw`, `main`, `attack`, `end`), opening setup with *mulligan* and prizes, per-turn energy limit, evolution, retreat, Trainer cards (*Item*, *Supporter*, *Stadium*, *Tool*), Abilities, *Rule Box* Pokémon (`ex`, `V`, `VMAX`, `Radiant`, `ACE SPEC`) with multi-prize knockouts, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache, format and rotation management, and a 60-card deck validator.
- **LIFO Chain, Card Effects & Advanced Mechanics (`chain_engine`, `card_effects`, `advanced_mechanics`):** reverse chain resolution (*LIFO*) with *Spell Speed* and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.
- **Narration (`AnimeNarrator`) & AI Strategist (`HeuristicStrategist`):** converts *Duel Monsters* and *Pokémon TCG* events into styled narration lines with tags, and proposes tactical moves tailored to the active TCG.
- **Catalog, Search CLI & DB Version Check (`ygo_catalog.py`, `ygo_search_cli.py`, `pokemon/catalog.py`):** **YGOPRODeck API** client (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), local `.cache/ygo/` caching, local card artwork download/opening, automatic catalog version checking, and **Pokémon TCG** catalog/set support in `.cache/pokemon/`.
- **Unified Player & Tournament Hub (`user_hub.py`, `ygo_hub_cli.py`):** player profile, decklist and collection import (supporting lists exported from mobile games such as *Master Duel* and *Pokémon TCG Live*), card enrichment with catalog stats and artwork, Pokémon deck validation, match tracking, and national/international tournament rounds and standings.
- **Automated Tests & CI (`pytest`, `.github/workflows/tests.yml`):** 23 unit and integration tests passing, running automatically via GitHub Actions.
- **Next Milestone:** building the **frontend** layer in a separate section/module on top of the decoupled backend.

### Requirements

- **Python:** `3.13` or newer (tested on `Python 3.13.1` inside a `.venv` virtual environment).
- **Core dependencies:** `pydantic` and `pytest` (along with the project packages configured in `pyproject.toml`).
- **Version control:** `Git` for tracking commits and pushing to the repository.
- **Network & local cache:** internet access to query external catalogs or download artwork, and local disk space for `.cache/ygo/` and `.cache/pokemon/`.

### Operating System Compatibility

- **Windows:** **Supported and verified** (active development environment on Windows with `Python 3.13.1`, `pytest 9.2.0`, and PowerShell).
- **Linux:** **Supported** (the Python engine, Pydantic models, `pytest`, and standard-library HTTP catalog clients run on standard Linux distributions; CLI artwork opening uses `xdg-open`).
- **macOS:** **Supported** (the Python code, test suite, and catalog queries run on macOS; CLI artwork opening uses `open`).

### Legal

Card TCG IA is an independent project, not affiliated with, sponsored by, or endorsed by Konami, The Pokémon Company, Nintendo, Game Freak, Creatures, or YGOPRODeck.

- **All game names, franchises, card names, decks, mechanics, characters, and trademarks are the property of their respective owners.**

- **This repository does not bundle proprietary Konami or The Pokémon Company databases or automate access to private mobile game accounts.**

- **Card catalog data and artwork URLs retrieved by the catalog clients come from public sources such as the YGOPRODeck API and Pokémon TCG API, subject to their own terms and rate limits.**

### Copyright
- **Copyright (c) 2026 the Card TCG IA authors (as recorded per commit author in the Git history).**

- **Original code written for the engine, plugins, narrator, strategist, catalogs, hub, and test suite belongs to its respective authors in the repository.**

- **Card artwork, official designs, third-party trademarks, and catalog data remain subject to the copyrights and terms of their respective owners or providers.**

### License
- **Project source code is licensed under the MIT license included in the LICENSE file at the repository root.**

- **This license grants no rights over third-party trademarks, logos, or official card artwork.**

- **Contributions to the repository follow the MIT license applicable to the project.**
- 
### Key Layout

```text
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
```

### Run test suite
```text
pytest
```

### Search cards in the catalog and open artwork
```text
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art
```

### Launch the unified player, deck, catalog, and tournament CLI view
```text
python -m card_tcg_ia.plugins.ygo_hub_cli
```
