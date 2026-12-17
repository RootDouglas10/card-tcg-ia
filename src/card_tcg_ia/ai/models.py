from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AIProviderKind(str, Enum):
    """Proveedores de modelos LLM soportados por API REST."""

    HEURISTIC_LOCAL = "heuristic_local"  # Fallback determinista offline ($0, 0 tokens)
    GEMINI = "gemini"                    # Google Gemini API (Free tier disponible)
    GROQ = "groq"                        # Groq Cloud API (Free tier baja latencia)
    OPENAI = "openai"                    # OpenAI / ChatGPT API
    ANTHROPIC = "anthropic"              # Anthropic / Claude API
    DEEPSEEK = "deepseek"                # DeepSeek API (OpenAI-compatible)
    XAI = "xai"                          # xAI / Grok API (OpenAI-compatible)
    MISTRAL = "mistral"                  # Mistral AI API (OpenAI-compatible)
    OLLAMA = "ollama"                    # Modelos locales auto-hospedados (Llama, Qwen, etc.)


class AgentConnectorKind(str, Enum):
    """Conectores hacia Agentes externos por API REST o protocolo MCP."""

    NONE = "none"                        # Sin agente externo adicional
    PERPLEXITY = "perplexity"            # Investigación de metajuego, banlists y torneos en vivo
    DEVIN = "devin"                      # Devin AI Sessions API (auditoría asíncrona / simulaciones)
    CLAUDE_CODE_MCP = "claude_code_mcp"  # Puente Model Context Protocol para Claude Code CLI
    CLAUDE_COWORK_MCP = "claude_cowork"  # Puente Model Context Protocol para Claude Cowork Desktop
    OPENAI_RESPONSES = "openai_agent"    # OpenAI Responses / Agents con herramientas


class AssistantMode(str, Enum):
    """Modos de operación del copiloto durante el duelo o torneo."""

    TACTICAL_HINT = "tactical_hint"          # Recomendación de jugada en el turno actual
    OPPONENT_READ = "opponent_read"          # Lectura de patrones, amenazas y posibles trampas del rival
    POST_MATCH_COACH = "post_match_coach"    # Resumen de aprendizaje al terminar una partida
    TOURNAMENT_PREP = "tournament_prep"      # Estrategia entre rondas, matchups y ajustes de mazo
    META_RESEARCH = "meta_research"          # Consulta externa de metajuego / sinergias


class OrbVisualState(str, Enum):
    """
    Estados visuales para el icono 3D animado (esfera estilo Siri) en el Frontend.
    Permite sincronizar rotación, color, partículas y pulso con el cerebro del asistente.
    """

    IDLE = "idle"                                          # Rotación suave en reposo
    THINKING = "thinking"                                  # Giro acelerado mientras procesa el estado
    TACTICAL_SUGGESTION = "tactical_suggestion"            # Pulso cian/azul con jugada recomendada lista
    DANGER_ALERT = "danger_alert"                          # Pulso ámbar/rojo ante riesgo de letal o trampa rival
    OPPONENT_PATTERN_DETECTED = "opponent_pattern_detected"# Destello violeta al detectar hábito del rival
    VICTORY_ANALYSIS = "victory_analysis"                  # Expansión dorada al cerrar análisis de duelo/torneo


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TokenBudgetProfile(BaseModel):
    """
    Parámetros mínimos y recomendables de tokens, contexto y frecuencia
    calculados según el modo de asistencia para proteger cuotas gratuitas o de pago.
    """

    mode: AssistantMode
    min_input_tokens: int = Field(ge=64, description="Mínimo viable de entrada para contexto útil")
    recommended_input_tokens: int = Field(ge=128, description="Entrada óptima con memoria jugador/rival")
    min_output_tokens: int = Field(ge=64, description="Salida mínima para JSON estructurado válido")
    recommended_output_tokens: int = Field(ge=128, description="Salida óptima con explicación táctica")
    hard_max_output_tokens: int = Field(ge=128, description="Tope estricto enviado al parámetro max_tokens")
    recommended_temperature: float = Field(ge=0.0, le=1.5, default=0.25)
    cooldown_seconds: int = Field(ge=0, default=3, description="Segundos mínimos entre llamadas idénticas")
    max_recent_events: int = Field(ge=3, default=12, description="Eventos recientes del duelo incluidos")


