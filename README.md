![Card TCG IA Banner](assets/banner.jpg)

# Card TCG IA — Multi-TCG AI & Duel Engine

**Card TCG IA** is a modular, containerized **Python** engine, REST API, and tactical AI assistant for Trading Card Games (TCGs) built around a plugin architecture, an event bus, anime-style narration, external catalog integration and synchronization, a unified player/tournament hub, a provider-agnostic LLM gateway, external agent and **Model Context Protocol (MCP)** connectors, persistent player/opponent/tournament memory, token telemetry, **FastAPI** HTTP services, **PostgreSQL 17** and **Redis 7** infrastructure via **Docker Compose**, an interactive CLI entry point, and automated tests with `pytest`.

### Version, Number & Stage

- **Current version:** `0.2.0-alpha.1`
- **Build / milestone number:** Multi-TCG Backend, Docker Infrastructure & Adaptive AI Copilot (`0.2.0-alpha.1`)
- **Project stage:** **Alpha — Active Development**. The core engine, **Yu-Gi-Oh! (Duel Monsters)**, **Pokémon TCG**, and **Magic: The Gathering** backend modules, catalog synchronization clients, **FastAPI** REST layer (`src/card_tcg_ia/api/app.py` and `ai_router.py`), tactical AI copilot (`src/card_tcg_ia/ai/`), **PostgreSQL 17** schema (`docker/postgres/init.sql`), **Redis 7** state/cache service, multi-stage Docker runtime, and unified CLI entry point (`src/card_tcg_ia/main.py`) are operational and verified with **59 passing `pytest` tests** both locally and inside Docker.

### Version History

- **`0.2.0-alpha.1` (Current):** Added the **Tactical AI Copilot & Multi-Agent Gateway** (`ai/models.py`, `ai/providers.py`, `ai/agents.py`, `ai/memory.py`, `ai/tcg_prompts.py`, `ai/copilot.py`, and `api/ai_router.py`) supporting free-tier defaults (`Gemini` with heuristic fallback, plus `Groq`) and configurable/commented connectors for **OpenAI (ChatGPT)**, **Anthropic (Claude)**, **DeepSeek**, **xAI (Grok)**, **Mistral**, **Ollama**, **Perplexity**, **Devin AI**, and **Claude Code / Claude Cowork (MCP)**; added 3-layer memory (`ai_player_profiles`, `ai_opponent_scouting`, `ai_tournament_insights`, and Redis board-hash caching), token budget estimation (`min` vs. `recommended` per call, duel, and tournament), `ai_telemetry` tracking, and 3D orb visual states (`OrbVisualState`); added multi-container **Docker Compose** orchestration (`api`, `db`, `redis`, on-demand `cli`, and `frontend` placeholder) with **PostgreSQL 17**, **Redis 7**, and **FastAPI**; expanded the test suite to **59 passing `pytest` tests**.
- **`0.1.0-alpha.1` (Previous):** Completed and hardened the multi-TCG backend across **Magic: The Gathering**, **Yu-Gi-Oh! (Duel Monsters)**, and **Pokémon TCG**; added `ScryfallCatalogClient` (`plugins/magic/scryfall_client.py`) and `YGOProDeckClient` (`plugins/ygoprodeck_client.py`) with local cache and `sync_latest` set/card synchronization, plus `sync_latest` in `PokemonCatalogClient`; resolved `required_tributes` god-key matching, `summon_ritual` index removal, `normal_summoned_turn` persistence in `PlayerState.resources`, `ChainResolver` *Spell Speed* and *LIFO* integration, and `main.py` cleanup with `evaluate_plugin_victory` and `step_plugin_turn`; expanded the test suite to **46 passing `pytest` tests**.
- **`v0.9.0-alpha` (Earlier):** Full implementation of the **Pokémon TCG** backend (`PokemonTCGPlugin`, *Item*, *Supporter*, *Stadium*, and *Tool* Trainers, Abilities, multi-prize *Rule Box* Pokémon, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache, format rules, and 60-card deck validator), integration with `AnimeNarrator`, `HeuristicStrategist`, and `PlayerHubService` (*Pokémon TCG Live* import and multi-TCG stats), and test suite expanded to **23 passing `pytest` tests**.
- **`v0.8.0-alpha` (Initial Alpha):** Completion of core *Duel Monsters* (`DuelMonsterPlugin`, zones, phases, summons, tokens, Egyptian Gods, LIFO chain, card effects, and advanced mechanics), YGOPRODeck catalog/search with version checks (`.cache/ygo/`), and unified player/tournament hub verified with **12 passing `pytest` tests**.

