from __future__ import annotations

import copy
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from card_tcg_ia import __version__
from card_tcg_ia.ai.assist_context import build_assist_payload
from card_tcg_ia.ai.narrator import AnimeNarrator, NarrationLine
from card_tcg_ia.ai.strategist import HeuristicStrategist
from card_tcg_ia.api import social_router, worlds_router
from card_tcg_ia.api.ai_router import build_ai_router
from card_tcg_ia.api.auth_router import router as auth_router
from card_tcg_ia.api.deck_lab_router import build_deck_lab_router
from card_tcg_ia.api.draft_router import build_draft_router
from card_tcg_ia.api.p2p_exchange_router import build_p2p_exchange_router
from card_tcg_ia.api.replays_router import build_replays_router
from card_tcg_ia.api.routers.magic import (
    magic_economy_router,
    magic_matchmaking_router,
    magic_progression_router,
)
from card_tcg_ia.api.routers.pokemon import (
    pokemon_economy_router,
    pokemon_matchmaking_router,
    pokemon_progression_router,
)
from card_tcg_ia.api.routers.ygo import (
    ygo_economy_router,
    ygo_matchmaking_router,
    ygo_progression_router,
)
from card_tcg_ia.api.session_store import DuelSessionStore
from card_tcg_ia.catalogs.redis_cache import invalidate_tcg_catalog_cache
from card_tcg_ia.catalogs.sync_pipeline import AutoCatalogSyncPipeline, CatalogSnapshot
from card_tcg_ia.config import get_settings
from card_tcg_ia.core.events import EventBus
from card_tcg_ia.core.models import GameState
from card_tcg_ia.core.replays import ReplaySnapshotStore, TurnSnapshotRecord
from card_tcg_ia.main import (
    PLUGINS,
    _create_tcg_state,
    evaluate_plugin_victory,
    step_plugin_turn,
)
from card_tcg_ia.plugins.duel_monsters.ygoprodeck_client import YGOProDeckClient
from card_tcg_ia.plugins.magic.scryfall_client import ScryfallCatalogClient
from card_tcg_ia.plugins.pokemon.catalog import PokemonCatalogClient
from card_tcg_ia.progression.deck_lab import DeckLaboratoryService
from card_tcg_ia.progression.draft_service import DraftAndFormatService
from card_tcg_ia.progression.postgres_world_repository import PostgresWorldRepository
from card_tcg_ia.social.p2p_exchange import P2PExchangeService
from card_tcg_ia.api.tournaments_router import build_tournaments_router
from card_tcg_ia.progression.tournaments_service import SwissTournamentAndGuildService

settings = get_settings()
SESSION_STORE = DuelSessionStore(settings=settings)
WORLD_REPO = PostgresWorldRepository(dsn=SESSION_STORE.pg_dsn)
REPLAY_STORE = ReplaySnapshotStore(dsn=SESSION_STORE.pg_dsn)
DRAFT_SERVICE = DraftAndFormatService(dsn=SESSION_STORE.pg_dsn)
P2P_EXCHANGE_SERVICE = P2PExchangeService(dsn=SESSION_STORE.pg_dsn)
DECK_LAB_SERVICE = DeckLaboratoryService(redis_url=SESSION_STORE.settings.redis_url)
TOURNAMENTS_SERVICE = SwissTournamentAndGuildService(
    dsn=SESSION_STORE.pg_dsn,
    world_repo=WORLD_REPO,
)
CATALOG_SYNC_PIPELINE = AutoCatalogSyncPipeline(cache_invalidator=invalidate_tcg_catalog_cache)

app = FastAPI(
    title="Card TCG IA — Multi-TCG API",
    version=__version__,
    description=(
        "API REST para simulación de duelos, persistencia PostgreSQL/Redis, "
        "copiloto táctico Multi-IA/MCP y sincronización de catálogos Multi-TCG."
    ),
)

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


class CreateDuelRequest(BaseModel):
    tcg_id: str = Field(default="duel_monsters", description="magic, duel_monsters o pokemon")


class SyncCatalogRequest(BaseModel):
    force_refresh: bool = True
    source_version: str = Field(default="latest", max_length=64)
    sets: list[dict[str, Any]] = Field(default_factory=list)
    cards: list[dict[str, Any]] = Field(default_factory=list)
    legality_rules: list[dict[str, Any]] = Field(default_factory=list)


_ACTIVE_SESSIONS: dict[str, dict[str, Any]] = {}


def _instantiate_plugin(entry: Any) -> Any:
    """Soporta tanto entradas registradas como clase como instancias ya creadas (ej. PokemonTCGPlugin)."""
    return entry() if callable(entry) else entry


def _serialize_narration(lines: list[Any]) -> list[Any]:
    return [line.model_dump(mode="json") if hasattr(line, "model_dump") else line for line in lines]


