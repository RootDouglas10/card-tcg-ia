---

## 4. `ROADMAP.md`

```markdown
# Card TCG IA — Roadmap

This roadmap tracks the evolution of **Card TCG IA** from a modular multi-TCG engine and containerized backend into a full-featured tactical AI assistant and interactive web platform.

## Completed Milestones (`0.1.0-alpha.1` & `0.2.0-alpha.1`)

- **Core Multi-TCG Engine & CLI (`v0.8.0-alpha` – `0.1.0-alpha.1`):**
  - TCG-agnostic `GameEngine`, `EventBus`, Pydantic state models, and unified CLI (`src/card_tcg_ia/main.py`).
  - **Duel Monsters (`DuelMonsterPlugin`):** Zones, phases, Normal/Tribute/Extra Deck summons, Spell Speed & LIFO chains, card effects, tokens, and Egyptian God mechanics.
  - **Pokémon TCG (`PokemonTCGPlugin`):** Zones, phases, opening/prizes/mulligan, energy/retreat/evolution, Trainer subtypes, Abilities, Rule Box Pokémon, all 5 Special Conditions, format validation, and `.cache/pokemon/` sync.
  - **Magic: The Gathering (`MagicPlugin`):** Scryfall catalog client with cache and `sync_latest`, format/deck validation (Constructed, Limited, Commander), zones, phases, mana pool, stack/priority, and combat resolution.
  - **Catalogs & Player/Tournament Hub:** YGOPRODeck, Scryfall, and Pokémon catalog clients, deck import (*Master Duel*, *Pokémon TCG Live*), match stats, and tournament management with **46 passing tests** at `0.1.0-alpha.1`.
- **Containerized Stack & FastAPI Layer (`0.2.0-alpha.1`):**
  - Multi-stage Python 3.13 `Dockerfile` and `docker-compose.yml` (`api`, `db` on PostgreSQL 17, `redis` on Redis 7, on-demand `cli`, and reserved `frontend` container).
  - FastAPI REST service (`/health`, `/docs`, `/api/v1/duels`, `/api/v1/ai/*`) and relational schema (`docker/postgres/init.sql`).
- **Tactical AI Copilot, Multi-Agent Gateway & Telemetry (`0.2.0-alpha.1`):**
  - Provider-agnostic LLM gateway (`gemini` free-tier default + heuristic fallback, `groq`, `openai`/ChatGPT, `anthropic`/Claude, `deepseek`, `xai`/Grok, `mistral`, `ollama`).
  - External agent connectors (`perplexity`, `devin`, `openai_agent`) and **Model Context Protocol (MCP)** bridge (`POST /api/v1/ai/mcp`) for **Claude Code** and **Claude Cowork**.
  - 3-layer memory (`ai_player_profiles`, `ai_opponent_scouting`, `ai_tournament_insights` + Redis board-hash cache), token budget estimation (`min` vs. `recommended`), `ai_telemetry` tracking, 3D orb visual state contracts (`OrbVisualState`), and **59 passing `pytest` tests**.

## Upcoming Phases

### Phase 1: Full Database & Redis Session Persistence
- Replace in-memory duel session storage in `src/card_tcg_ia/api/app.py` with durable **Redis 7** active state and **PostgreSQL 17** (`duel_sessions`, `players`, `decks`, `tournaments`) persistence.
- Add API integration tests covering session recovery, catalog endpoints, and tournament workflows.

### Phase 2: Web Frontend (`React` + `TypeScript` + `Vite` + `Tailwind`)
- Initialize the `frontend` container (`:3000`) connected to FastAPI (`:8000`).
- Build the **TCG Lobby & Selector**, **Interactive Duel Arena** (zones, phases, narration log, and tactical AI panel), **Catalog Explorer**, and **Player & Tournament Hub**.

### Phase 3: Animated 3D Siri-Style Tactical Orb
- Integrate an animated 3D orb component in the Web Frontend driven directly by `orb_state` (`idle`, `thinking`, `tactical_suggestion`, `danger_alert`, `opponent_pattern_detected`, `victory_analysis`) and live token/coaching events.

### Phase 4: Additional TCG Plugins & Competitive Analytics
- Expand plugin support to additional TCGs on top of `TCGPlugin` and enrich tournament matchup analytics and deck-tuning recommendations.
5. SECURITY.md
Markdown
# Security Policy

## Supported Versions

Currently supported development release for security updates and fixes:

| Version | Supported | Notes |
| :--- | :--- | :--- |
| `0.2.0-alpha.1` | Yes | Active Docker + FastAPI + AI Gateway release |
| `0.1.0-alpha.1` | Security fixes only | Legacy CLI/plugin release |
| `< 0.1.0` | No | Unsupported early prototypes |

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues if the issue could expose sensitive data, authentication flaws, or remote exploitation vectors.

Instead, report vulnerabilities privately to the repository maintainers via GitHub's private vulnerability reporting / security advisory channel on `RootDouglas10/card-tcg-ia` (or by contacting the primary maintainer listed in the Git commit history). Please include:

- A clear description of the vulnerability and affected component (e.g., FastAPI endpoints, MCP bridge, AI provider gateway, PostgreSQL/Redis integration, or Docker configuration).
- Steps to reproduce or a proof of concept.
- Potential impact and any suggested remediation.

We aim to acknowledge reports promptly and coordinate a fix before public disclosure.

## Security Best Practices for Deployment

- **Never commit `.env` or API keys:** Keep `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `PERPLEXITY_API_KEY`, `DEVIN_API_KEY`, `MCP_BRIDGE_TOKEN`, and database passwords in untracked `.env` files or secret managers.
- **Rotate exposed credentials immediately:** If an API key or database credential is accidentally committed or logged, revoke and rotate it right away.
- **Restrict network exposure in production:** Default `docker-compose.yml` ports (`8000`, `5432`, `6379`, `3000`) are intended for local development; bind database and Redis ports only to `127.0.0.1` or internal Docker networks in exposed environments and use strong non-default credentials.
- **Validate MCP and external agent access:** Enable `MCP_BRIDGE_TOKEN` and restrict COR
