from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from card_tcg_ia.auth.models import (
    AICredentialSummary,
    AuthTokenResponse,
    PlayerDashboardResponse,
    RefreshTokenRequest,
    UpdateEmailRequest,
    UpdatePasswordRequest,
    UpsertAICredentialRequest,
    UserLoginRequest,
    UserPublicProfile,
    UserRegisterRequest,
)
from card_tcg_ia.auth.security import decode_jwt_access_token
from card_tcg_ia.auth.store import AuthError, UserAccountStore
from card_tcg_ia.config import get_settings

from pydantic import BaseModel, Field
from card_tcg_ia.auth.models import TCGRankingSummary

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication, Profile & Player Dashboard"])
_bearer = HTTPBearer(auto_error=False)
ACCOUNT_STORE = UserAccountStore()


def get_account_store() -> UserAccountStore:
    return ACCOUNT_STORE

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    store: UserAccountStore = Depends(get_account_store),
) -> UserPublicProfile:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación Bearer requerida.",
        )
    try:
        payload = decode_jwt_access_token(
            credentials.credentials,
            secret_key=store.settings.jwt_secret_key,
        )
        return store.get_user_by_id(str(payload["sub"]))
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de acceso inválido o expirado.",
        ) from exc


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_account(
    payload: UserRegisterRequest,
    request: Request,
    store: UserAccountStore = Depends(get_account_store),
) -> AuthTokenResponse:
    """Registra una nueva cuenta de jugador, inicializa rankings por TCG y envía correo de bienvenida."""
    try:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent")
        return store.register_user(payload, ip_address=ip, user_agent=ua)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/login", response_model=AuthTokenResponse)
def login_account(
    payload: UserLoginRequest,
    request: Request,
    store: UserAccountStore = Depends(get_account_store),
) -> AuthTokenResponse:
    """Inicia sesión por Correo o Alias con control de intentos fallidos y bloqueo temporal."""
    try:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent")
        return store.login(payload, ip_address=ip, user_agent=ua)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_tokens(
    payload: RefreshTokenRequest,
    request: Request,
    store: UserAccountStore = Depends(get_account_store),
) -> AuthTokenResponse:
    """Rota el Refresh Token activo y emite un nuevo Access Token JWT."""
    try:
        ip = request.client.host if request.client else None
        ua = request.headers.get("user-agent")
        return store.refresh_session(payload.refresh_token, ip_address=ip, user_agent=ua)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/logout")
def logout_account(
    payload: RefreshTokenRequest,
    store: UserAccountStore = Depends(get_account_store),
) -> dict[str, str]:
    """Revoca la sesión asociada al Refresh Token enviado."""
    store.logout_session(payload.refresh_token)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserPublicProfile)
def get_my_profile(current_user: UserPublicProfile = Depends(get_current_user)) -> UserPublicProfile:
    """Devuelve los datos del perfil autenticado (campos de identidad en solo lectura)."""
    return current_user


@router.patch("/me/email", response_model=UserPublicProfile)
def update_my_email(
    payload: UpdateEmailRequest,
    current_user: UserPublicProfile = Depends(get_current_user),
    store: UserAccountStore = Depends(get_account_store),
) -> UserPublicProfile:
    """Único endpoint para actualizar el Correo del perfil (exige contraseña actual y envía alertas SMTP)."""
    try:
        return store.update_email(current_user.user_id, payload)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.patch("/me/password")
def update_my_password(
    payload: UpdatePasswordRequest,
    current_user: UserPublicProfile = Depends(get_current_user),
    store: UserAccountStore = Depends(get_account_store),
) -> dict[str, str]:
    """Actualiza la Contraseña del perfil, revoca sesiones previas y dispara alerta de seguridad por correo."""
    try:
        store.update_password(current_user.user_id, payload)
        return {"status": "password_updated_sessions_revoked"}
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.put("/me/ai-keys", response_model=AICredentialSummary)
def save_my_ai_api_key(
    payload: UpsertAICredentialRequest,
    current_user: UserPublicProfile = Depends(get_current_user),
    store: UserAccountStore = Depends(get_account_store),
) -> AICredentialSummary:
    """Guarda cifrada en bóveda la API Key personal del jugador (BYOK) sin exponerla jamás en texto plano."""
    return store.upsert_ai_credential(current_user.user_id, payload)


@router.get("/me/dashboard", response_model=PlayerDashboardResponse)
def get_my_dashboard(
    current_user: UserPublicProfile = Depends(get_current_user),
    store: UserAccountStore = Depends(get_account_store),
) -> PlayerDashboardResponse:
    """Devuelve estadísticas globales, carta más/menos usada y Ranking Nacional y Mundial por TCG."""
    return store.get_dashboard(current_user.user_id)

class DeckCardEntry(BaseModel):
    card_id: str
    card_name: str


class RecordMatchResultRequest(BaseModel):
    tcg_id: str
    outcome: str = Field(description="win | loss | draw")
    opponent_elo: int = 1200
    deck_cards: list[DeckCardEntry] = Field(default_factory=list)
    played_card_ids: list[str] = Field(default_factory=list)


@router.post("/me/matches", response_model=TCGRankingSummary)
def record_my_competitive_match(
    payload: RecordMatchResultRequest,
    current_user: UserPublicProfile = Depends(get_current_user),
    store: UserAccountStore = Depends(get_account_store),
) -> TCGRankingSummary:
    """Actualiza Elo, victorias/derrotas, Ranking Nacional/Mundial y carta más/menos usada."""
    try:
        return store.record_match_outcome_and_cards(
            user_id=current_user.user_id,
            tcg_id=payload.tcg_id,
            outcome=payload.outcome,
            opponent_elo=payload.opponent_elo,
            deck_cards=[(c.card_id, c.card_name) for c in payload.deck_cards],
            played_card_ids=payload.played_card_ids,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc