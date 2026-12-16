CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS players (
    player_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(64) UNIQUE NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    preferred_tcg VARCHAR(32) DEFAULT 'duel_monsters',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS decks (
    deck_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID NOT NULL REFERENCES players(player_id) ON DELETE CASCADE,
    tcg_id VARCHAR(32) NOT NULL CHECK (tcg_id IN ('magic', 'duel_monsters', 'pokemon', 'generic')),
    format_name VARCHAR(32) NOT NULL DEFAULT 'standard',
    name VARCHAR(120) NOT NULL,
    cards_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_valid BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS duel_sessions (
    game_id VARCHAR(64) PRIMARY KEY,
    tcg_id VARCHAR(32) NOT NULL,
    turn INTEGER NOT NULL DEFAULT 1,
    phase VARCHAR(32) NOT NULL,
    active_player_id VARCHAR(32) NOT NULL,
    winner_player_id VARCHAR(32),
    victory_reason VARCHAR(64),
    state_snapshot JSONB NOT NULL,
    narration_log JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tournaments (
    tournament_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(140) NOT NULL,
    tcg_id VARCHAR(32) NOT NULL,
    format_name VARCHAR(32) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'pending',
    standings_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_decks_player_tcg ON decks(player_id, tcg_id);
CREATE INDEX IF NOT EXISTS idx_duel_sessions_tcg ON duel_sessions(tcg_id);