# Changelog

## 0.2.0a1 — Multi-TCG World Router & Catalog Sync
- Unificación de mundos (`duel_monsters`, `pokemon`, `magic`) bajo `/api/v1/worlds`.
- Migraciones PostgreSQL 17 (`004` y `005`) para `active_tcg`, catálogos versionados y liquidación idempotente.
- Contexto normativo BYOK por TCG y depuración de artefactos de empaquetado.