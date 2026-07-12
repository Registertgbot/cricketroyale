"""
Cricket Royale - Persistence layer.

Only durable, cross-match data lives here: registered users and their
career statistics (used for /leaderboard). Live match state is kept in
memory -- see utils/models.py.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional, Sequence

import aiosqlite

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id         INTEGER PRIMARY KEY,
    username        TEXT,
    first_name      TEXT NOT NULL,
    matches_played  INTEGER NOT NULL DEFAULT 0,
    matches_won     INTEGER NOT NULL DEFAULT 0,
    runs_scored     INTEGER NOT NULL DEFAULT 0,
    balls_faced     INTEGER NOT NULL DEFAULT 0,
    highest_score   INTEGER NOT NULL DEFAULT 0,
    wickets_taken   INTEGER NOT NULL DEFAULT 0,
    balls_bowled    INTEGER NOT NULL DEFAULT 0,
    runs_conceded   INTEGER NOT NULL DEFAULT 0,
    best_bowling    INTEGER NOT NULL DEFAULT 0,
    updated_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS matches (
    match_id        TEXT PRIMARY KEY,
    chat_id         INTEGER NOT NULL,
    mode            TEXT NOT NULL,
    overs           INTEGER,
    winner          TEXT,
    team_a_score    INTEGER,
    team_b_score    INTEGER,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
    ended_at        TEXT
);
"""


class Database:
    """Thin async wrapper around aiosqlite for Cricket Royale's needs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = str(db_path)
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(SCHEMA)
        await self._conn.commit()
        logger.info("Database ready at %s", self.db_path)

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not connected yet. Call connect() first.")
        return self._conn

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    async def upsert_user(self, user_id: int, username: Optional[str], first_name: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name
            """,
            (user_id, username, first_name),
        )
        await self.conn.commit()

    async def record_player_result(
        self,
        user_id: int,
        username: Optional[str],
        first_name: str,
        runs: int,
        balls_faced: int,
        wickets: int,
        balls_bowled: int,
        runs_conceded: int,
        won: bool,
    ) -> None:
        await self.upsert_user(user_id, username, first_name)
        await self.conn.execute(
            """
            UPDATE users SET
                matches_played = matches_played + 1,
                matches_won = matches_won + ?,
                runs_scored = runs_scored + ?,
                balls_faced = balls_faced + ?,
                highest_score = MAX(highest_score, ?),
                wickets_taken = wickets_taken + ?,
                balls_bowled = balls_bowled + ?,
                runs_conceded = runs_conceded + ?,
                best_bowling = MAX(best_bowling, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (
                1 if won else 0,
                runs,
                balls_faced,
                runs,
                wickets,
                balls_bowled,
                runs_conceded,
                wickets,
                user_id,
            ),
        )
        await self.conn.commit()

    async def get_leaderboard(self, limit: int = 10) -> Sequence[aiosqlite.Row]:
        cursor = await self.conn.execute(
            """
            SELECT user_id, username, first_name, matches_played, matches_won,
                   runs_scored, wickets_taken
            FROM users
            WHERE matches_played > 0
            ORDER BY matches_won DESC, runs_scored DESC, wickets_taken DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = await cursor.fetchall()
        await cursor.close()
        return rows

    # ------------------------------------------------------------------
    # Matches (summary log)
    # ------------------------------------------------------------------
    async def log_match(
        self,
        match_id: str,
        chat_id: int,
        mode: str,
        overs: Optional[int],
        winner: Optional[str],
        team_a_score: Optional[int],
        team_b_score: Optional[int],
    ) -> None:
        await self.conn.execute(
            """
            INSERT INTO matches (match_id, chat_id, mode, overs, winner,
                                  team_a_score, team_b_score, ended_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(match_id) DO UPDATE SET
                winner = excluded.winner,
                team_a_score = excluded.team_a_score,
                team_b_score = excluded.team_b_score,
                ended_at = CURRENT_TIMESTAMP
            """,
            (match_id, chat_id, mode, overs, winner, team_a_score, team_b_score),
        )
        await self.conn.commit()
