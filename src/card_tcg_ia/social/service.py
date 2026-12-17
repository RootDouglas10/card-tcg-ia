from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from card_tcg_ia.social.models import (
    ChatMessageItem,
    DeckOverviewItem,
    ExpansionSummaryItem,
    ExtendedDashboardMetrics,
    GlobalFavoriteOrMostUsedCard,
    InviteStatus,
    NotificationItem,
    SearchScope,
    UniversalSearchResponse,
    UniversalSearchResultItem,
)

DEFAULT_AVATAR_URL = "/static/avatars/default-duelist.svg"

_DEFAULT_CATALOG_CARDS: list[dict[str, str]] = [
    {"id": "dm-dark-magician", "title": "Dark Magician", "subtitle": "Spellcaster · ATK 2500 / DEF 2100", "tcg": "duel_monsters"},
    {"id": "dm-blue-eyes", "title": "Blue-Eyes White Dragon", "subtitle": "Dragon · ATK 3000 / DEF 2500", "tcg": "duel_monsters"},
    {"id": "pk-charizard-ex", "title": "Charizard ex", "subtitle": "Fire · Stage 2 · HP 330", "tcg": "pokemon"},
    {"id": "pk-pikachu-ex", "title": "Pikachu ex", "subtitle": "Lightning · Basic · HP 200", "tcg": "pokemon"},
    {"id": "mtg-lightning-bolt", "title": "Lightning Bolt", "subtitle": "Instant · 3 Damage", "tcg": "magic"},
    {"id": "mtg-counterspell", "title": "Counterspell", "subtitle": "Instant · Counter target spell", "tcg": "magic"},
]

_DEFAULT_EXPANSIONS: list[ExpansionSummaryItem] = [
    ExpansionSummaryItem(expansion_code="LOB", name="Legend of Blue Eyes White Dragon", tcg_id="duel_monsters", release_year=2002, owned_or_seen_cards=12),
    ExpansionSummaryItem(expansion_code="SV04", name="Paradox Rift", tcg_id="pokemon", release_year=2023, owned_or_seen_cards=9),
    ExpansionSummaryItem(expansion_code="MH3", name="Modern Horizons 3", tcg_id="magic", release_year=2024, owned_or_seen_cards=15),
]


