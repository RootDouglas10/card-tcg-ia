from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from card_tcg_ia.settings.models import (
    AuthProvider,
    DuelMonstersSettings,
    EffectiveUserSettings,
    GeneralGameSettings,
    GeneralGameSettingsPatch,
    MagicSettings,
    PokemonSettings,
    ProfileSettings,
    ProfileSettingsPatch,
    TcgId,
)

TCG_SETTINGS_MODELS: dict[TcgId, type[DuelMonstersSettings | PokemonSettings | MagicSettings]] = {
    "duel_monsters": DuelMonstersSettings,
    "pokemon": PokemonSettings,
    "magic": MagicSettings,
}


class SettingsStore:
    """Almacén de ajustes en 3 capas por usuario (listo para backend PostgreSQL JSONB)."""

    def __init__(self) -> None:
        self._records: dict[str, EffectiveUserSettings] = {}

    def get_or_create(
        self,
        user_id: str,
        auth_provider: AuthProvider = "local",
    ) -> EffectiveUserSettings:
        record = self._records.get(user_id)
        if record is None:
            record = EffectiveUserSettings(user_id=user_id, auth_provider=auth_provider)
            self._records[user_id] = record
        return record.model_copy(deep=True)

    def patch_profile(
        self,
        user_id: str,
        patch: ProfileSettingsPatch,
        auth_provider: AuthProvider = "local",
    ) -> EffectiveUserSettings:
        record = self.get_or_create(user_id, auth_provider=auth_provider)
        updates = patch.model_dump(exclude_none=True)
        merged_profile = record.profile.model_copy(update=updates)
        record.profile = ProfileSettings.model_validate(merged_profile.model_dump())
        record.updated_at = datetime.now(timezone.utc)
        self._records[user_id] = record
        return record.model_copy(deep=True)

    def patch_game(
        self,
        user_id: str,
        patch: GeneralGameSettingsPatch,
        auth_provider: AuthProvider = "local",
    ) -> EffectiveUserSettings:
        record = self.get_or_create(user_id, auth_provider=auth_provider)
        updates = patch.model_dump(exclude_none=True)
        merged_game = record.game.model_copy(update=updates)
        record.game = GeneralGameSettings.model_validate(merged_game.model_dump())
        record.updated_at = datetime.now(timezone.utc)
        self._records[user_id] = record
        return record.model_copy(deep=True)

    def patch_tcg(
        self,
        user_id: str,
        tcg_id: TcgId,
        raw_patch: dict[str, Any],
        auth_provider: AuthProvider = "local",
    ) -> EffectiveUserSettings:
        model_cls = TCG_SETTINGS_MODELS.get(tcg_id)
        if model_cls is None:
            raise ValueError(f"TCG no soportado: {tcg_id}")

        record = self.get_or_create(user_id, auth_provider=auth_provider)
        current_tcg = getattr(record.tcg, tcg_id)
        merged_data = {**current_tcg.model_dump(), **raw_patch}
        validated = model_cls.model_validate(merged_data)
        setattr(record.tcg, tcg_id, validated)
        record.updated_at = datetime.now(timezone.utc)
        self._records[user_id] = record
        return record.model_copy(deep=True)

    def delete_user(self, user_id: str) -> bool:
        return self._records.pop(user_id, None) is not None