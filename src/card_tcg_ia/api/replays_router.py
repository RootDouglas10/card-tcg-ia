from __future__ import annotations

from typing import Any, Callable

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from card_tcg_ia.core.replays import ReplaySnapshotStore, TurnSnapshotRecord, WhatIfBranchMetadata


class CreateWhatIfBranchRequest(BaseModel):
    step_index: int = Field(ge=0, description="Índice del snapshot desde el cual rebobinar y bifurcar")
    label: str = Field(default="What-If Tactical Branch", min_length=1, max_length=120)
    created_by: str | None = Field(default=None, max_length=64)


class CompareWhatIfRequest(BaseModel):
    branch_game_id: str = Field(min_length=3, max_length=80)
    source_step: int | None = Field(default=None, ge=0)
    branch_step: int | None = Field(default=None, ge=0)
    perspective_player_id: str | None = Field(default=None, max_length=64)


def build_replays_router(
    *,
    replay_store: ReplaySnapshotStore,
    session_ensurer: Callable[[str], dict[str, Any] | None],
    branch_spawner: Callable[[TurnSnapshotRecord, str, str | None], dict[str, Any]],
    ai_directive_builder: Callable[[str, str], dict[str, Any]] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/duels", tags=["replays-what-if"])

    @router.get("/{game_id}/replay")
    def get_duel_replay_timeline(game_id: str) -> dict[str, Any]:
        timeline = replay_store.list_timeline(game_id)
        if not timeline:
            session = session_ensurer(game_id)
            if session is None:
                raise HTTPException(status_code=404, detail="Partida o replay no encontrado.")
            timeline = replay_store.list_timeline(game_id)

        branches = [b.model_dump() for b in replay_store.list_branches_for_source(game_id)]
        origin_meta = replay_store.get_branch_metadata(game_id)

        return {
            "game_id": game_id,
            "total_steps": len(timeline),
            "origin_branch": origin_meta.model_dump() if origin_meta else None,
            "timeline": timeline,
            "branches": branches,
        }

    @router.get("/{game_id}/replay/steps/{step_index}")
    def get_duel_replay_step(game_id: str, step_index: int) -> dict[str, Any]:
        snap = replay_store.get_snapshot(game_id, step_index)
        if snap is None:
            session_ensurer(game_id)
            snap = replay_store.get_snapshot(game_id, step_index)
        if snap is None:
            raise HTTPException(
                status_code=404,
                detail=f"No existe el snapshot step_index={step_index} para la partida '{game_id}'.",
            )
        return snap.model_dump()

    @router.post("/{game_id}/replay/branch")
    def create_what_if_branch(game_id: str, payload: CreateWhatIfBranchRequest) -> dict[str, Any]:
        snap = replay_store.get_snapshot(game_id, payload.step_index)
        if snap is None:
            session_ensurer(game_id)
            snap = replay_store.get_snapshot(game_id, payload.step_index)
        if snap is None:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró el paso {payload.step_index} en '{game_id}' para bifurcar.",
            )

        spawned = branch_spawner(snap, payload.label, payload.created_by)
        meta = WhatIfBranchMetadata(
            branch_game_id=spawned["branch_game_id"],
            source_game_id=game_id,
            tcg_id=snap.tcg_id,
            branched_at_step=snap.step_index,
            branched_at_turn=snap.turn_number,
            label=payload.label,
            created_by=payload.created_by,
        )
        replay_store.register_branch(meta)

        return {
            "branch": meta.model_dump(),
            "duel": spawned["duel_payload"],
        }

    @router.post("/{game_id}/replay/compare")
    def compare_original_vs_what_if(game_id: str, payload: CompareWhatIfRequest) -> dict[str, Any]:
        try:
            comparison = replay_store.compare_lines(
                source_game_id=game_id,
                branch_game_id=payload.branch_game_id,
                source_step=payload.source_step,
                branch_step=payload.branch_step,
                perspective_player_id=payload.perspective_player_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        ai_hint: dict[str, Any] | None = None
        if ai_directive_builder is not None:
            question = (
                f"Compara la línea original ({game_id}) contra la rama What-If "
                f"({payload.branch_game_id}). Delta táctico actual: {comparison['advantage_delta']}."
            )
            ai_hint = ai_directive_builder(payload.branch_game_id, question)

        return {
            **comparison,
            "copilot_context": ai_hint,
        }

    return router