def _check_infrastructure() -> dict[str, str]:
    status = {"postgres": "unconfigured", "redis": "unconfigured"}
    try:
        import psycopg

        conn_str = SESSION_STORE.pg_dsn
        with psycopg.connect(conn_str, connect_timeout=2) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                status["postgres"] = "connected"
    except Exception as exc:
        status["postgres"] = f"offline ({type(exc).__name__})"

    try:
        import redis

        client = redis.from_url(SESSION_STORE.settings.redis_url, socket_connect_timeout=2)
        if client.ping():
            status["redis"] = "connected"
    except Exception as exc:
        status["redis"] = f"offline ({type(exc).__name__})"

    return status


def _persist_live_session(
    session: dict[str, Any],
    *,
    winner_player_id: str | None = None,
    victory_reason: str | None = None,
) -> None:
    narrator: AnimeNarrator = session["narrator"]
    SESSION_STORE.save_duel(
        tcg_id=str(session["tcg_id"]),
        state=session["state"],
        narration=_serialize_narration(list(narrator.history)),
        winner_player_id=winner_player_id,
        victory_reason=victory_reason,
    )


def _get_or_restore_session(game_id: str) -> dict[str, Any] | None:
    """
    Devuelve la sesión activa en proceso o la rehidrata transparentemente
    desde Redis 7 / PostgreSQL 17 si el servidor fue reiniciado.
    """
    existing = _ACTIVE_SESSIONS.get(game_id)
    if existing is not None:
        return existing

    envelope = SESSION_STORE.load_duel_envelope(game_id)
    if envelope is None:
        return None

    tcg_id = str(envelope["tcg_id"]).strip().lower()
    plugin_entry = PLUGINS.get(tcg_id)
    if plugin_entry is None:
        return None

    bus = EventBus()
    narrator = AnimeNarrator(event_bus=bus)
    saved_narration = list(envelope.get("narration_log") or [])
    for item in saved_narration:
        if isinstance(item, dict):
            try:
                narrator.history.append(NarrationLine.model_validate(item))
            except Exception:
                narrator.history.append(item)  # type: ignore[arg-type]
        else:
            narrator.history.append(item)  # type: ignore[arg-type]

    plugin = _instantiate_plugin(plugin_entry)
    state = GameState.model_validate(envelope["state_snapshot"])
    state.game_id = game_id

    restored = {
        "tcg_id": tcg_id,
        "plugin": plugin,
        "bus": bus,
        "narrator": narrator,
        "strategist": HeuristicStrategist(),
        "state": state,
    }
    _ACTIVE_SESSIONS[game_id] = restored
    return restored


def _ensure_session_with_initial_snapshot(game_id: str) -> dict[str, Any] | None:
    session = _get_or_restore_session(game_id)
    if session is not None and not REPLAY_STORE.list_timeline(game_id):
        REPLAY_STORE.record_snapshot(
            game_id=game_id,
            tcg_id=str(session["tcg_id"]),
            state=session["state"],
            narration=_serialize_narration(list(session["narrator"].history)),
            step_index=0,
        )
    return session


def _spawn_what_if_branch_session(
    snapshot: TurnSnapshotRecord,
    label: str,
    created_by: str | None = None,
) -> dict[str, Any]:
    tcg_id = snapshot.tcg_id.strip().lower()
    plugin_entry = PLUGINS.get(tcg_id)
    if plugin_entry is None:
        raise HTTPException(status_code=400, detail=f"TCG '{tcg_id}' no soportado.")

    branch_game_id = f"{tcg_id}-whatif-{uuid.uuid4().hex[:8]}"
    cloned_state = GameState.model_validate(copy.deepcopy(snapshot.state_snapshot))
    cloned_state.game_id = branch_game_id

    bus = EventBus()
    narrator = AnimeNarrator(event_bus=bus)
    for item in snapshot.narration_snapshot:
        if isinstance(item, dict):
            try:
                narrator.history.append(NarrationLine.model_validate(item))
            except Exception:
                narrator.history.append(item)  # type: ignore[arg-type]
        else:
            narrator.history.append(item)  # type: ignore[arg-type]

    narrator.history.append(
        NarrationLine(
            event_type="what_if_branched",
            style="shonen_duel",
            headline=f"¡LÍNEA WHAT-IF: {label.upper()}!",
            body=(
                f"Rebobinado desde {snapshot.game_id} (paso {snapshot.step_index}, "
                f"turno {snapshot.turn_number}, fase {snapshot.phase})."
            ),
            tags=[tcg_id, "what_if", "replay"],
        )
    )

    session = {
        "tcg_id": tcg_id,
        "plugin": _instantiate_plugin(plugin_entry),
        "bus": bus,
        "narrator": narrator,
        "strategist": HeuristicStrategist(),
        "state": cloned_state,
    }
    _ACTIVE_SESSIONS[branch_game_id] = session
    _persist_live_session(session)

    serialized_narration = _serialize_narration(list(narrator.history))
    REPLAY_STORE.record_snapshot(
        game_id=branch_game_id,
        tcg_id=tcg_id,
        state=cloned_state,
        narration=serialized_narration,
        step_index=0,
        parent_game_id=snapshot.game_id,
        branched_from_step=snapshot.step_index,
    )

    return {
        "branch_game_id": branch_game_id,
        "duel_payload": {
            "game_id": branch_game_id,
            "tcg_id": tcg_id,
            "turn": cloned_state.turn,
            "phase": cloned_state.phase,
            "active_player_id": cloned_state.active_player_id,
            "state": cloned_state.model_dump(),
            "narration": serialized_narration,
        },
    }


