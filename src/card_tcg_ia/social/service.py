from __future__ import annotations

from datetime import UTC, datetime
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

    def __init__(self) -> None:
        self._avatars: dict[str, str] = {}
        self._explicit_favorites: dict[str, GlobalFavoriteOrMostUsedCard] = {}
        self._decks: dict[str, list[DeckOverviewItem]] = {}
        self._expansions: dict[str, list[ExpansionSummaryItem]] = {}
        self._friends: dict[str, set[str]] = {}
        self._friend_invites: dict[str, dict] = {}
        self._duel_invites: dict[str, dict] = {}
        self._chat_messages: list[ChatMessageItem] = []
        self._notifications: dict[str, list[NotificationItem]] = {}

    def get_avatar(self, user_id: str) -> str:
        return self._avatars.get(user_id, DEFAULT_AVATAR_URL)

    def set_avatar(self, user_id: str, avatar_url: str) -> str:
        cleaned = avatar_url.strip()
        self._avatars[user_id] = cleaned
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
        return fav

    def ensure_starter_collections(self, user_id: str, preferred_tcgs: list[str]) -> None:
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
        if user_id not in self._expansions:
            self._expansions[user_id] = list(_DEFAULT_EXPANSIONS)

    def resolve_global_favorite_or_most_used(
        self,
        user_id: str,
        store_card_stats: dict[tuple[str, str, str], dict],
    ) -> GlobalFavoriteOrMostUsedCard | None:
        """Devuelve la carta favorita explícita o la más usada por el jugador sin importar el TCG."""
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
            for uid, u in users_by_id.items():
                if uid == requester_id:
                    continue
                alias = str(u.get("alias", ""))
                full_name = f"{u.get('first_name', '')} {u.get('last_name', '')}".strip()
                nat = str(u.get("nationality", ""))
                if _matches(alias) or _matches(full_name) or _matches(nat):
                    items.append(
                        UniversalSearchResultItem(
                            category="player",
                            item_id=uid,
                            title=alias or full_name,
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
            for d in self._decks.get(requester_id, []):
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
        return notif

    def list_notifications(self, user_id: str) -> tuple[int, list[NotificationItem]]:
        items = self._notifications.get(user_id, [])
        unread = sum(1 for n in items if not n.read)
        return unread, items

    def mark_notification_read(self, user_id: str, notification_id: str) -> bool:
        for n in self._notifications.get(user_id, []):
            if n.notification_id == notification_id:
                n.read = True
                return True
        return False

    def mark_all_notifications_read(self, user_id: str) -> int:
        updated = 0
        for n in self._notifications.get(user_id, []):
            if not n.read:
                n.read = True
                updated += 1
        return updated

    def send_friend_request(self, sender_id: str, target_user_id: str, sender_alias: str) -> dict:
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
        return inv

    def send_duel_invite(self, sender_id: str, target_user_id: str, tcg_id: str, sender_alias: str) -> dict:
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
        return msg

    def list_chat_with_friend(self, user_a: str, user_b: str) -> list[ChatMessageItem]:
        return [
            m
            for m in self._chat_messages
            if (m.sender_user_id == user_a and m.recipient_user_id == user_b)
            or (m.sender_user_id == user_b and m.recipient_user_id == user_a)
        ]