### Project Status

- **Containerized Infrastructure (`Dockerfile`, `docker-compose.yml`, `docker/postgres/init.sql`):** Multi-stage Python 3.13 image running as a non-root user (`appuser`), orchestrated alongside **PostgreSQL 17** (`postgres:17-alpine` on port `5432`), **Redis 7** (`redis:7-alpine` on port `6379`), **FastAPI / Uvicorn** (`api` on port `8000`), an on-demand interactive `cli` container (`tools` profile), and a reserved `frontend` container (`frontend` profile on port `3000`).
- **FastAPI REST Layer & AI Endpoints (`src/card_tcg_ia/api/app.py`, `src/card_tcg_ia/api/ai_router.py`, `src/card_tcg_ia/config.py`):** Centralized environment settings (`AppSettings`) and HTTP endpoints for live PostgreSQL/Redis health checks (`GET /health`), Swagger UI (`/docs`), duel management (`/api/v1/duels`), tactical AI assistance (`POST /api/v1/duels/{game_id}/ai/assist`), token budget calculation (`GET /api/v1/ai/token-budget`), telemetry metrics (`GET /api/v1/ai/metrics`), player/opponent/tournament learning (`POST /api/v1/ai/learn/*`), external agents (`/api/v1/ai/agents/*`), and JSON-RPC 2.0 MCP tool calls (`POST /api/v1/ai/mcp`).
- **Multi-Provider LLM Gateway & Agent Connectors (`src/card_tcg_ia/ai/`):** Adapter gateway supporting `heuristic_local` fallback (`$0`), `gemini` (free-tier default), `groq`, `openai` (ChatGPT), `anthropic` (Claude), `deepseek`, `xai` (Grok), `mistral`, and `ollama`, plus external connectors for `perplexity`, `devin`, `openai_agent`, and `MCPAgentBridge` for **Claude Code** and **Claude Cowork**.
- **Adaptive Memory & Token Telemetry (`ai/memory.py`, `ai/tcg_prompts.py`, `ai/copilot.py`):** Compact TCG-specific board digests (hiding private opponent hand info), Redis state-hash caching, persistent PostgreSQL learning profiles (`ai_player_profiles`, `ai_opponent_scouting`, `ai_tournament_insights`), token usage accounting (`prompt_tokens`, `completion_tokens`, `cached_tokens`, `reasoning_tokens`), and 3D orb state signaling (`OrbVisualState`).
- **Unified CLI Entry Point (`src/card_tcg_ia/main.py`):** Single package entry point handling `--tcg` arguments, interactive TCG selection (`_select_tcg_context`), game state setup (`_create_tcg_state`), `evaluate_plugin_victory` and `step_plugin_turn` helpers, duel simulation, and the interactive post-duel action loop (`1`–`4`).
- **Core Engine (`GameEngine`, `EventBus`, Pydantic models):** TCG-agnostic game loop, turns, phases, resources/life points, game-over handling, and event dispatching.
- **Duel Monsters Plugin (`DuelMonsterPlugin`):** Duel zones (`deck`, `extra_deck`, `hand`, `field`, `spell_trap_zone`, `field_spell`, `graveyard`, `banished`), phases (`draw`, `standby`, `main_1`, `battle`, `main_2`, `end`), Normal and Tribute Summons with per-turn limit tracking, Ritual, Fusion, Synchro, Xyz, Pendulum, and Link summons, Spell/Trap `SET` and activation rules with *Spell Speed*, `Token` cards vanishing when leaving the field, and **Egyptian God** mechanics (Slifer, Ra, and Obelisk).
- **Pokémon TCG Plugin (`PokemonTCGPlugin`, `trainers_and_mechanics.py`, `catalog.py`):** Zones (`deck`, `hand`, `active`, `bench`, `prizes`, `discard`, `stadium`, `lost_zone`), phases (`draw`, `main`, `attack`, `end`), opening setup with *mulligan* and prizes, per-turn energy limit, evolution, retreat, Trainer cards (*Item*, *Supporter*, *Stadium*, *Tool*), Abilities, *Rule Box* Pokémon (`ex`, `V`, `VMAX`, `Radiant`, `ACE SPEC`) with multi-prize knockouts, all 5 Special Conditions, catalog/set client with `.cache/pokemon/` cache and synchronization (`sync_if_updated`, `sync_latest`), format and rotation management, and deck validation (`standard`, `expanded`, `unlimited`, `glc`).
- **Magic: The Gathering Plugin (`src/card_tcg_ia/plugins/magic/`):** Scryfall catalog client (`scryfall_client.py`) with cache and `sync_latest`, deck and format validation (`rules_and_decks.py` for Constructed, Limited, and Commander), library/hand/battlefield/graveyard/exile/stack/command zones, turn phases, mana pool and land limits, stack/priority resolution, combat attacker/blocker declaration, and combat damage resolution.
- **LIFO Chain, Card Effects & Advanced Mechanics (`chain_engine`, `card_effects`, `advanced_mechanics`):** Reverse chain resolution (*LIFO*) with *Spell Speed* and negations, card effect registry (`draw_cards`, `boost_atk`, `destroy_target`, `banish_target`, `gain_lp`, `revive_from_graveyard`, `mill_cards`), Pendulum scales, Xyz material detaching, battle position changes, and phase/battle triggers.
- **Narration (`AnimeNarrator`) & AI Strategist (`HeuristicStrategist`):** Converts duel events into styled narration lines with tags and proposes tactical moves tailored to the active TCG.
- **Catalog, Search CLI & DB Version Check (`ygoprodeck_client.py`, `ygo_catalog.py`, `ygo_search_cli.py`, `pokemon/catalog.py`, `magic/scryfall_client.py`):** **YGOPRODeck API** client (`cardinfo.php`, `cardsets.php`), local caching and set/card synchronization, local card artwork download/opening, automatic catalog version checking, and **Pokémon TCG** / **Magic: The Gathering** catalog support.
- **Unified Player & Tournament Hub (`user_hub.py`, `ygo_hub_cli.py`):** Player profile, decklist and collection import (supporting lists exported from games such as *Master Duel* and *Pokémon TCG Live*), card enrichment with catalog stats and artwork, Pokémon deck validation, match tracking, and tournament rounds and standings.
- **Automated Tests & CI (`pytest`, `.github/workflows/tests.yml`):** 59 unit and integration tests passing locally and inside Docker (`docker compose exec api pytest -q`), running automatically via GitHub Actions.
- **License & Intellectual Property (`LICENSE`):** Public open-source repository on GitHub welcoming community contributions while retaining intellectual property rights with Douglas López Fernández and prohibiting unauthorized commercial use, sale, or monetization without prior written permission.
### Container Services & Default Ports

