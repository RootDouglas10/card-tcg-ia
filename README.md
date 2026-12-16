![Card TCG IA Banner](assets/banner.png)

# Card TCG IA — Multi-TCG AI & Duel Engine

**Card TCG IA** is a modular **Python** engine for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external catalog integration, a unified player/tournament hub, an interactive CLI entry point, and automated tests with `pytest`.

### Version, Number & Stage

- **Current version:** `0.1.0-alpha.1`
- **Build / milestone number:** Unified CLI, Interactive Selector & Post-Duel Menu (`0.1.0-alpha.1`)
- **Project stage:** **Alpha — Active Development**. The core engine, **Yu-Gi-Oh! (Duel Monsters)**, **Pokémon TCG**, and **Magic: The Gathering** backend modules, unified CLI entry point (`src/card_tcg_ia/main.py`), and interactive menus are operational and verified with **40 passing `pytest` tests**.

### Version History

- **`0.1.0-alpha.1` (Current):** Unified CLI entry point at `src/card_tcg_ia/main.py` with interactive TCG selector (`1-3` or name/alias), `--tcg` flag support, initial duel simulation, and a `while True` post-duel action menu (`1`–`4` to inspect TCG info, view duel state and narration history, switch TCGs, or exit); added the **Magic: The Gathering** plugin (`plugins/magic/` with Scryfall catalog reference and combat resolution), resolved `ImportError` / `NameError` and UTF-8/indentation issues, and expanded the test suite to **40 passing `pytest` tests**.
- **`v0.9.0-alpha` (Previous):** Full implementation of the **Pokémon TCG** backend (`PokemonTCGPlugin`, *Item*, *Supporter*, *Stadium*, and *Tool* Trainers, Abilities, multi-prize *Rule Box* Pokémon, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache, format rules, and 60-card deck validator), integration with `AnimeNarrator`, `HeuristicStrategist`, and `PlayerHubService` (*Pokémon TCG Live* import and multi-TCG stats), and test suite expanded to **23 passing `pytest` tests**.
- **`v0.8.0-alpha` (Earlier):** Completion of core *Duel Monsters* (`DuelMonsterPlugin`, zones, phases, summons, tokens, Egyptian Gods, LIFO chain, card effects, and advanced mechanics), YGOPRODeck catalog/search with version checks (`.cache/ygo/`), and unified player/tournament hub verified with **12 passing `pytest` tests**.

### Project Status

- **Unified CLI Entry Point (`src/card_tcg_ia/main.py`):** Single package entry point handling `--tcg` arguments, interactive TCG selection (`_select_tcg_context`), game state setup (`_create_tcg_state`), duel simulation, and the interactive post-duel action loop.
- **Core Engine (`GameEngine`, `EventBus`, Pydantic models):** TCG-agnostic game loop, turns, phases, resources/life points, game-over handling, and event dispatching.
- **Duel Monsters Plugin (`DuelMonsterPlugin`):** Duel zones (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), phases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Normal and Tribute Summons, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap `SET` and activation rules, `Token` cards vanishing when leaving the field, and **Egyptian God** mechanics (Slifer, Ra, and Obelisk).
- **Pokémon TCG Plugin (`PokemonTCGPlugin`, `trainers_and_mechanics.py`, `catalog.py`):** Zones (`deck`, `hand`, `active`, `bench`, `prizes`, `discard`, `stadium`, `lost_zone`), phases (`draw`, `main`, `attack`, `end`), opening setup with *mulligan* and prizes, per-turn energy limit, evolution, retreat, Trainer cards (*Item*, *Supporter*, *Stadium*, *Tool*), Abilities, *Rule Box* Pokémon (`ex`, `V`, `VMAX`, `Radiant`, `ACE SPEC`) with multi-prize knockouts, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache, format and rotation management, and a 60-card deck validator.
- **Magic: The Gathering Plugin (`src/card_tcg_ia/plugins/magic/`):** Scryfall catalog reference, library/hand/battlefield/graveyard/exile/stack/command zones, turn phases, combat attacker/blocker declaration, and combat damage resolution.
- **LIFO Chain, Card Effects & Advanced Mechanics (`chain_engine`, `card_effects`, `advanced_mechanics`):** Reverse chain resolution (*LIFO*) with *Spell Speed* and negations, card effect registry, Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.
- **Narration (`AnimeNarrator`) & AI Strategist (`HeuristicStrategist`):** Converts duel events into styled narration lines with tags and proposes tactical moves tailored to the active TCG.
- **Catalog, Search CLI & DB Version Check (`ygo_catalog.py`, `ygo_search_cli.py`, `pokemon/catalog.py`, `magic/catalog.py`):** **YGOPRODeck API** client (`cardinfo.php`, `cardsets.php`, `checkDBVer.php`), local `.cache/ygo/` caching, local card artwork download/opening, automatic catalog version checking, and **Pokémon TCG** / **Magic: The Gathering** catalog support.
- **Unified Player & Tournament Hub (`user_hub.py`, `ygo_hub_cli.py`):** Player profile, decklist and collection import (supporting lists exported from games such as *Master Duel* and *Pokémon TCG Live*), card enrichment with catalog stats and artwork, Pokémon deck validation, match tracking, and tournament rounds and standings.
- **Automated Tests & CI (`pytest`, `.github/workflows/tests.yml`):** 40 unit and integration tests passing (including `tests/test_tcg_selector_startup.py` and `tests/test_magic_plugin.py`), running automatically via GitHub Actions.

