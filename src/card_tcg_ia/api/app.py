from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from card_tcg_ia import __version__
from card_tcg_ia.ai.narrator import AnimeNarrator
from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.config import get_settings
from card_tcg_ia.core.events import EventBus
from card_tcg_ia.main import (
    PLUGINS,
    _create_tcg_state,
    evaluate_plugin_victory,
    step_plugin_turn,
)
from card_tcg_ia.plugins.magic.scryfall_client import ScryfallCatalogClient
from card_tcg_ia.plugins.pokemon.catalog import PokemonCatalogClient
from card_tcg_ia.plugins.ygoprodeck_client import YGOProDeckClient

# ============================================================================
# CORS (Frontend Web :3000 / Vite :5173) + Router Multi-IA & Agentes MCP
# ============================================================================
from fastapi.middleware.cors import CORSMiddleware
from card_tcg_ia.api.ai_router import build_ai_router

settings = get_settings()

app = FastAPI(
    title="Card TCG IA — Multi-TCG API",
    version=__version__,
    description="API REST para simulación de duelos, narración IA y sincronización de catálogos Multi-TCG.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateDuelRequest(BaseModel):
    tcg_id: str = Field(default="duel_monsters", description="magic, duel_monsters o pokemon")


class SyncCatalogRequest(BaseModel):
    force_refresh: bool = True


_ACTIVE_SESSIONS: dict[str, dict[str, Any]] = {}


def _check_Infrastructure() -> dict[str, str]:
    status = {"postgres": "unconfigured", "redis": "unconfigured"}
    try:
        import psycopg

        conn_str = settings.database_url.replace("postgresql+psycopg://", "postgresql://")
        with psycopg.connect(conn_str, connect_timeout=2) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                status["postgres"] = "connected"
    except Exception as exc:
        status["postgres"] = f"offline ({type(exc).__name__})"

    try:
        import redis

        client = redis.from_url(settings.redis_url, socket_connect_timeout=2)
        if client.ping():
            status["redis"] = "connected"
    except Exception as exc:
        status["redis"] = f"offline ({type(exc).__name__})"

    return status


@app.get("/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": __version__,
        "environment": settings.app_env,
        "supported_tcgs": [k for k in PLUGINS.keys() if k != "generic"],
        "services": _check_Infrastructure(),
    }


@app.post("/api/v1/duels")
def create_duel(payload: CreateDuelRequest) -> dict[str, Any]:
    tcg_id = payload.tcg_id.strip().lower()
    plugin_cls = PLUGINS.get(tcg_id)
    if plugin_cls is None:
        raise HTTPException(status_code=400, detail=f"TCG '{tcg_id}' no soportado.")

    bus = EventBus()
    narrator = AnimeNarrator(event_bus=bus)
    plugin = plugin_cls()
    state = _create_tcg_state(tcg_id=tcg_id, plugin=plugin, event_bus=bus)
    state.game_id = f"{tcg_id}-{uuid.uuid4().hex[:8]}"

    _ACTIVE_SESSIONS[state.game_id] = {
        "tcg_id": tcg_id,
        "plugin": plugin,
        "bus": bus,
        "narrator": narrator,
        "strategist": HeuristicStrategist(),
        "state": state,
    }
    return {
        "game_id": state.game_id,
        "tcg_id": tcg_id,
        "turn": state.turn,
        "phase": state.phase,
        "active_player_id": state.active_player_id,
        "state": state.model_dump(),
        "narration": narrator.history,
    }


@app.get("/api/v1/duels/{game_id}")
def get_duel_state(game_id: str) -> dict[str, Any]:
    session = _ACTIVE_SESSIONS.get(game_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Partida no encontrada.")

    state = session["state"]
    plugin = session["plugin"]
    strategist: HeuristicStrategist = session["strategist"]
    winner, reason = evaluate_plugin_victory(plugin, state)
    suggestion = strategist.suggest_move(state, state.active_player_id)

    return {
        "game_id": game_id,
        "tcg_id": session["tcg_id"],
        "winner": winner.player_id if winner else None,
        "victory_reason": reason,
        "suggested_move": {
            "action_type": suggestion.action_type,
            "card_id": suggestion.card_id,
            "reason": getattr(suggestion, "reason", ""),
        },
        "state": state.model_dump(),
        "narration": session["narrator"].history,
    }


@app.post("/api/v1/duels/{game_id}/step")
def advance_duel_step(game_id: str) -> dict[str, Any]:
    session = _ACTIVE_SESSIONS.get(game_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Partida no encontrada.")

    state = step_plugin_turn(session["plugin"], session["state"], event_bus=session["bus"])
    winner, reason = evaluate_plugin_victory(session["plugin"], state)
    return {
        "game_id": game_id,
        "turn": state.turn,
        "phase": state.phase,
        "active_player_id": state.active_player_id,
        "winner": winner.player_id if winner else None,
        "victory_reason": reason,
        "narration": session["narrator"].history,
    }


@app.post("/api/v1/catalogs/{tcg_id}/sync")
def sync_tcg_catalog(tcg_id: str, payload: SyncCatalogRequest) -> dict[str, Any]:
    key = tcg_id.strip().lower()
    cache_root = settings.catalog_cache_dir

    if key == "magic":
        client = ScryfallCatalogClient(
            cache_dir=cache_root / "magic",
            ttl_seconds=settings.catalog_ttl_seconds,
        )
        return {"tcg_id": "magic", "summary": client.sync_latest(force_refresh=payload.force_refresh)}

    if key == "duel_monsters":
        client = YGOProDeckClient(
            cache_dir=cache_root / "duel_monsters",
            ttl_seconds=settings.catalog_ttl_seconds,
        )
        return {"tcg_id": "duel_monsters", "summary": client.sync_latest(force_refresh=payload.force_refresh)}

    if key == "pokemon":
        client = PokemonCatalogClient(
            cache_dir=cache_root / "pokemon",
            api_key=settings.pokemon_tcg_api_key,
            ttl_seconds=settings.catalog_ttl_seconds,
        )
        return {"tcg_id": "pokemon", "summary": client.sync_latest(force_refresh=payload.force_refresh)}

    raise HTTPException(status_code=400, detail=f"Catálogo para '{tcg_id}' no soportado.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_active_duel_for_ai(game_id: str):
    session = _ACTIVE_SESSIONS.get(game_id)
    if session is None:
        return None
    if isinstance(session, dict):
        state = session.get("state")
        narration = list(session.get("narration") or session.get("narration_log") or [])
        return (state, narration) if state is not None else None
    state = getattr(session, "state", None)
    narration = list(getattr(session, "narration", getattr(session, "narration_log", [])) or [])
    return (state, narration) if state is not None else None


app.include_router(build_ai_router(session_resolver=_resolve_active_duel_for_ai))