class SocialPlatformService:
    """Gestiona avatares, mazos, expansiones, carta favorita global, buscador universal, amigos/duelos, chat y campana."""

    def __init__(self, state_file_path: str | Path | None = None) -> None:
        self._state_path = Path(state_file_path) if state_file_path else None
        self._avatars: dict[str, str] = {}
        self._explicit_favorites: dict[str, GlobalFavoriteOrMostUsedCard] = {}
        self._decks: dict[str, list[DeckOverviewItem]] = {}
        self._expansions: dict[str, list[ExpansionSummaryItem]] = {}
        self._friends: dict[str, set[str]] = {}
        self._friend_invites: dict[str, dict] = {}
        self._duel_invites: dict[str, dict] = {}
        self._chat_messages: list[ChatMessageItem] = []
        self._notifications: dict[str, list[NotificationItem]] = {}
        if self._state_path and self._state_path.exists():
            self._load_state()

    def _save_state(self) -> None:
        if not self._state_path:
            return
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "avatars": self._avatars,
            "explicit_favorites": {k: v.model_dump(mode="json") for k, v in self._explicit_favorites.items()},
            "decks": {k: [d.model_dump(mode="json") for d in v] for k, v in self._decks.items()},
            "expansions": {k: [e.model_dump(mode="json") for e in v] for k, v in self._expansions.items()},
            "friends": {k: sorted(v) for k, v in self._friends.items()},
            "friend_invites": self._friend_invites,
            "duel_invites": self._duel_invites,
            "chat_messages": [m.model_dump(mode="json") for m in self._chat_messages],
            "notifications": {
                k: [n.model_dump(mode="json") for n in v] for k, v in self._notifications.items()
            },
        }
        self._state_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def _load_state(self) -> None:
        if not self._state_path or not self._state_path.exists():
            return
        raw = json.loads(self._state_path.read_text(encoding="utf-8"))
        self._avatars = dict(raw.get("avatars", {}))
        self._explicit_favorites = {
            k: GlobalFavoriteOrMostUsedCard.model_validate(v)
            for k, v in raw.get("explicit_favorites", {}).items()
        }
        self._decks = {
            k: [DeckOverviewItem.model_validate(item) for item in v]
            for k, v in raw.get("decks", {}).items()
        }
        self._expansions = {
            k: [ExpansionSummaryItem.model_validate(item) for item in v]
            for k, v in raw.get("expansions", {}).items()
        }
        self._friends = {k: set(v) for k, v in raw.get("friends", {}).items()}
        self._friend_invites = dict(raw.get("friend_invites", {}))
        self._duel_invites = dict(raw.get("duel_invites", {}))
        self._chat_messages = [ChatMessageItem.model_validate(m) for m in raw.get("chat_messages", [])]
        self._notifications = {
            k: [NotificationItem.model_validate(n) for n in v]
            for k, v in raw.get("notifications", {}).items()
        }

    def get_avatar(self, user_id: str) -> str:
        return self._avatars.get(user_id, DEFAULT_AVATAR_URL)

    def set_avatar(self, user_id: str, avatar_url: str) -> str:
        cleaned = avatar_url.strip()
        self._avatars[user_id] = cleaned
        self._save_state()
        return cleaned

    def set_explicit_favorite_card(
        self, user_id: str, card_id: str, card_name: str, tcg_id: str
    ) -> GlobalFavoriteOrMostUsedCard:
        fav = GlobalFavoriteOrMostUsedCard(
            card_id=card_id,
            card_name=card_name,
            tcg_id=tcg_id.lower(),
            is_explicit_favorite=True,
        )
        self._explicit_favorites[user_id] = fav
        self._save_state()
        return fav

    def ensure_starter_collections(self, user_id: str, preferred_tcgs: list[str]) -> None:
        changed = False
        if user_id not in self._decks:
            tcgs = preferred_tcgs or ["duel_monsters"]
            self._decks[user_id] = [
                DeckOverviewItem(
                    deck_id=f"deck-{idx+1}",
                    name=f"Mazo Inicial {tcg.replace('_', ' ').title()}",
                    tcg_id=tcg,
                    card_count=40 if tcg == "duel_monsters" else 60,
                    expansion_codes=[e.expansion_code for e in _DEFAULT_EXPANSIONS if e.tcg_id == tcg],
                )
                for idx, tcg in enumerate(tcgs)
            ]
            changed = True
        if user_id not in self._expansions:
            self._expansions[user_id] = list(_DEFAULT_EXPANSIONS)
            changed = True
        if changed:
            self._save_state()

    def resolve_global_favorite_or_most_used(
        self,
        user_id: str,
        store_card_stats: dict[tuple[str, str, str], dict],
    ) -> GlobalFavoriteOrMostUsedCard | None:
        user_entries = [
            val for (uid, _tcg, _cid), val in store_card_stats.items() if uid == user_id
        ]
        explicit = self._explicit_favorites.get(user_id)
        if explicit is not None:
            matched = next(
                (e for e in user_entries if e.get("card_id") == explicit.card_id),
                None,
            )
            if matched:
                explicit.times_in_deck = int(matched.get("times_in_deck", 0))
                explicit.times_played = int(matched.get("times_played", 0))
            return explicit

        if not user_entries:
            return None

        best = max(
            user_entries,
            key=lambda item: (
                int(item.get("times_played", 0)),
                int(item.get("times_in_deck", 0)),
            ),
        )
        return GlobalFavoriteOrMostUsedCard(
            card_id=str(best.get("card_id", "")),
            card_name=str(best.get("card_name", "")),
            tcg_id=str(best.get("tcg_id", "generic")),
            times_in_deck=int(best.get("times_in_deck", 0)),
            times_played=int(best.get("times_played", 0)),
            is_explicit_favorite=False,
        )

    def build_extended_dashboard(
        self,
        *,
        user_id: str,
        preferred_tcgs: list[str],
        wins: int,
        losses: int,
        draws: int,
        store_card_stats: dict[tuple[str, str, str], dict],
    ) -> ExtendedDashboardMetrics:
        self.ensure_starter_collections(user_id, preferred_tcgs)
        decks = self._decks.get(user_id, [])
        expansions = self._expansions.get(user_id, [])
        fav_card = self.resolve_global_favorite_or_most_used(user_id, store_card_stats)
        return ExtendedDashboardMetrics(
            avatar_url=self.get_avatar(user_id),
            wins=wins,
            losses=losses,
            draws=draws,
            decks_count=len(decks),
            expansions_count=len(expansions),
            decks=decks,
            expansions=expansions,
            favorite_or_most_used_card=fav_card,
        )

    def universal_search(
        self,
        *,
        requester_id: str,
        query: str,
        scope: SearchScope,
        users_by_id: dict[str, dict],
    ) -> UniversalSearchResponse:
        q = query.strip().lower()
        friend_ids = self._friends.get(requester_id, set())
        items: list[UniversalSearchResultItem] = []

        def _matches(text: str) -> bool:
            return not q or q in text.lower()

        if scope in ("all", "players"):
            seen_player_ids: set[str] = set()
            for key, u in users_by_id.items():
                if isinstance(u, dict):
                    uid = str(u.get("user_id") or u.get("id") or key)
                    alias = str(u.get("alias") or u.get("username") or "")
                    first_name = str(u.get("first_name") or "")
                    last_name = str(u.get("last_name") or "")
                    nat = str(u.get("nationality") or "")
                else:
                    uid = str(
                        getattr(u, "user_id", None)
                        or getattr(u, "id", None)
                        or key
                    )
                    alias = str(
                        getattr(u, "alias", None)
                        or getattr(u, "username", None)
                        or ""
                    )
                    first_name = str(getattr(u, "first_name", None) or "")
                    last_name = str(getattr(u, "last_name", None) or "")
                    nat = str(getattr(u, "nationality", None) or "")

                if uid == str(requester_id) or uid in seen_player_ids:
                    continue
                seen_player_ids.add(uid)

                full_name = f"{first_name} {last_name}".strip()
                display_title = alias or full_name or uid
                if (
                    _matches(uid)
                    or _matches(alias)
                    or _matches(full_name)
                    or _matches(nat)
                ):
                    items.append(
                        UniversalSearchResultItem(
                            category="player",
                            item_id=uid,
                            title=display_title,
                            subtitle=f"{full_name} · {nat}".strip(" ·"),
                            is_friend=uid in friend_ids,
                        )
                    )

        if scope in ("all", "cards"):
            for c in _DEFAULT_CATALOG_CARDS:
                if _matches(c["title"]) or _matches(c["subtitle"]) or _matches(c["tcg"]):
                    items.append(
                        UniversalSearchResultItem(
                            category="card",
                            item_id=c["id"],
                            title=c["title"],
                            subtitle=c["subtitle"],
                            tcg_id=c["tcg"],
                        )
                    )

        if scope in ("all", "expansions"):
            for exp in _DEFAULT_EXPANSIONS:
                if _matches(exp.name) or _matches(exp.expansion_code) or _matches(exp.tcg_id):
                    items.append(
                        UniversalSearchResultItem(
                            category="expansion",
                            item_id=exp.expansion_code,
                            title=exp.name,
                            subtitle=f"{exp.expansion_code} · {exp.release_year}",
                            tcg_id=exp.tcg_id,
                        )
                    )

        if scope in ("all", "decks"):
            user_decks = self._decks.get(requester_id)
            if user_decks is None:
                user_decks = [
                    DeckOverviewItem(
                        deck_id="deck-1",
                        name="Mazo Inicial Duel Monsters",
                        tcg_id="duel_monsters",
                        card_count=40,
                        expansion_codes=["LOB"],
                    )
                ]
            for d in user_decks:
                if _matches(d.name) or _matches(d.tcg_id):
                    items.append(
                        UniversalSearchResultItem(
                            category="deck",
                            item_id=d.deck_id,
                            title=d.name,
                            subtitle=f"{d.card_count} cartas",
                            tcg_id=d.tcg_id,
                        )
                    )

        return UniversalSearchResponse(query=query, scope=scope, total=len(items), results=items)

    def push_notification(
        self,
        *,
        recipient_user_id: str,
        kind: Literal["friend_request", "duel_invite", "invite_declined", "chat_message", "system"],
        title: str,
        message: str,
        reference_id: str | None = None,
    ) -> NotificationItem:
        notif = NotificationItem(
            notification_id=str(uuid4()),
            recipient_user_id=recipient_user_id,
            kind=kind,
            title=title,
            message=message,
            read=False,
            created_at=datetime.now(UTC),
            reference_id=reference_id,
        )
        self._notifications.setdefault(recipient_user_id, []).insert(0, notif)
        self._save_state()
        return notif

    def list_notifications(self, user_id: str) -> tuple[int, list[NotificationItem]]:
        items = self._notifications.get(user_id, [])
        unread = sum(1 for n in items if not n.read)
        return unread, items

    def mark_notification_read(self, user_id: str, notification_id: str) -> bool:
        for n in self._notifications.get(user_id, []):
            if n.notification_id == notification_id:
                n.read = True
                self._save_state()
                return True
        return False

    def mark_all_notifications_read(self, user_id: str) -> int:
        updated = 0
        for n in self._notifications.get(user_id, []):
            if not n.read:
                n.read = True
                updated += 1
        if updated:
            self._save_state()
        return updated

    def send_friend_request(
        self,
        sender_id: str,
        target_user_id: str,
        sender_alias: str,
        users_by_id: dict[str, dict] | None = None,
    ) -> dict:
        if sender_id == target_user_id:
            raise ValueError("No puedes enviarte una solicitud de amistad a ti mismo.")
        if self.are_friends(sender_id, target_user_id):
            raise ValueError("Ya son amigos.")
        for existing in self._friend_invites.values():
            if (
                existing["from_user_id"] == sender_id
                and existing["to_user_id"] == target_user_id
                and existing["status"] == "pending"
            ):
                return existing

        invite_id = str(uuid4())
        inv = {
            "invite_id": invite_id,
            "from_user_id": sender_id,
            "to_user_id": target_user_id,
            "status": "pending",
        }
        self._friend_invites[invite_id] = inv
        self.push_notification(
            recipient_user_id=target_user_id,
            kind="friend_request",
            title="Nueva solicitud de amistad",
            message=f"{sender_alias} quiere agregarte como amigo.",
            reference_id=invite_id,
        )
        self._save_state()
        return inv

    def respond_friend_invite(self, invite_id: str, actor_user_id: str, accept: bool, actor_alias: str) -> dict:
        inv = self._friend_invites.get(invite_id)
        if not inv or inv["to_user_id"] != actor_user_id:
            raise ValueError("Invitación de amistad no encontrada.")
        status_val: InviteStatus = "accepted" if accept else "declined"
        inv["status"] = status_val
        if accept:
            self._friends.setdefault(inv["from_user_id"], set()).add(actor_user_id)
            self._friends.setdefault(actor_user_id, set()).add(inv["from_user_id"])
        else:
            self.push_notification(
                recipient_user_id=inv["from_user_id"],
                kind="invite_declined",
                title="Solicitud de amistad rechazada",
                message=f"{actor_alias} rechazó tu solicitud de amistad.",
                reference_id=invite_id,
            )
        self._save_state()
        return inv

    def send_duel_invite(
        self,
        sender_id: str,
        target_user_id: str,
        tcg_id: str,
        sender_alias: str,
        users_by_id: dict[str, dict] | None = None,
    ) -> dict:
        if sender_id == target_user_id:
            raise ValueError("No puedes enviarte una invitación a duelo a ti mismo.")

        invite_id = str(uuid4())
        inv = {
            "invite_id": invite_id,
            "from_user_id": sender_id,
            "to_user_id": target_user_id,
            "tcg_id": tcg_id,
            "status": "pending",
        }
        self._duel_invites[invite_id] = inv
        self.push_notification(
            recipient_user_id=target_user_id,
            kind="duel_invite",
            title="Invitación a duelo",
            message=f"{sender_alias} te invitó a un duelo de {tcg_id}.",
            reference_id=invite_id,
        )
        self._save_state()
        return inv

    def respond_duel_invite(self, invite_id: str, actor_user_id: str, accept: bool, actor_alias: str) -> dict:
        inv = self._duel_invites.get(invite_id)
        if not inv or inv["to_user_id"] != actor_user_id:
            raise ValueError("Invitación a duelo no encontrada.")
        status_val: InviteStatus = "accepted" if accept else "declined"
        inv["status"] = status_val
        if not accept:
            self.push_notification(
                recipient_user_id=inv["from_user_id"],
                kind="invite_declined",
                title="Invitación a duelo rechazada",
                message=f"{actor_alias} rechazó tu invitación a duelo.",
                reference_id=invite_id,
            )
        self._save_state()
        return inv

    def are_friends(self, user_a: str, user_b: str) -> bool:
        return user_b in self._friends.get(user_a, set())

    def send_friend_chat_message(
        self, sender_id: str, sender_alias: str, recipient_id: str, content: str
    ) -> ChatMessageItem:
        if not self.are_friends(sender_id, recipient_id):
            raise PermissionError("Solo puedes chatear en tiempo real con usuarios que sean tus amigos.")
        msg = ChatMessageItem(
            message_id=str(uuid4()),
            sender_user_id=sender_id,
            recipient_user_id=recipient_id,
            content=content.strip(),
            created_at=datetime.now(UTC),
        )
        self._chat_messages.append(msg)
        self.push_notification(
            recipient_user_id=recipient_id,
            kind="chat_message",
            title=f"Mensaje de {sender_alias}",
            message=msg.content[:120],
            reference_id=msg.message_id,
        )
        self._save_state()
        return msg

    def list_chat_with_friend(self, user_a: str, user_b: str) -> list[ChatMessageItem]:
        return [
            m
            for m in self._chat_messages
            if (m.sender_user_id == user_a and m.recipient_user_id == user_b)
            or (m.sender_user_id == user_b and m.recipient_user_id == user_a)
        ]