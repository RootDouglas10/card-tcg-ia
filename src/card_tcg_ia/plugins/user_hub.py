import json
from pathlib import Path
from typing import Any

from card_tcg_ia.plugins.ygo_catalog import YGOCatalogClient


class PlayerHubService:
    """Hub unificado de jugador: colección/mazos móviles, catálogo YGO, estadísticas y torneos."""

    def __init__(
        self,
        hub_dir: str | Path = ".cache/ygo/hub",
        catalog: YGOCatalogClient | None = None,
    ) -> None:
        self.hub_dir = Path(hub_dir)
        self.hub_dir.mkdir(parents=True, exist_ok=True)
        self.profile_file = self.hub_dir / "player_profile.json"
        self.tournaments_file = self.hub_dir / "tournaments.json"
        self.catalog = catalog or YGOCatalogClient()
        self.data = self._load_profile()
        self.tournaments = self._load_tournaments()

    def _default_profile(self) -> dict[str, Any]:
        return {
            "player_id": "duelist_1",
            "username": "Duelista",
            "region": "Nacional",
            "favorite_platform": "Master Duel / Móvil",
            "collection": {},
            "decks": {},
            "match_history": [],
        }

    def _load_profile(self) -> dict[str, Any]:
        if self.profile_file.exists():
            try:
                loaded = json.loads(self.profile_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    base = self._default_profile()
                    base.update(loaded)
                    return base
            except Exception:
                pass
        profile = self._default_profile()
        self._save_profile(profile)
        return profile

    def _save_profile(self, profile: dict[str, Any] | None = None) -> None:
        target = profile if profile is not None else self.data
        self.profile_file.write_text(json.dumps(target, indent=2, ensure_ascii=False), encoding="utf-8")

    def _load_tournaments(self) -> list[dict[str, Any]]:
        if self.tournaments_file.exists():
            try:
                loaded = json.loads(self.tournaments_file.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    return loaded
            except Exception:
                pass
        sample = [
            {
                "tournament_id": "nat-open-2026",
                "name": "Campeonato Nacional Clasificatorio",
                "scope": "nacional",
                "format": "TCG / Master Duel",
                "status": "en_curso",
                "rounds": [
                    {
                        "round_number": 1,
                        "table": 12,
                        "opponent": "Kaito_MD",
                        "result": "W",
                        "score": "2-1",
                    }
                ],
                "standings": [
                    {"rank": 1, "player": "Duelista", "points": 3, "record": "1-0-0"},
                    {"rank": 2, "player": "Kaito_MD", "points": 0, "record": "0-1-0"},
                ],
            },
            {
                "tournament_id": "intl-wcq-2026",
                "name": "Copa Internacional Regional & Clasificatorias",
                "scope": "internacional",
                "format": "TCG / Master Duel",
                "status": "programado",
                "rounds": [],
                "standings": [],
            },
        ]
        self._save_tournaments(sample)
        return sample

    def _save_tournaments(self, tournaments: list[dict[str, Any]] | None = None) -> None:
        target = tournaments if tournaments is not None else self.tournaments
        self.tournaments_file.write_text(
            json.dumps(target, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def update_profile(
        self,
        username: str | None = None,
        region: str | None = None,
        favorite_platform: str | None = None,
    ) -> dict[str, Any]:
        if username:
            self.data["username"] = username.strip()
        if region:
            self.data["region"] = region.strip()
        if favorite_platform:
            self.data["favorite_platform"] = favorite_platform.strip()
        self._save_profile()
        return self.data

    def add_to_collection(self, card_name: str, qty: int = 1, source: str = "mobile_import") -> dict[str, Any]:
        key = card_name.strip()
        if not key or qty <= 0:
            return self.data["collection"]
        current = self.data["collection"].get(key) or {"name": key, "qty": 0, "sources": []}
        current["qty"] = int(current.get("qty", 0)) + int(qty)
        if source not in current["sources"]:
            current["sources"].append(source)
        self.data["collection"][key] = current
        self._save_profile()
        return self.data["collection"]

    def import_decklist_text(
        self,
        deck_name: str,
        raw_text: str,
        source: str = "mobile_export",
        add_missing_to_collection: bool = True,
    ) -> dict[str, Any]:
        """Importa una lista de mazo (ej. '3x Dark Magician' o 'Blue-Eyes White Dragon')."""
        entries: list[dict[str, Any]] = []
        for raw_line in raw_text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue
            qty = 1
            card_name = line
            parts = line.split(maxsplit=1)
            if len(parts) == 2 and parts[0].lower().endswith("x") and parts[0][:-1].isdigit():
                qty = max(1, int(parts[0][:-1]))
                card_name = parts[1].strip()
            elif len(parts) == 2 and parts[0].isdigit():
                qty = max(1, int(parts[0]))
                card_name = parts[1].strip()

            entries.append({"name": card_name, "qty": qty})
            if add_missing_to_collection:
                self.add_to_collection(card_name=card_name, qty=qty, source=source)

        deck_obj = {
            "name": deck_name.strip() or "Mazo Importado",
            "source": source,
            "cards": entries,
            "total_cards": sum(e["qty"] for e in entries),
        }
        self.data["decks"][deck_obj["name"]] = deck_obj
        self._save_profile()
        return deck_obj

    def record_match(self, opponent: str, won: bool, tournament_id: str | None = None, notes: str = "") -> dict[str, Any]:
        entry = {
            "opponent": opponent,
            "result": "W" if won else "L",
            "tournament_id": tournament_id,
            "notes": notes,
        }
        self.data["match_history"].append(entry)
        self._save_profile()
        return entry

    def add_tournament_round(
        self,
        tournament_id: str,
        round_number: int,
        opponent: str,
        result: str,
        score: str = "",
        table: int | None = None,
    ) -> dict[str, Any] | None:
        res_upper = result.upper()
        if res_upper not in ("W", "L", "D"):
            return None

        for t in self.tournaments:
            if t.get("tournament_id") == tournament_id:
                rounds = t.setdefault("rounds", [])
                rounds.append(
                    {
                        "round_number": int(round_number),
                        "table": table,
                        "opponent": opponent,
                        "result": res_upper,
                        "score": score,
                    }
                )
                self._recompute_standings(t, self.data.get("username", "Duelista"))
                self._save_tournaments()
                return t
        return None

    def _recompute_standings(self, tournament: dict[str, Any], main_player: str) -> None:
        stats: dict[str, dict[str, int]] = {
            main_player: {"points": 0, "w": 0, "l": 0, "d": 0}
        }
        for r in tournament.get("rounds", []):
            opp = r.get("opponent") or "Rival"
            stats.setdefault(opp, {"points": 0, "w": 0, "l": 0, "d": 0})
            res = r.get("result")
            if res == "W":
                stats[main_player]["points"] += 3
                stats[main_player]["w"] += 1
                stats[opp]["l"] += 1
            elif res == "L":
                stats[opp]["points"] += 3
                stats[opp]["w"] += 1
                stats[main_player]["l"] += 1
            elif res == "D":
                stats[main_player]["points"] += 1
                stats[main_player]["d"] += 1
                stats[opp]["points"] += 1
                stats[opp]["d"] += 1

        ordered = sorted(
            stats.items(),
            key=lambda item: (-item[1]["points"], -item[1]["w"], item[0]),
        )
        tournament["standings"] = [
            {
                "rank": idx,
                "player": name,
                "points": st["points"],
                "record": f"{st['w']}-{st['l']}-{st['d']}",
            }
            for idx, (name, st) in enumerate(ordered, start=1)
        ]

    def get_player_stats(self) -> dict[str, Any]:
        history = self.data.get("match_history", [])
        total = len(history)
        wins = sum(1 for m in history if m.get("result") == "W")
        losses = sum(1 for m in history if m.get("result") == "L")
        winrate = round((wins / total) * 100, 1) if total > 0 else 0.0
        unique_collection_cards = len(self.data.get("collection", {}))
        total_collection_copies = sum(
            int(v.get("qty", 0)) for v in self.data.get("collection", {}).values()
        )
        return {
            "username": self.data.get("username"),
            "region": self.data.get("region"),
            "favorite_platform": self.data.get("favorite_platform"),
            "total_matches": total,
            "wins": wins,
            "losses": losses,
            "winrate_pct": winrate,
            "decks_count": len(self.data.get("decks", {})),
            "unique_collection_cards": unique_collection_cards,
            "total_collection_copies": total_collection_copies,
        }

    def enrich_deck(self, deck_name: str, download_art: bool = False) -> list[dict[str, Any]]:
        """Cruza las cartas del mazo con YGOPRODeck para obtener stats, sets e imagen."""
        deck = self.data.get("decks", {}).get(deck_name)
        if not deck:
            return []
        enriched: list[dict[str, Any]] = []
        for entry in deck.get("cards", []):
            cname = entry.get("name", "")
            matches = self.catalog.search_cards(name=cname)
            if not matches:
                matches = self.catalog.search_cards(fname=cname)
            raw_card = matches[0] if matches else None
            img_path = None
            if raw_card and download_art:
                saved = self.catalog.download_card_image(raw_card)
                img_path = str(saved) if saved else None
            enriched.append(
                {
                    "name": cname,
                    "qty": entry.get("qty", 1),
                    "found_in_catalog": raw_card is not None,
                    "type": raw_card.get("type") if raw_card else "Desconocido",
                    "atk": raw_card.get("atk") if raw_card else None,
                    "def": raw_card.get("def") if raw_card else None,
                    "level": raw_card.get("level") if raw_card else None,
                    "image_url": (raw_card.get("card_images") or [{}])[0].get("image_url") if raw_card else None,
                    "local_image": img_path,
                }
            )
        return enriched

    def build_unified_overview(self, sync_db: bool = True) -> dict[str, Any]:
        """Devuelve en una sola estructura perfil, estadísticas, mazos, catálogo y torneos."""
        db_status = self.catalog.sync_if_updated() if sync_db else {"updated": False}
        return {
            "db_status": db_status,
            "player_stats": self.get_player_stats(),
            "decks": list(self.data.get("decks", {}).values()),
            "collection_sample": list(self.data.get("collection", {}).values())[:10],
            "tournaments": self.tournaments,
        }