def build_duel_ai_directive(
    game_id: str,
    *,
    provider_name: str = "byok-generic",
    user_question: str = "",
    format_id: str | None = None,
    legality_overrides: list[str] | None = None,
) -> dict[str, Any]:
    session = _get_or_restore_session(game_id)
    tcg_id = str(session["tcg_id"]) if session is not None else "duel_monsters"
    return build_assist_payload(
        tcg_id=tcg_id,
        format_id=format_id,
        provider_name=provider_name,
        user_question=user_question,
        legality_overrides=legality_overrides,
    )


@app.get("/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": __version__,
        "environment": SESSION_STORE.settings.app_env,
        "supported_tcgs": [k for k in PLUGINS.keys() if k != "generic"],
        "services": _check_infrastructure(),
    }


@app.get("/api/v1/duels")
def list_duels(
    limit: int = Query(default=20, ge=1, le=100),
    tcg_id: str | None = Query(default=None),
) -> dict[str, Any]:
    items = SESSION_STORE.list_recent_duels(limit=limit, tcg_id=tcg_id)
    return {"count": len(items), "duels": items}


@app.post("/api/v1/duels")
def create_duel(payload: CreateDuelRequest) -> dict[str, Any]:
    tcg_id = payload.tcg_id.strip().lower()
    plugin_entry = PLUGINS.get(tcg_id)
    if plugin_entry is None:
        raise HTTPException(status_code=400, detail=f"TCG '{tcg_id}' no soportado.")

    bus = EventBus()
    narrator = AnimeNarrator(event_bus=bus)
    plugin = _instantiate_plugin(plugin_entry)
    state = _create_tcg_state(tcg_id=tcg_id, plugin=plugin, event_bus=bus)
    state.game_id = f"{tcg_id}-{uuid.uuid4().hex[:8]}"

    if not narrator.history:
        narrator.history.append(
            NarrationLine(
                event_type="duel_initialized",
                style="shonen_duel",
                headline=f"¡DUELO DE {tcg_id.upper()} INICIADO!",
                body=f"Comienza el turno {state.turn} en fase {state.phase}.",
                tags=[tcg_id, "setup"],
            )
        )

    session = {
        "tcg_id": tcg_id,
        "plugin": plugin,
        "bus": bus,
        "narrator": narrator,
        "strategist": HeuristicStrategist(),
        "state": state,
    }
    _ACTIVE_SESSIONS[state.game_id] = session
    _persist_live_session(session)

    serialized_narration = _serialize_narration(narrator.history)
    REPLAY_STORE.record_snapshot(
        game_id=state.game_id,
        tcg_id=tcg_id,
        state=state,
        narration=serialized_narration,
        step_index=0,
    )

    return {
        "game_id": state.game_id,
        "tcg_id": tcg_id,
        "turn": state.turn,
        "phase": state.phase,
        "active_player_id": state.active_player_id,
        "state": state.model_dump(),
        "narration": serialized_narration,
    }


@app.get("/api/v1/duels/{game_id}")
def get_duel_state(game_id: str) -> dict[str, Any]:
    session = _get_or_restore_session(game_id)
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
        "narration": _serialize_narration(session["narrator"].history),
    }


