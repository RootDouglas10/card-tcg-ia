from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from card_tcg_ia.progression.draft_service import (
    DraftAndFormatService,
    DraftMode,
    SupportedDraftTCG,
    validate_deck_against_custom_ruleset,
)


class CreateCustomRulesetRequest(BaseModel):
    tcg_id: SupportedDraftTCG
    name: str = Field(min_length=2, max_length=120)
    description: str = ""
    min_deck_size: int = Field(default=40, ge=1)
    max_deck_size: int = Field(default=60, ge=1)
    max_copies_per_card: int = Field(default=3, ge=1)
    singleton: bool = False
    allowed_rarities: list[str] = Field(default_factory=list)
    banned_cards: list[str] = Field(default_factory=list)
    restricted_cards: dict[str, int] = Field(default_factory=dict)
    starting_life: int | None = None
    prize_cards: int | None = None
    created_by: str | None = None


class ValidateCustomDeckRequest(BaseModel):
    deck_cards: list[str] = Field(default_factory=list)
    card_rarities: dict[str, str] = Field(default_factory=dict)


class CreateDraftRoomRequest(BaseModel):
    tcg_id: SupportedDraftTCG
    host_user_id: str = Field(min_length=2, max_length=64)
    mode: DraftMode = "booster_draft"
    ruleset_id: str | None = None
    max_seats: int = Field(default=4, ge=2, le=16)
    packs_per_player: int = Field(default=3, ge=1, le=12)
    pack_size: int = Field(default=15, ge=1, le=30)
    cube_cards: list[Any] = Field(default_factory=list)
    auto_fill_bots: bool = False


class JoinDraftRoomRequest(BaseModel):
    user_id: str = Field(min_length=2, max_length=64)
    is_bot: bool = False


class StartDraftRoomRequest(BaseModel):
    rng_seed: int | None = None


class MakeDraftPickRequest(BaseModel):
    user_id: str = Field(min_length=2, max_length=64)
    card_id: str = Field(min_length=1, max_length=120)


class SubmitDraftDeckRequest(BaseModel):
    user_id: str = Field(min_length=2, max_length=64)
    deck_cards: list[str] = Field(default_factory=list)


def build_draft_router(draft_service: DraftAndFormatService) -> APIRouter:
    router = APIRouter(prefix="/api/v1/draft", tags=["custom-formats-and-draft"])

    @router.post("/rulesets")
    def create_custom_ruleset(payload: CreateCustomRulesetRequest) -> dict[str, Any]:
        try:
            ruleset = draft_service.create_ruleset(
                tcg_id=payload.tcg_id,
                name=payload.name,
                description=payload.description,
                min_deck_size=payload.min_deck_size,
                max_deck_size=payload.max_deck_size,
                max_copies_per_card=payload.max_copies_per_card,
                singleton=payload.singleton,
                allowed_rarities=payload.allowed_rarities,
                banned_cards=payload.banned_cards,
                restricted_cards=payload.restricted_cards,
                starting_life=payload.starting_life,
                prize_cards=payload.prize_cards,
                created_by=payload.created_by,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return ruleset.model_dump()

    @router.get("/rulesets")
    def list_custom_rulesets(tcg_id: str | None = Query(default=None)) -> dict[str, Any]:
        items = [r.model_dump() for r in draft_service.list_rulesets(tcg_id=tcg_id)]
        return {"count": len(items), "rulesets": items}

    @router.post("/rulesets/{ruleset_id}/validate-deck")
    def validate_deck_in_custom_ruleset(
        ruleset_id: str, payload: ValidateCustomDeckRequest
    ) -> dict[str, Any]:
        ruleset = draft_service.get_ruleset(ruleset_id)
        if ruleset is None:
            raise HTTPException(status_code=404, detail=f"Ruleset '{ruleset_id}' no encontrado.")
        return validate_deck_against_custom_ruleset(
            ruleset=ruleset,
            deck_cards=payload.deck_cards,
            card_rarities=payload.card_rarities,
        )

    @router.post("/rooms")
    def create_draft_room(payload: CreateDraftRoomRequest) -> dict[str, Any]:
        try:
            room = draft_service.create_room(
                tcg_id=payload.tcg_id,
                host_user_id=payload.host_user_id,
                mode=payload.mode,
                ruleset_id=payload.ruleset_id,
                max_seats=payload.max_seats,
                packs_per_player=payload.packs_per_player,
                pack_size=payload.pack_size,
                cube_cards=payload.cube_cards,
                auto_fill_bots=payload.auto_fill_bots,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return draft_service.get_room_view(room.room_id, viewer_user_id=payload.host_user_id)

    @router.get("/rooms/{room_id}")
    def get_draft_room_state(
        room_id: str, viewer_user_id: str | None = Query(default=None)
    ) -> dict[str, Any]:
        try:
            return draft_service.get_room_view(room_id, viewer_user_id=viewer_user_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/rooms/{room_id}/join")
    def join_draft_room(room_id: str, payload: JoinDraftRoomRequest) -> dict[str, Any]:
        try:
            draft_service.join_room(room_id, payload.user_id, is_bot=payload.is_bot)
            return draft_service.get_room_view(room_id, viewer_user_id=payload.user_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/rooms/{room_id}/start")
    def start_draft_room(room_id: str, payload: StartDraftRoomRequest) -> dict[str, Any]:
        try:
            draft_service.start_room(room_id, rng_seed=payload.rng_seed)
            return draft_service.get_room_view(room_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/rooms/{room_id}/pick")
    def make_draft_pick(room_id: str, payload: MakeDraftPickRequest) -> dict[str, Any]:
        try:
            draft_service.make_pick(room_id, payload.user_id, payload.card_id)
            return draft_service.get_room_view(room_id, viewer_user_id=payload.user_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/rooms/{room_id}/submit-deck")
    def submit_temporary_draft_deck(room_id: str, payload: SubmitDraftDeckRequest) -> dict[str, Any]:
        try:
            result = draft_service.submit_temporary_deck(
                room_id, payload.user_id, payload.deck_cards
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        if not result["is_legal"]:
            raise HTTPException(status_code=422, detail=result)
        return result

    return router