# Security Policy

## Supported Versions

Currently supported releases for security updates and fixes:

| Version | Supported | Notes |
| :--- | :--- | :--- |
| `0.2.0-alpha.1` | Yes | Active Docker Compose (`api`, `db`, `redis`, `cli`, `frontend`), FastAPI REST/MCP, and Multi-AI Copilot release |
| `0.1.0-alpha.1` | Security fixes only | Previous multi-TCG engine, catalog sync, and CLI release |
| `< 0.1.0` | No | Early alpha prototypes no longer maintained |

## Scope of Security Considerations

When reviewing or hardening **Card TCG IA**, pay particular attention to:

- **API Keys & Secrets:** Provider and agent credentials (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `MISTRAL_API_KEY`, `PERPLEXITY_API_KEY`, `DEVIN_API_KEY`, `POKEMON_TCG_API_KEY`, `MCP_BRIDGE_TOKEN`) and PostgreSQL credentials (`POSTGRES_PASSWORD`, `DATABASE_URL`).
- **FastAPI REST & MCP Endpoints:** Duel session management (`/api/v1/duels`), tactical AI assistance (`/api/v1/duels/{game_id}/ai/assist`), learning and telemetry endpoints (`/api/v1/ai/*`), external agent connectors (`/api/v1/ai/agents/*`), and the JSON-RPC 2.0 Model Context Protocol endpoint (`/api/v1/ai/mcp`).
- **Data Stores & Cache Volumes:** PostgreSQL 17 tables (`players`, `decks`, `duel_sessions`, `tournaments`, `ai_player_profiles`, `ai_opponent_scouting`, `ai_tournament_insights`, `ai_telemetry`), Redis 7 session/board-hash cache, and local `.cache/` catalog directories.
- **Container & Runtime Configuration:** Multi-stage `Dockerfile`, `docker-compose.yml` port mappings (`8000`, `5432`, `6379`, `3000`), and CORS settings.

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues if doing so could expose sensitive details, credentials, or exploit steps.

Instead, report vulnerabilities privately to the repository maintainers via GitHub's private vulnerability reporting / security advisory feature on `RootDouglas10/card-tcg-ia` (or by contacting the primary maintainer recorded in the Git commit history). Include:

- A clear description of the vulnerability and affected files or endpoints.
- Step-by-step reproduction details or a minimal proof of concept.
- Potential impact and suggested remediation, if known.

We will review reports promptly and coordinate remediation before public disclosure.

## Security Best Practices

- **Never commit `.env` or secrets:** Keep `.env`, API keys, bearer tokens, and database passwords out of Git and container images.
- **Rotate exposed keys immediately:** If an API key, MCP token, or database credential is accidentally committed or printed in logs, revoke and rotate it right away.
- **Scope network and CORS access appropriately:** Default `docker-compose.yml` ports are configured for local development; restrict exposed ports, firewall rules, and CORS `allow_origins` before deploying outside a trusted local environment.
- **Enforce token and rate guardrails:** Keep `AI_FALLBACK_TO_HEURISTIC`, output token caps (`AI_MAX_OUTPUT_TOKENS`), cooldowns (`AI_COOLDOWN_SECONDS`), and per-duel call limits (`AI_MAX_CALLS_PER_DUEL`) configured to prevent runaway API usage or quota exhaustion.