### Requirements

- **Python:** `3.13` or newer (tested on `Python 3.13.1` inside a `.venv` virtual environment).
- **Core dependencies:** `pydantic`, `rich`, and `pytest` (along with the project packages configured in `pyproject.toml`).
- **Version control:** `Git` for tracking commits and pushing to the repository.
- **Network & local cache:** Internet access to query external catalogs or download artwork, and local disk space for `.cache/ygo/` and `.cache/pokemon/`.

### Operating System Compatibility

- **Windows:** **Supported and verified** (active development environment on Windows with `Python 3.13.1`, `pytest`, and PowerShell).
- **Linux:** **Supported** (the Python engine, Pydantic models, `pytest`, and HTTP catalog clients run on standard Linux distributions; CLI artwork opening uses `xdg-open`).
- **macOS:** **Supported** (the Python code, test suite, and catalog queries run on macOS; CLI artwork opening uses `open`).

### Legal

Card TCG IA is an independent project, not affiliated with, sponsored by, or endorsed by Wizards of the Coast, Konami, The Pokémon Company, Nintendo, Game Freak, Creatures, Scryfall, or YGOPRODeck.

- **All game names, franchises, card names, decks, mechanics, characters, and trademarks are the property of their respective owners.**
- **This repository does not bundle proprietary Wizards of the Coast, Konami, or The Pokémon Company databases or automate access to private game accounts.**
- **Card catalog data and artwork URLs retrieved by the catalog clients come from public sources such as the YGOPRODeck API, Pokémon TCG API, and Scryfall, subject to their own terms and rate limits.**

### Copyright

- **Copyright (c) 2026 the Card TCG IA authors (as recorded per commit author in the Git history).**
- **Original code written for the engine, plugins, narrator, strategist, catalogs, hub, and test suite belongs to its respective authors in the repository.**
- **Card artwork, official designs, third-party trademarks, and catalog data remain subject to the copyrights and terms of their respective owners or providers.**

### License

- **Project source code is licensed under the MIT license included in the LICENSE file at the repository root.**
- **This license grants no rights over third-party trademarks, logos, or official card artwork.**
- **Contributions to the repository follow the MIT license applicable to the project.**

### Key Layout

```text
src/card_tcg_ia/
├── __init__.py                   # Package metadata and __version__
├── main.py                       # Unified CLI entry point, selector, and action menu
├── ai/
│   ├── narrator.py               # Multi-TCG anime-style narrator
│   └── strategist.py             # Multi-TCG heuristic strategist
├── core/
│   ├── engine.py                 # Core game engine
│   ├── events.py                 # Event bus and GameEvent
│   ├── models.py                 # Pydantic models (Card, GameState, PlayerState, Zone)
│   └── tcg_selector.py           # TCG options, aliases, info panel, and context loader
├── plugins/
│   ├── __init__.py               # Plugin registry and get_plugin()
│   ├── base.py                   # TCGPlugin base interface
│   ├── duel_monsters/            # Duel Monsters plugin and rules
│   ├── pokemon/                  # Pokémon standard plugin, trainers/conditions, and catalog
│   ├── magic/                    # Magic: The Gathering plugin, catalog, and combat rules
│   ├── advanced_mechanics.py     # Pendulum, Xyz, Link, positions, and triggers
│   ├── chain_engine.py           # LIFO chain and Spell Speed
│   ├── card_effects.py           # Card effect registry and execution
│   ├── ygo_catalog.py            # YGOPRODeck client, cache, and artwork
│   ├── ygo_search_cli.py         # Search CLI and artwork viewer
│   ├── user_hub.py               # Multi-TCG hub: profile, decks, stats, and tournaments
│   └── ygo_hub_cli.py            # Unified CLI view for hub, catalog, and tournaments
└── ui/
    └── cli.py                    # DuelCLI interactive selector, state summary, and narration
tests/                            # Suite of 40 pytest tests (including selector and Magic tests)
```

### Launch the Unified CLI Entry Point
```text
python src/card_tcg_ia/main.py
```

### Or pass --tcg directly (duel_monsters, pokemon, magic, or generic):
```text
python src/card_tcg_ia/main.py --tcg magic
```

### Run Test Suite
```text
pytest -q
```

### Search Cards in the Catalog and Open Artwork
```text
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art
```

### Launch the Unified Player, Deck, Catalog, and Tournament CLI View
```text
python -m card_tcg_ia.plugins.ygo_hub_cli
```