| Service | Container Name | Image / Stack | Default Port | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **`api`** | `card_tcg_api` | Python 3.13 + FastAPI + Uvicorn | `8000` | Multi-TCG REST API, Swagger UI (`/docs`), AI copilot/MCP endpoints, and catalog sync |
| **`db`** | `card_tcg_db` | `postgres:17-alpine` | `5432` | Relational persistence (`players`, `decks`, `duel_sessions`, `tournaments`, `ai_*`) |
| **`redis`** | `card_tcg_redis` | `redis:7-alpine` | `6379` | Live session state, AI board-hash caching, and append-only persistence |
| **`cli`** | `card_tcg_cli` | Python 3.13 (`tools` profile) | — | Interactive terminal selector and duel CLI inside Docker |
| **`frontend`** | `card_tcg_frontend` | `node:22-alpine` (`frontend` profile) | `3000` | Reserved web UI container wired to `api` over `tcg_network` |

### Requirements

- **Dockerized workflow (Recommended):** **Docker Desktop** (or Docker Engine + **Docker Compose v2**).
- **Local Python workflow:** `Python 3.11+` (tested and containerized on `Python 3.13` inside `.venv` and `python:3.13-slim`).
- **Core dependencies (`pyproject.toml`):** `pydantic`, `rich`, `fastapi`, `uvicorn[standard]`, `psycopg[binary]`, `redis`, `httpx`, and `pytest` (`dev`).
- **Version control:** `Git` for tracking commits and pushing to the repository.
- **Network & local cache:** Internet access to query external catalogs, LLMs, or external agents, plus disk space for Docker volumes (`postgres_data`, `redis_data`, `catalog_cache`) or local `.cache/` directories.

