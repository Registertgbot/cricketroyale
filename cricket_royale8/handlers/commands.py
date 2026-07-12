"""
/endmatch - force-end the active match/lobby early.
Also holds the global error handler.
"""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from handlers.start import get_store
from utils.models import MatchMode, MatchStatus

logger = logging.getLogger(__name__)


def _can_end_match(match, user_id: int) -> bool:
    if user_id == match.creator_id:
        return True
    if user_id == match.initiator_id:
        return True
    if match.mode is MatchMode.SOLO:
        return user_id in match.royale_players
    captains = {match.team_a.captain_id, match.team_b.captain_id}
    return user_id in captains


async def endmatch_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    user = update.effective_user
    store = get_store(context)
    match = store.get(chat.id)

    if match is None:
        await update.message.reply_text("There's no active match or lobby in this chat.")
        return

    if not _can_end_match(match, user.id):
        await update.message.reply_text(
            "Only the match creator, a captain, or the solo player can end this match."
        )
        return

    if match.lobby_job_name:
        for job in context.application.job_queue.get_jobs_by_name(match.lobby_job_name):
            job.schedule_removal()

    was_in_progress = match.status == MatchStatus.IN_PROGRESS
    match.status = MatchStatus.CANCELLED
    store.remove(chat.id)

    if was_in_progress:
        if match.mode is MatchMode.SOLO and match.striker_id:
            batter = match.royale_players.get(match.striker_id)
            batter_line = f"{batter.display_name}: {batter.runs} ({batter.balls_faced}b)" if batter else ""
            await update.message.reply_text(
                f"🛑 Match ended early by {user.first_name}.\n\n"
                f"Current batter: {batter_line}"
            )
        else:
            await update.message.reply_text(
                f"🛑 Match ended early by {user.first_name}.\n\n"
                f"Final score: {match.batting_team.name} {match.score}/{match.wickets} "
                f"({match.current_over}.{match.current_ball}/{match.overs} ov)"
            )
    else:
        await update.message.reply_text(f"🛑 Match/lobby ended by {user.first_name}.")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Exception while handling an update:", exc_info=context.error)
