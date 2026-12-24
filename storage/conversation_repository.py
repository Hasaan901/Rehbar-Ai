"""Owner-scoped SQLite storage for assistant conversation history."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import uuid

import config
from storage.database import _connection


@dataclass(frozen=True)
class ConversationTurn:
    id: str
    user_id: str
    farm_id: str | None
    role: str
    content: str
    language: str
    kind: str | None
    reason: str | None
    created_at: str


class ConversationRepository:
    def __init__(self, path: str | Path | None = None, *, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise PermissionError("Authenticated owner_id is required for conversation history.")
        self.path = Path(path if path is not None else config.DATABASE_PATH).expanduser()
        self.owner_id = owner_id.strip()

    def append_turn(
        self,
        *,
        role: str,
        content: str,
        language: str,
        farm_id: str | None = None,
        kind: str | None = None,
        reason: str | None = None,
    ) -> ConversationTurn:
        if role not in {"user", "assistant"}:
            raise ValueError("Invalid conversation role.")
        lang = language if language in {"en", "ur", "pa"} else "en"
        turn_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if farm_id is not None:
                owned = connection.execute(
                    "SELECT 1 FROM farm_profiles WHERE id = ? AND owner_id = ?",
                    (farm_id, self.owner_id),
                ).fetchone()
                if not owned:
                    farm_id = None
            connection.execute(
                """
                INSERT INTO user_conversations (id, user_id, farm_id, role, content, language, kind, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (turn_id, self.owner_id, farm_id, role, str(content)[:2000], lang, kind, reason, now),
            )
        return ConversationTurn(turn_id, self.owner_id, farm_id, role, str(content)[:2000], lang, kind, reason, now)

    def list_turns(self, *, farm_id: str | None = None, limit: int = 20) -> list[ConversationTurn]:
        bounded = max(1, min(int(limit), 100))
        with _connection(self.path, readonly=True) as connection:
            if farm_id is not None:
                rows = connection.execute(
                    """
                    SELECT id, user_id, farm_id, role, content, language, kind, reason, created_at
                    FROM user_conversations
                    WHERE user_id = ? AND farm_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (self.owner_id, farm_id, bounded),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT id, user_id, farm_id, role, content, language, kind, reason, created_at
                    FROM user_conversations
                    WHERE user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (self.owner_id, bounded),
                ).fetchall()
        rows.reverse()
        return [ConversationTurn(*row) for row in rows]

    def clear(self, *, farm_id: str | None = None) -> int:
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if farm_id is not None:
                cursor = connection.execute(
                    "DELETE FROM user_conversations WHERE user_id = ? AND farm_id = ?",
                    (self.owner_id, farm_id),
                )
            else:
                cursor = connection.execute(
                    "DELETE FROM user_conversations WHERE user_id = ?",
                    (self.owner_id,),
                )
            return cursor.rowcount