### Operating System Compatibility

- **Windows:** **Supported and verified** (active development environment on Windows with **Docker Desktop**, `Python 3.13.1`, `pytest`, and PowerShell).
- **Linux:** **Supported** (native Docker Engine / Compose support; Python engine, FastAPI service, `pytest`, and HTTP catalog/AI clients run on standard Linux distributions; CLI artwork opening uses `xdg-open`).
- **macOS:** **Supported** (runs via Docker Desktop or local virtual environment; CLI artwork opening uses `open`).

### Legal

Card TCG IA is an independent project, not affiliated with, sponsored by, or endorsed by Wizards of the Coast, Konami, The Pokémon Company, Nintendo, Game Freak, Creatures, Scryfall, or YGOPRODeck.

- **All game names, franchises, card names, decks, mechanics, characters, and trademarks are the property of their respective owners.**
- **This repository does not bundle proprietary Wizards of the Coast, Konami, or The Pokémon Company databases or automate access to private game accounts.**
- **Card catalog data and artwork URLs retrieved by the catalog clients come from public sources such as the YGOPRODeck API, Pokémon TCG API, and Scryfall, subject to their own terms and rate limits.**

### Copyright

- **Copyright (c) 2026 the Card TCG IA authors (as recorded per commit author in the Git history).**
- **Original code written for the engine, API, AI copilot, Docker orchestration, plugins, narrator, strategist, catalogs, hub, and test suite belongs to its respective authors in the repository.**
- **Card artwork, official designs, third-party trademarks, and catalog data remain subject to the copyrights and terms of their respective owners or providers.**

### License

- **Project source code, architecture, prompts, and documentation are publicly available on GitHub for non-commercial, personal, educational, and collaborative open-source use under the modified MIT terms in the `LICENSE` file at the repository root.**
- **Commercial use, sale, sublicensing, paid SaaS/hosting, or monetization of the Software—in whole or in part—is prohibited without prior, express, and written authorization from Douglas López Fernández.**
- **Contributions submitted to the repository are accepted under the terms of `LICENSE` while preserving original intellectual property rights and third-party rights over external trademarks, logos, and card artwork.**

### Key Layout

