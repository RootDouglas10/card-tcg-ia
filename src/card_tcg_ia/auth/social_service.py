from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from card_tcg_ia.auth.social_models import (
    SocialAccountRecord,
    SocialAuthStartResponse,
    SocialLoginResult,
    SocialProvider,
    VerifiedSocialIdentity,
)
from card_tcg_ia.settings.models import ProfileSettingsPatch, TcgId
from card_tcg_ia.settings.store import SettingsStore


class SocialAuthError(ValueError):
    """Error base de autenticación social."""


class InvalidSocialStateError(SocialAuthError):
    """El state OAuth no existe, expiró o no corresponde al proveedor."""


class SocialLinkingDisabledError(SocialAuthError):
    """Las cuentas locales no pueden vincularse ni sincronizarse con redes sociales."""


@dataclass
class _PendingOAuthState:
    provider: SocialProvider
    initial_tcg_id: TcgId
    nonce: str
    redirect_uri: str
    expires_at: datetime


_PROVIDER_AUTH_BASE_URLS: dict[SocialProvider, str] = {
    "google": "https://accounts.google.com/o/oauth2/v2/auth",
    "microsoft": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
    "facebook": "https://www.facebook.com/v19.0/dialog/oauth",
    "apple": "https://appleid.apple.com/auth/authorize",
}


class SocialAuthService:
    """Gestiona login OAuth/OIDC aislado de cuentas locales y crea perfiles Nivel 0."""

    def __init__(
        self,
        settings_store: SettingsStore,
        state_ttl_seconds: int = 300,
    ) -> None:
        self._settings_store = settings_store
        self._state_ttl_seconds = state_ttl_seconds
        self._pending_states: dict[str, _PendingOAuthState] = {}
        self._accounts_by_key: dict[tuple[SocialProvider, str], SocialAccountRecord] = {}
        self._accounts_by_id: dict[str, SocialAccountRecord] = {}

    def start_login(
        self,
        provider: SocialProvider,
        initial_tcg_id: TcgId,
        redirect_uri: str,
    ) -> SocialAuthStartResponse:
        state = secrets.token_urlsafe(24)
        nonce = secrets.token_urlsafe(16)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self._state_ttl_seconds)

        self._pending_states[state] = _PendingOAuthState(
            provider=provider,
            initial_tcg_id=initial_tcg_id,
            nonce=nonce,
            redirect_uri=redirect_uri,
            expires_at=expires_at,
        )

        query = urlencode(
            {
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "state": state,
                "nonce": nonce,
                "scope": "openid email profile",
            }
        )
        auth_url = f"{_PROVIDER_AUTH_BASE_URLS[provider]}?{query}"

        return SocialAuthStartResponse(
            provider=provider,
            state=state,
            nonce=nonce,
            authorization_url=auth_url,
            initial_tcg_id=initial_tcg_id,
            expires_in_seconds=self._state_ttl_seconds,
        )

    def complete_login(
        self,
        provider: SocialProvider,
        state: str,
        identity: VerifiedSocialIdentity,
    ) -> SocialLoginResult:
        pending = self._pending_states.pop(state, None)
        now = datetime.now(timezone.utc)
        if pending is None or pending.provider != provider or pending.expires_at < now:
            raise InvalidSocialStateError("Estado OAuth inválido o expirado.")

        if identity.provider != provider:
            raise InvalidSocialStateError("El proveedor de la identidad no coincide.")

        account_key = (provider, identity.provider_subject_id)
        existing = self._accounts_by_key.get(account_key)

        if existing is None:
            user_id = f"soc_{provider}_{secrets.token_hex(8)}"
            display_name = (identity.display_name or f"Duelista-{provider[:3]}").strip()[:32]
            if len(display_name) < 2:
                display_name = "Duelista"

            # Toda cuenta social nueva nace en Nivel 0 (principiante) en el TCG elegido
            record = SocialAccountRecord(
                user_id=user_id,
                auth_provider=provider,
                provider_subject_id=identity.provider_subject_id,
                email=identity.email,
                display_name=display_name,
                avatar_url=identity.avatar_url,
                initial_tcg_id=pending.initial_tcg_id,
                tcg_levels={
                    "duel_monsters": 0,
                    "pokemon": 0,
                    "magic": 0,
                },
                created_at=now,
                last_synced_at=now,
            )
            self._accounts_by_key[account_key] = record
            self._accounts_by_id[user_id] = record

            # Inicializa las 3 capas de ajustes con el proveedor social
            self._settings_store.patch_profile(
                user_id=user_id,
                patch=ProfileSettingsPatch(
                    display_name=display_name,
                    avatar_url=identity.avatar_url,
                ),
                auth_provider=provider,
            )

            return SocialLoginResult(
                user_id=record.user_id,
                auth_provider=provider,
                is_new_social_account=True,
                initial_tcg_id=record.initial_tcg_id,
                player_level=record.tcg_levels[record.initial_tcg_id],
                display_name=record.display_name,
                email=record.email,
                avatar_url=record.avatar_url,
                last_synced_at=record.last_synced_at,
            )

        # Cuenta social existente: sincroniza solo metadatos permitidos sin tocar progreso
        existing.email = identity.email or existing.email
        existing.last_synced_at = now

        current_settings = self._settings_store.get_or_create(
            existing.user_id, auth_provider=provider
        )
        if current_settings.profile.sync_social_avatar and identity.avatar_url:
            existing.avatar_url = identity.avatar_url
            self._settings_store.patch_profile(
                user_id=existing.user_id,
                patch=ProfileSettingsPatch(avatar_url=identity.avatar_url),
                auth_provider=provider,
            )

        return SocialLoginResult(
            user_id=existing.user_id,
            auth_provider=provider,
            is_new_social_account=False,
            initial_tcg_id=existing.initial_tcg_id,
            player_level=existing.tcg_levels[existing.initial_tcg_id],
            display_name=current_settings.profile.display_name,
            email=existing.email,
            avatar_url=existing.avatar_url,
            last_synced_at=existing.last_synced_at,
        )

    def assert_local_linking_forbidden(self, current_auth_provider: str) -> None:
        """Bloquea cualquier intento de vincular una cuenta local con una red social."""
        if current_auth_provider == "local":
            raise SocialLinkingDisabledError(
                "Las cuentas creadas por registro local no pueden sincronizarse con redes sociales."
            )

    def get_account(self, user_id: str) -> SocialAccountRecord | None:
        return self._accounts_by_id.get(user_id)

    def delete_account(self, user_id: str) -> bool:
        record = self._accounts_by_id.pop(user_id, None)
        if record is None:
            return False
        self._accounts_by_key.pop(
            (record.auth_provider, record.provider_subject_id), None
        )
        return True