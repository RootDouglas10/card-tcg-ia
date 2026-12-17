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
