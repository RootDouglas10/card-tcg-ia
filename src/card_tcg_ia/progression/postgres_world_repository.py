from __future__ import annotations

import json
import os
from typing import Any

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None  # type: ignore[assignment]


class PostgresWorldRepository:
    """Persiste liquidaciones idempotentes y corridas de catálogo en PostgreSQL 17."""

    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn or os.getenv("DATABASE_URL") or os.getenv("POSTGRES_DSN")

    @property
    def enabled(self) -> bool:
        return bool(self._dsn and psycopg is not None)

    def get_settlement(self, settlement_key: str) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        with psycopg.connect(self._dsn) as conn:  # type: ignore[arg-type]
            row = conn.execute(
                "SELECT payload_json FROM tcg_world_settlements WHERE settlement_key = %s",
                (settlement_key,),
            ).fetchone()
        if not row:
            return None
        payload = row[0]
        return payload if isinstance(payload, dict) else json.loads(payload)

    def save_settlement_if_absent(
        self,
        *,
        settlement_key: str,
        user_id: str,
        tcg_id: str,
        room_id: str,
        outcome: str,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any], bool]:
        if not self.enabled:
            return payload, False
        serialized = json.dumps(payload, ensure_ascii=False)
        with psycopg.connect(self._dsn) as conn:  # type: ignore[arg-type]
            with conn.transaction():
                inserted = conn.execute(
                    """
                    INSERT INTO tcg_world_settlements (
                        settlement_key, user_id, tcg_id, room_id, outcome, payload_json
                    )
                    VALUES (%s, %s::uuid, %s, %s, %s, %s::jsonb)
                    ON CONFLICT (settlement_key) DO NOTHING
                    RETURNING payload_json
                    """,
                    (settlement_key, user_id, tcg_id, room_id, outcome, serialized),
                ).fetchone()
                if inserted:
                    data = inserted[0] if isinstance(inserted[0], dict) else json.loads(inserted[0])
                    return data, False
                existing = conn.execute(
                    "SELECT payload_json FROM tcg_world_settlements WHERE settlement_key = %s",
                    (settlement_key,),
                ).fetchone()
                data = existing[0] if isinstance(existing[0], dict) else json.loads(existing[0])
                return data, True

    def record_sync_run(self, run_record: dict[str, Any]) -> None:
        if not self.enabled:
            return
        with psycopg.connect(self._dsn) as conn:  # type: ignore[arg-type]
            with conn.transaction():
                conn.execute(
                    """
                    INSERT INTO catalog_sync_runs (
                        tcg_id, source_name, source_version, sets_upserted,
                        cards_upserted, legality_upserted, unchanged_skipped, status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        run_record["tcg_id"],
                        run_record["source_name"],
                        run_record["source_version"],
                        run_record["sets_upserted"],
                        run_record["cards_upserted"],
                        run_record["legality_upserted"],
                        run_record["unchanged_skipped"],
                        "completed",
                    ),
                )