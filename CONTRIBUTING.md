# Contributing to Card TCG IA

Thank you for your interest in contributing to **Card TCG IA**! Whether you are improving multi-TCG rules plugins, refining the tactical AI copilot and agent connectors, enhancing PostgreSQL/Redis persistence and token telemetry, working on the containerized Docker stack, or building the upcoming Web Frontend and 3D assistant orb, your help is welcome.

## Project Architecture Overview

- **Core Engine (`src/card_tcg_ia/core/`):** TCG-agnostic game loop, event bus, Pydantic models, and TCG context selector.
- **TCG Plugins & Catalogs (`src/card_tcg_ia/plugins/`):** Implementations and catalog clients for **Yu-Gi-Oh! (Duel Monsters)**, **Pokémon TCG**, and **Magic: The Gathering**, plus the unified player/tournament hub.
- **Tactical AI & Multi-Agent Layer (`src/card_tcg_ia/ai/`):** `TacticalCopilotEngine`, `MultiProviderLLMGateway` (Gemini free-tier default + heuristic fallback, Groq, OpenAI/ChatGPT, Anthropic/Claude, DeepSeek, xAI/Grok, Mistral, Ollama), `ExternalAgentHub` (Perplexity, Devin AI, OpenAI Agents), `MCPAgentBridge` (Claude Code / Claude Cowork), TCG prompt compressor, and `CoachMemoryStore`.
- **REST API & Infrastructure (`src/card_tcg_ia/api/`, `config.py`, `docker/`, `docker-compose.yml`):** FastAPI endpoints (including `/health`, `/api/v1/duels`, `/api/v1/ai/*`, and `/api/v1/ai/mcp`), **PostgreSQL 17** schema (`docker/postgres/init.sql`), **Redis 7** caching/state, and multi-stage `Dockerfile`.

## Setting Up Your Development Environment

### 1. Clone and Install Dependencies
```bash
git clone [https://github.com/RootDouglas10/card-tcg-ia.git](https://github.com/RootDouglas10/card-tcg-ia.git)
cd card-tcg-ia
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -e ".[dev]"
```

### Configure Environment Variables
- **Copy .env.example to .env and keep .env out of Git:**
```bash
cp .env.example .env
```
By default, the AI assistant runs safely with heuristic_local fallback when no external API key is set, or can use a free-tier key such as GEMINI_API_KEY without incurring costs.

### Run the Test Suite Locally and in Docker
- **Always run pytest before opening a pull request:**
```bash
pytest -q
```
If you have Docker running, also verify the containerized API runtime:
```bash
docker compose up -d --build
docker compose exec api pytest -q
```

### Contribution Guidelines
- **1)  Keep changes focused and modular: Scope pull requests to a clear feature, bug fix, plugin improvement, AI/MCP enhancement, or documentation update.**

- **2)  Respect rules and token guardrails: Deterministic rule validation belongs in the TCG plugins and HeuristicStrategist; LLM/agent integrations must preserve structured output, fallback safety, and token budget discipline.**

- **3)  Never commit secrets: Ensure .env, API keys, tokens, or local .cache/ artifacts are never staged or pushed.**

- **4)  Add or update tests: Include unit or integration tests under tests/ for new behaviors and edge cases.**

- **5)  Follow code style: Use clear type hints, clean Pydantic models, and descriptive commit messages (such as feat(ai): ..., fix(plugins): ..., docs: ...).**

### Submitting a Pull Request
- **1)  Fork the repository and create a feature or fix branch from master (e.g., git checkout -b feat/ai-tournament-analytics).**

- **2)  Make your changes and run the full pytest suite.**

- **3)  Push your branch to your fork and open a Pull Request describing what changed, why, and how it was verified.**