DEFAULT_TOKEN_BUDGETS: dict[AssistantMode, TokenBudgetProfile] = {
    AssistantMode.TACTICAL_HINT: TokenBudgetProfile(
        mode=AssistantMode.TACTICAL_HINT,
        min_input_tokens=280,
        recommended_input_tokens=600,
        min_output_tokens=140,
        recommended_output_tokens=260,
        hard_max_output_tokens=400,
        recommended_temperature=0.20,
        cooldown_seconds=3,
        max_recent_events=10,
    ),
    AssistantMode.OPPONENT_READ: TokenBudgetProfile(
        mode=AssistantMode.OPPONENT_READ,
        min_input_tokens=320,
        recommended_input_tokens=700,
        min_output_tokens=160,
        recommended_output_tokens=300,
        hard_max_output_tokens=450,
        recommended_temperature=0.30,
        cooldown_seconds=5,
        max_recent_events=15,
    ),
    AssistantMode.POST_MATCH_COACH: TokenBudgetProfile(
        mode=AssistantMode.POST_MATCH_COACH,
        min_input_tokens=450,
        recommended_input_tokens=950,
        min_output_tokens=220,
        recommended_output_tokens=450,
        hard_max_output_tokens=700,
        recommended_temperature=0.35,
        cooldown_seconds=0,
        max_recent_events=25,
    ),
    AssistantMode.TOURNAMENT_PREP: TokenBudgetProfile(
        mode=AssistantMode.TOURNAMENT_PREP,
        min_input_tokens=500,
        recommended_input_tokens=1100,
        min_output_tokens=250,
        recommended_output_tokens=520,
        hard_max_output_tokens=800,
        recommended_temperature=0.30,
        cooldown_seconds=0,
        max_recent_events=20,
    ),
    AssistantMode.META_RESEARCH: TokenBudgetProfile(
        mode=AssistantMode.META_RESEARCH,
        min_input_tokens=250,
        recommended_input_tokens=650,
        min_output_tokens=250,
        recommended_output_tokens=550,
        hard_max_output_tokens=900,
        recommended_temperature=0.20,
        cooldown_seconds=10,
        max_recent_events=8,
    ),
}


def calculate_token_budget(
    mode: AssistantMode = AssistantMode.TACTICAL_HINT,
    expected_turns_per_duel: int = 8,
    rounds_in_tournament: int = 4,
) -> dict[str, Any]:
    """
    Calcula el presupuesto estimado de tokens (mínimo vs recomendable) por llamada,
    por partida completa y por torneo para dimensionar cuotas gratuitas o costos API.
    """
    profile = DEFAULT_TOKEN_BUDGETS[mode]
    min_per_call = profile.min_input_tokens + profile.min_output_tokens
    rec_per_call = profile.recommended_input_tokens + profile.recommended_output_tokens

    post_match = DEFAULT_TOKEN_BUDGETS[AssistantMode.POST_MATCH_COACH]
    post_min = post_match.min_input_tokens + post_match.min_output_tokens
    post_rec = post_match.recommended_input_tokens + post_match.recommended_output_tokens

    duel_min_tokens = (min_per_call * max(1, expected_turns_per_duel)) + post_min
    duel_rec_tokens = (rec_per_call * max(1, expected_turns_per_duel)) + post_rec

    prep_profile = DEFAULT_TOKEN_BUDGETS[AssistantMode.TOURNAMENT_PREP]
    prep_rec = prep_profile.recommended_input_tokens + prep_profile.recommended_output_tokens

    # Torneo típico al mejor de 3 (promedio 2.3 duelos por ronda)
    matches_per_round = 2.3
    tournament_min_tokens = int(rounds_in_tournament * matches_per_round * duel_min_tokens)
    tournament_rec_tokens = int(
        rounds_in_tournament * ((matches_per_round * duel_rec_tokens) + prep_rec)
    )

    return {
        "mode": mode.value,
        "per_call": {
            "minimum_tokens": min_per_call,
            "recommended_tokens": rec_per_call,
            "hard_max_output_tokens": profile.hard_max_output_tokens,
        },
        "per_duel_estimate": {
            "expected_assisted_turns": expected_turns_per_duel,
            "minimum_total_tokens": duel_min_tokens,
            "recommended_total_tokens": duel_rec_tokens,
        },
        "per_tournament_estimate": {
            "rounds": rounds_in_tournament,
            "minimum_total_tokens": tournament_min_tokens,
            "recommended_total_tokens": tournament_rec_tokens,
        },
        "profile": profile.model_dump(),
    }