```text
card-tcg-ia/
├── .dockerignore                 # Build exclusions for lean, secure Docker images
├── .env.example                  # Environment template (ports, Postgres, Redis, LLMs, agents)
├── Dockerfile                    # Multi-stage Python 3.13 build (builder + non-root runtime)
├── docker-compose.yml            # Multi-container orchestration (db, redis, api, cli, frontend)
├── pyproject.toml                # Package metadata, dependencies, and pytest configuration
├── docker/
│   └── postgres/
│       └── init.sql              # PostgreSQL schema (core tables + AI memory & telemetry)
├── docs/
│   └── Card TCG IA — Technical Backend Specification.pdf
├── frontend/
│   └── Dockerfile.dev            # Development container scaffold for the upcoming Web UI
├── src/card_tcg_ia/
│   ├── __init__.py               # Package metadata and __version__
│   ├── config.py                 # Centralized environment settings (AppSettings)
│   ├── main.py                   # Unified CLI entry point, selector, helpers, and action menu
│   ├── api/
│   │   ├── __init__.py           # HTTP / REST API package
│   │   ├── app.py                # FastAPI server (health, duels, CORS, AI router)
│   │   └── ai_router.py          # AI assist, token budget, telemetry, learning, agents & MCP
│   ├── ai/
│   │   ├── narrator.py           # Multi-TCG anime-style narrator
│   │   ├── strategist.py         # Multi-TCG heuristic strategist
│   │   ├── models.py             # AI contracts, token budgets, memory & 3D orb states
│   │   ├── providers.py          # Multi-provider LLM gateway + fallback + token cost estimator
│   │   ├── agents.py             # Perplexity, Devin AI & MCP bridge (Claude Code / Cowork)
│   │   ├── memory.py             # Hybrid Postgres + Redis + RAM coach memory & telemetry store
│   │   ├── tcg_prompts.py        # TCG-specific prompts, board digest & state hash
│   │   └── copilot.py            # TacticalCopilotEngine orchestrator
│   ├── core/
│   │   ├── engine.py             # Core game engine
│   │   ├── events.py             # Event bus and GameEvent
│   │   ├── models.py             # Pydantic models (Card, GameState, PlayerState, Zone)
│   │   └── tcg_selector.py       # TCG options, aliases, info panel, and context loader
│   ├── plugins/
│   │   ├── __init__.py           # Plugin registry and get_plugin()
│   │   ├── base.py               # TCGPlugin base interface
│   │   ├── duel_monsters/        # Duel Monsters plugin and rules
│   │   ├── pokemon/              # Pokémon standard plugin, trainers/conditions, and catalog
│   │   ├── magic/                # Magic: The Gathering plugin, deck rules, and Scryfall client
│   │   ├── advanced_mechanics.py # Pendulum, Xyz, Link, positions, and triggers
│   │   ├── chain_engine.py       # LIFO chain and Spell Speed
│   │   ├── card_effects.py       # Card effect registry and execution
│   │   ├── ygoprodeck_client.py  # YGOPRODeck client, cache, and set/card sync
│   │   ├── ygo_catalog.py        # YGOPRODeck catalog client, cache, and artwork
│   │   ├── ygo_search_cli.py     # Search CLI and artwork viewer
│   │   ├── user_hub.py           # Multi-TCG hub: profile, decks, stats, and tournaments
│   │   └── ygo_hub_cli.py        # Unified CLI view for hub, catalog, and tournaments
│   └── ui/
│       └── cli.py                # DuelCLI interactive selector, state summary, and narration
└── tests/                        # Suite of 59 pytest tests (core, TCGs, AI, agents, MCP, API)                     # Suite of 46 pytest tests (selector, Magic, Duel Monsters, Pokémon)                         # Suite of 46 pytest tests (selector, Magic, Duel Monsters, Pokémon)
```

### Quick Start with Docker (Recommended)

- **1. Create your local .env file from the template.**
```text
# PowerShell (Windows)
Copy-Item .env.example .env
```

```text
# Linux / macOS
cp .env.example .env
```

- **2. Build and start PostgreSQL, Redis, and the FastAPI Backend.**
```text
docker compose up -d --build
```

- **3. Verify API, PostgreSQL, and Redis health.**
```text
Health endpoint: http://localhost:8000/health
Interactive Swagger UI: http://localhost:8000/docs
AI Token Budget endpoint: http://localhost:8000/api/v1/ai/token-budget
```

```text
# PowerShell health & AI token budget checks
Invoke-RestMethod http://localhost:8000/health | ConvertTo-Json -Depth 4
Invoke-RestMethod "http://localhost:8000/api/v1/ai/token-budget?mode=tactical_hint&expected_turns_per_duel=8&rounds_in_tournament=4" | ConvertTo-Json -Depth 5
```

- **4. Run the 59 pytest tests inside the running API container.**
```text
docker compose exec api pytest -q
```

- **5. Launch the interactive CLI inside Docker (on-demand tools profile.).**
```text
docker compose --profile tools run --rm cli
```

- **6. Stop containers (preserving database and catalog cache volumes.).**
```text
docker compose down
```

## Local Python Execution (Virtual Environment.)

- **Install dependencies in editable mode.**
```text
pip install -e ".[dev]"
```

- **Run the FastAPI server locall.y**
```text
uvicorn card_tcg_ia.api.app:app --reload --host 0.0.0.0 --port 8000
```

- **Launch the Unified CLI Entry Point.**
```text
python src/card_tcg_ia/main.py
```

- **Or pass --tcg directly (duel_monsters, pokemon, magic, or generic).**
```text
python src/card_tcg_ia/main.py --tcg magic
```

- **Run Test Suite Locally.**
```text
pytest -q
```

- **Search Cards in the Catalog and Open Artwork.**
```text
python -m card_tcg_ia.plugins.ygo_search_cli --fname "Blue-Eyes" --limit 2 --open-art
```

- **Launch the Unified Player, Deck, Catalog, and Tournament CLI View.**
```text
python -m card_tcg_ia.plugins.ygo_hub_cli
```
