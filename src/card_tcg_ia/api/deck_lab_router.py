from __future__ import annotations

from typing import Any, Callable

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from card_tcg_ia.progression.deck_lab import (
    DeckCardSpec,
    DeckLaboratoryService,
    HypergeometricQuery,
    SupportedLabTCG,
    TargetGroupSpec,
)


class HypergeometricBatchRequest(BaseModel):
    queries: list[HypergeometricQuery] = Field(min_length=1, max_length=25)


class AnalyzeDeckRequest(BaseModel):
    tcg_id: SupportedLabTCG
    cards: list[DeckCardSpec] = Field(min_length=1)
    going_first: bool = True
    enable_mulligan: bool = True
    iterations: int = Field(default=1000, ge=100, le=5000)
    rng_seed: int | None = 42
    custom_targets: list[TargetGroupSpec] = Field(default_factory=list)


class GoldfishSimulationRequest(BaseModel):
    tcg_id: SupportedLabTCG
    cards: list[DeckCardSpec] = Field(min_length=1)
    turns: int = Field(default=3, ge=1, le=5)
    going_first: bool = True
    enable_mulligan: bool = True
    rng_seed: int | None = 42
    include_copilot_advice: bool = False


def build_deck_lab_router(
    deck_lab_service: DeckLaboratoryService,
    ai_advisor: Callable[[str, str], dict[str, Any]] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/deck-lab", tags=["deck-laboratory"])

    @router.post("/hypergeometric")
    def calculate_hypergeometric_probabilities(
        payload: HypergeometricBatchRequest,
    ) -> dict[str, Any]:
        try:
            results = deck_lab_service.evaluate_hypergeometric_batch(payload.queries)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"count": len(results), "results": results}

    @router.post("/analyze")
    def analyze_deck_consistency(payload: AnalyzeDeckRequest) -> dict[str, Any]:
        try:
            return deck_lab_service.analyze_deck(
                tcg_id=payload.tcg_id,
                cards=payload.cards,
                going_first=payload.going_first,
                enable_mulligan=payload.enable_mulligan,
                iterations=payload.iterations,
                rng_seed=payload.rng_seed,
                custom_targets=payload.custom_targets,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/goldfish")
    def run_goldfish_opening_turns(payload: GoldfishSimulationRequest) -> dict[str, Any]:
        try:
            sim = deck_lab_service.run_goldfish_simulation(
                tcg_id=payload.tcg_id,
                cards=payload.cards,
                turns=payload.turns,
                going_first=payload.going_first,
                enable_mulligan=payload.enable_mulligan,
                rng_seed=payload.rng_seed,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        copilot_advice: dict[str, Any] | None = None
        if payload.include_copilot_advice and ai_advisor is not None:
            summary = sim["summary"]
            question = (
                f"Evalúa esta prueba Goldfish de {payload.turns} turnos en {payload.tcg_id}: "
                f"grado {summary['consistency_grade']} ({summary['consistency_score']}/100), "
                f"{summary['total_cards_played']} cartas jugadas y {sim['mulligans_taken']} mulligans."
            )
            copilot_advice = ai_advisor(payload.tcg_id, question)

        return {
            **sim,
            "copilot_advice": copilot_advice,
        }

    return router