@app.post("/api/v1/duels/{game_id}/step")
def advance_duel_step(game_id: str) -> dict[str, Any]:
    session = _get_or_restore_session(game_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Partida no encontrada.")

    if not REPLAY_STORE.list_timeline(game_id):
        REPLAY_STORE.record_snapshot(
            game_id=game_id,
            tcg_id=str(session["tcg_id"]),
            state=session["state"],
            narration=_serialize_narration(session["narrator"].history),
            step_index=0,
        )

    prev_len = len(session["narrator"].history)
    state = step_plugin_turn(session["plugin"], session["state"], event_bus=session["bus"])
    session["state"] = state

    if len(session["narrator"].history) == prev_len:
        session["narrator"].history.append(
            NarrationLine(
                event_type="turn_advanced",
                style="shonen_duel",
                headline=f"Turno {state.turn} — {state.phase}",
                body=f"Turno activo para {state.active_player_id}.",
                tags=[str(session["tcg_id"]), "step"],
            )
        )

    winner, reason = evaluate_plugin_victory(session["plugin"], state)
    winner_id = winner.player_id if winner else None
    _persist_live_session(session, winner_player_id=winner_id, victory_reason=reason)

    serialized_narration = _serialize_narration(session["narrator"].history)
    REPLAY_STORE.record_snapshot(
        game_id=game_id,
        tcg_id=str(session["tcg_id"]),
        state=state,
        narration=serialized_narration,
    )

    return {
        "game_id": game_id,
        "turn": state.turn,
        "phase": state.phase,
        "active_player_id": state.active_player_id,
        "winner": winner_id,
        "victory_reason": reason,
        "narration": serialized_narration,
    }


@app.post("/api/v1/catalogs/{tcg_id}/sync")
def sync_tcg_catalog(tcg_id: str, payload: SyncCatalogRequest) -> dict[str, Any]:
    key = tcg_id.strip().lower()
    cache_root = SESSION_STORE.settings.catalog_cache_dir

    if key == "magic":
        client = ScryfallCatalogClient(
            cache_dir=cache_root / "magic",
            ttl_seconds=SESSION_STORE.settings.catalog_ttl_seconds,
        )
        summary = client.sync_latest(force_refresh=payload.force_refresh)
    elif key == "duel_monsters":
        client = YGOProDeckClient(
            cache_dir=cache_root / "duel_monsters",
            ttl_seconds=SESSION_STORE.settings.catalog_ttl_seconds,
        )
        summary = client.sync_latest(force_refresh=payload.force_refresh)
    elif key == "pokemon":
        client = PokemonCatalogClient(
            cache_dir=cache_root / "pokemon",
            api_key=SESSION_STORE.settings.pokemon_tcg_api_key,
            ttl_seconds=SESSION_STORE.settings.catalog_ttl_seconds,
        )
        summary = client.sync_latest(force_refresh=payload.force_refresh)
    else:
        raise HTTPException(status_code=400, detail=f"Catálogo para '{tcg_id}' no soportado.")

    snapshot = CatalogSnapshot(
        tcg_id=key,  # type: ignore[arg-type]
        source_name="catalog_sync_endpoint",
        source_version=payload.source_version,
        sets=payload.sets,
        cards=payload.cards,
        legality_rules=payload.legality_rules,
    )
    pipeline_run = CATALOG_SYNC_PIPELINE.sync_snapshot(snapshot)
    WORLD_REPO.record_sync_run(pipeline_run)

    return {
        "tcg_id": key,
        "summary": summary,
        "pipeline_run": pipeline_run,
    }


def _resolve_active_duel_for_ai(game_id: str) -> tuple[Any, list[Any]] | None:
    session = _get_or_restore_session(game_id)
    if session is None:
        return None
    state = session.get("state")
    narrator = session.get("narrator")
    narration = list(getattr(narrator, "history", []) or [])
    return (state, narration) if state is not None else None


app.include_router(build_ai_router(session_resolver=_resolve_active_duel_for_ai))
app.include_router(auth_router)
app.include_router(social_router.router)
app.include_router(ygo_progression_router.router)
app.include_router(ygo_matchmaking_router.router)
app.include_router(ygo_economy_router.router)
app.include_router(pokemon_progression_router.router)
app.include_router(pokemon_matchmaking_router.router)
app.include_router(pokemon_economy_router.router)
app.include_router(magic_progression_router.router)
app.include_router(magic_matchmaking_router.router)
app.include_router(magic_economy_router.router)
app.include_router(worlds_router.router)
app.include_router(
    build_replays_router(
        replay_store=REPLAY_STORE,
        session_ensurer=_ensure_session_with_initial_snapshot,
        branch_spawner=_spawn_what_if_branch_session,
        ai_directive_builder=lambda gid, q: build_duel_ai_directive(gid, user_question=q),
    )
)
app.include_router(build_draft_router(DRAFT_SERVICE))
app.include_router(build_p2p_exchange_router(P2P_EXCHANGE_SERVICE))
app.include_router(
    build_deck_lab_router(
        DECK_LAB_SERVICE,
        ai_advisor=lambda tcg_id, q: build_assist_payload(
            tcg_id=tcg_id,
            format_id=None,
            provider_name="byok-generic",
            user_question=q,
            legality_overrides=None,
        ),        
    )
)
app.include_router(build_tournaments_router(TOURNAMENTS_SERVICE))