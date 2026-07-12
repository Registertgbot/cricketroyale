"""
/leaderboard - top players ranked by matches won, then runs, then wickets.
"""

from __future__ import annotations

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes


async def render_leaderboard_text(context: ContextTypes.DEFAULT_TYPE) -> str:
    db = context.application.bot_data["db"]
    rows = await db.get_leaderboard(limit=10)

    if not rows:
        return "🏆 *Leaderboard*\n\nNo matches played yet. Be the first champion!"

    lines = ["🏆 *Cricket Royale Leaderboard*", ""]
    medals = ["🥇", "🥈", "🥉"]
    for i, row in enumerate(rows):
        name = f"@{row['username']}" if row["username"] else row["first_name"]
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(
            f"{prefix} {name} — {row['matches_won']}W / {row['matches_played']}P  "
            f"| {row['runs_scored']} runs | {row['wickets_taken']} wkts"
        )
    return "\n".join(lines)


async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = await render_leaderboard_text(context)
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
