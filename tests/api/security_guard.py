from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import Header, HTTPException, Request
from pydantic import BaseModel, Field


class AuthenticatedPrincipal(BaseModel):
    user_id: str
    roles: list[str] = Field(default_factory=lambda: ["player"])
    is_authenticated: bool = True

    @property
    def is_admin_or_judge(self) -> bool:
        return any(r in {"admin", "judge"} for r in self.roles)


def _get_signing_secret() -> str:
    for env_key in ("JWT_SECRET_KEY", "AUTH_SECRET_KEY", "SECRET_KEY"):
        val = os.getenv(env_key, "").strip()
        if val:
            return val
    return "card-tcg-ia-dev-secret-change-in-prod-2026"


def _is_strict_auth_enforced(request: Request, require_auth_header: str | None) -> bool:
    """
    Activa modo estricto (401 obligatorio sin Bearer token) cuando:
    - APP_ENV es 'production' o 'staging'
    - SECURITY_ENFORCE_AUTH es 'true' / '1'
    - El cliente (ej. Frontend :3000 o tests de seguridad) envía 'X-Enforce-Auth: true'
    """
    if require_auth_header and require_auth_header.strip().lower() in {"1", "true", "yes"}:
        return True
    enforce_env = os.getenv("SECURITY_ENFORCE_AUTH", "").strip().lower()
    if enforce_env in {"1", "true", "yes"}:
        return True
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    return app_env in {"production", "prod", "staging"}


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def create_hs256_access_token(
    *,
    user_id: str,
    roles: list[str] | None = None,
    expires_in_seconds: int = 3600,
    secret: str | None = None,
) -> str:
    """Genera un JWT estándar HS256 (header.payload.signature) para clientes y pruebas."""
    signing_secret = (secret or _get_signing_secret()).encode("utf-8")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "roles": roles or ["player"],
        "iat": now,
        "exp": now + expires_in_seconds,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(signing_secret, signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def verify_hs256_access_token(token: str, *, secret: str | None = None) -> AuthenticatedPrincipal:
    """Verifica firma constante, estructura y expiración de un JWT HS256."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Formato de Bearer token inválido.")

    h_b64, p_b64, s_b64 = parts
    try:
        header = json.loads(_b64url_decode(h_b64).decode("utf-8"))
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
        provided_sig = _b64url_decode(s_b64)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Token malformado o ilegible.") from exc

    if header.get("alg") != "HS256":
        raise HTTPException(status_code=401, detail="Algoritmo de firma no permitido.")

    signing_secret = (secret or _get_signing_secret()).encode("utf-8")
    expected_sig = hmac.new(
        signing_secret, f"{h_b64}.{p_b64}".encode("ascii"), hashlib.sha256
    ).digest()

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise HTTPException(status_code=401, detail="Firma de token inválida.")

    now = int(time.time())
    exp = payload.get("exp")
    if exp is not None:
        try:
            if now >= int(exp):
                raise HTTPException(status_code=401, detail="El token de acceso ha expirado.")
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="Claim 'exp' inválido en token.") from exc

    sub = str(payload.get("sub") or payload.get("user_id") or "").strip()
    if not sub:
        raise HTTPException(status_code=401, detail="El token no contiene identidad ('sub').")

    raw_roles = payload.get("roles") or ["player"]
    roles = [str(r).strip().lower() for r in raw_roles] if isinstance(raw_roles, list) else ["player"]

    return AuthenticatedPrincipal(user_id=sub, roles=roles, is_authenticated=True)


def get_optional_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_enforce_auth: str | None = Header(default=None),
) -> AuthenticatedPrincipal | None:
    """
    Extrae el usuario autenticado si viene Authorization: Bearer <token>.
    Si el token viene presente pero es inválido -> siempre lanza 401.
    Si no viene token y el modo estricto está activo -> lanza 401.
    """
    strict = _is_strict_auth_enforced(request, x_enforce_auth)

    if authorization:
        scheme, _, param = authorization.strip().partition(" ")
        if scheme.lower() != "bearer" or not param.strip():
            raise HTTPException(
                status_code=401,
                detail="Encabezado Authorization debe usar el esquema 'Bearer <token>'.",
            )
        return verify_hs256_access_token(param.strip())

    if strict:
        raise HTTPException(
            status_code=401,
            detail="Autenticación Bearer requerida para esta operación.",
        )
    return None


def assert_actor_matches_principal(
    principal: AuthenticatedPrincipal | None,
    claimed_user_id: str,
    *,
    action_label: str = "ejecutar esta operación",
) -> str:
    """
    Garantiza que nadie pueda suplantar a otro user_id cuando está autenticado.
    Los roles admin/judge pueden actuar en nombre administrativo si fuese requerido,
    salvo en acciones personales donde se fuerza coincidencia exacta.
    """
    clean_claim = claimed_user_id.strip()
    if principal is None:
        return clean_claim

    if principal.user_id != clean_claim and not principal.is_admin_or_judge:
        raise HTTPException(
            status_code=403,
            detail=(
                f"Acceso denegado: el token pertenece a '{principal.user_id}', "
                f"no puedes suplantar a '{clean_claim}' para {action_label}."
            ),
        )
    return clean_claim


def assert_time_override_allowed(
    principal: AuthenticatedPrincipal | None,
    as_of_iso: str | None,
) -> None:
    """
    Impide que usuarios normales en producción manipulen relojes de expiración ('as_of_iso')
    para forzar vencimientos prematuros de préstamos o trades.
    """
    if not as_of_iso:
        return
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    if app_env in {"production", "prod", "staging"}:
        if principal is None or "admin" not in principal.roles:
            raise HTTPException(
                status_code=403,
                detail="El parámetro 'as_of_iso' está restringido exclusivamente a administradores.",
            )
    elif principal is not None and not principal.is_admin_or_judge:
        raise HTTPException(
            status_code=403,
            detail="Un usuario estándar autenticado no tiene permisos para alterar 'as_of_iso'.",
        )


def redact_fog_of_war_state(
    state_snapshot: dict[str, Any],
    *,
    viewer_player_id: str | None = None,
) -> dict[str, Any]:
    """
    Oculta cartas privadas (mano, mazo/librería y premios bocabajo) de cualquier jugador
    que no coincida con viewer_player_id. Si viewer_player_id es None (espectador público),
    redacta las zonas ocultas de AMBOS jugadores conservando únicamente el conteo.
    """
    import copy

    safe_state = copy.deepcopy(state_snapshot)
    hidden_zones = {"hand", "deck", "library", "prizes", "extra_deck"}

    players = safe_state.get("players")
    if isinstance(players, dict):
        for pid, pdata in players.items():
            if not isinstance(pdata, dict):
                continue
            if viewer_player_id is not None and str(pid) == str(viewer_player_id):
                # Aun para el propio jugador, el orden del mazo y premios sigue oculto
                zones_to_mask = {"deck", "library", "prizes"}
            else:
                zones_to_mask = hidden_zones

            zones = pdata.get("zones")
            if isinstance(zones, dict):
                for zname, zval in zones.items():
                    if zname not in zones_to_mask:
                        continue
                    if isinstance(zval, dict) and isinstance(zval.get("cards"), list):
                        count = len(zval["cards"])
                        zval["cards"] = [{"hidden": True} for _ in range(count)]
                    elif isinstance(zval, list):
                        count = len(zval)
                        zones[zname] = [{"hidden": True} for _ in range(count)]

    return safe_state