class PlayerLearningProfile(BaseModel):
    """Memoria persistente de lo que el asistente aprende del propio jugador en un TCG."""

    player_key: str
    tcg_id: str
    playstyle: str = "balanced"
    matches_analyzed: int = 0
    suggestions_offered: int = 0
    suggestions_followed: int = 0
    preferred_archetypes: list[str] = Field(default_factory=list)
    recurring_mistakes: list[str] = Field(default_factory=list)
    tactical_strengths: list[str] = Field(default_factory=list)
    win_rate: float = 0.0
    summary_memo: str = ""

    @property
    def alignment_rate(self) -> float:
        if self.suggestions_offered <= 0:
            return 0.0
        return round((self.suggestions_followed / self.suggestions_offered) * 100.0, 2)

    def to_compact_prompt_line(self) -> str:
        """Ficha ultra-compacta (~60-90 tokens) para inyectar al prompt del LLM."""
        mistakes = ", ".join(self.recurring_mistakes[:3]) or "ninguno detectado aún"
        strengths = ", ".join(self.tactical_strengths[:3]) or "en calibración"
        return (
            f"[Jugador={self.player_key} | Estilo={self.playstyle} | Partidas={self.matches_analyzed} "
            f"| WinRate={self.win_rate:.1f}% | AfinidadIA={self.alignment_rate:.1f}% "
            f"| Fortalezas={strengths} | Cuidar={mistakes}]"
        )


class OpponentScoutingReport(BaseModel):
    """Memoria acumulada sobre un rival o arquetipo enfrentado."""

    player_key: str
    opponent_key: str
    tcg_id: str
    encounters: int = 1
    wins_against: int = 0
    losses_against: int = 0
    detected_archetype: str = "unknown"
    aggression_score: float = Field(default=0.5, ge=0.0, le=1.0)
    observed_patterns: list[str] = Field(default_factory=list)
    key_threat_cards: list[str] = Field(default_factory=list)
    counter_strategy: str = ""

    def to_compact_prompt_line(self) -> str:
        """Ficha de scouting compacta (~60-90 tokens) para alertar al jugador."""
        patterns = ", ".join(self.observed_patterns[:3]) or "sin lecturas previas"
        threats = ", ".join(self.key_threat_cards[:3]) or "desconocidas"
        return (
            f"[Rival={self.opponent_key} | Arquetipo={self.detected_archetype} "
            f"| Historial={self.wins_against}W-{self.losses_against}L | Agresión={self.aggression_score:.2f} "
            f"| Patrones={patterns} | Amenazas={threats}]"
        )


class TournamentRoundInsight(BaseModel):
    """Registro de aprendizaje tras una ronda de torneo."""

    tournament_key: str
    player_key: str
    tcg_id: str
    round_number: int = 1
    deck_archetype: str = "custom"
    opponent_archetype: str = "unknown"
    result: str = "pending"
    mvp_cards: list[str] = Field(default_factory=list)
    underperforming_cards: list[str] = Field(default_factory=list)
    sideboard_recommendations: list[str] = Field(default_factory=list)
    coach_notes: str = ""


class TokenUsageMetrics(BaseModel):
    """Métricas de consumo de tokens, costo estimado y latencia por invocación."""

    provider_id: AIProviderKind = AIProviderKind.HEURISTIC_LOCAL
    model_id: str = "heuristic-v1"
    agent_connector: AgentConnectorKind = AgentConnectorKind.NONE
    interaction_mode: AssistantMode = AssistantMode.TACTICAL_HINT
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: float = 0.0
    fallback_triggered: bool = False
    fallback_reason: str | None = None
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TacticalMoveOption(BaseModel):
    """Jugada accionable validada o enriquecida por el asistente."""

    action_type: str
    card_id: str | None = None
    card_name: str | None = None
    rationale: str
    expected_impact: str = ""


class AssistantAdviceResponse(BaseModel):
    """
    Contrato unificado de respuesta del Asistente IA hacia la CLI y el futuro Frontend Web.
    """

    game_id: str
    tcg_id: str
    mode: AssistantMode = AssistantMode.TACTICAL_HINT
    orb_state: OrbVisualState = OrbVisualState.TACTICAL_SUGGESTION
    headline: str
    recommended_move: TacticalMoveOption
    alternative_moves: list[TacticalMoveOption] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    opponent_read: str = ""
    learning_note: str = ""
    win_probability_estimate: float = Field(default=0.50, ge=0.0, le=1.0)
    narration_line: str = ""
    telemetry: TokenUsageMetrics = Field(default_factory=TokenUsageMetrics)