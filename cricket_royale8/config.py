"""
Cricket Royale - Configuration
All tunables, file paths and constants live here so the rest of the
codebase never hard-codes a magic number or path.
"""

import os
import logging
from pathlib import Path

# --------------------------------------------------------------------------
# Core bot settings
# --------------------------------------------------------------------------
BOT_TOKEN: str = os.environ.get("CRICKET_ROYALE_BOT_TOKEN", "8720156552:AAFHa5clWiP21GpN3Bk1J_UfjYCQ_u-pLWg")

BASE_DIR: Path = Path(__file__).resolve().parent
ASSETS_DIR: Path = BASE_DIR / "assets"
GIFS_DIR: Path = ASSETS_DIR / "gifs"
DB_PATH: Path = BASE_DIR / "cricket_royale.db"

# --------------------------------------------------------------------------
# Gameplay tunables
# --------------------------------------------------------------------------
MIN_OVERS: int = 1
MAX_OVERS: int = 20

MIN_PLAYERS_PER_TEAM: int = 2
MAX_PLAYERS_PER_TEAM: int = 11

LOBBY_TIMEOUT_SECONDS: int = 120  # 2 minutes

# Balls that rotate the strike when a batter scores them
STRIKE_ROTATING_RUNS = (1, 3, 5)

BALLS_PER_OVER: int = 6

# --------------------------------------------------------------------------
# Asset file paths
# --------------------------------------------------------------------------
# Drop your actual media files into assets/ using these exact base names and
# the bot will pick them up automatically -- .gif, .mp4, or .mov all work,
# since Telegram "GIFs" are sent via send_animation which accepts any of
# them (Telegram itself stores GIFs as soundless MP4s internally).
GIF_SEARCH_EXTENSIONS = (".mp4", ".gif", ".mov")


def _resolve_asset(base_name: str) -> Path:
    """Return the first existing file matching base_name.<ext>, trying
    .mp4 first (most common for cricket-style GIFs), falling back to
    .gif / .mov. If none exist yet, returns the .mp4 path as a
    placeholder -- utils/media.py falls back to text if it's missing."""
    for ext in GIF_SEARCH_EXTENSIONS:
        candidate = GIFS_DIR / f"{base_name}{ext}"
        if candidate.exists():
            return candidate
    return GIFS_DIR / f"{base_name}.mp4"


def _resolve_image(base_name: str) -> Path:
    """Same idea as _resolve_asset but for static images (banner)."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = ASSETS_DIR / f"{base_name}{ext}"
        if candidate.exists():
            return candidate
    return ASSETS_DIR / f"{base_name}.jpg"


BANNER_IMAGE: Path = _resolve_image("banner")
TEAM_MATCH_BANNER: Path = _resolve_image("team_match_banner")
SOLO_MATCH_BANNER: Path = _resolve_image("solo_match_banner")
PLAYER_OF_MATCH_BANNER: Path = _resolve_image("player_of_match_banner")

# Pixel position/size of the circular photo frame on PLAYER_OF_MATCH_BANNER,
# measured against the original 1264x842 template. If you swap in a
# differently-sized template, re-measure and update these.
POM_CIRCLE_CENTER = (910, 413)
POM_CIRCLE_RADIUS = 210
WELCOME_GIF: Path = _resolve_asset("welcome")
TOSS_GIF: Path = _resolve_asset("toss")
WICKET_GIF: Path = _resolve_asset("wicket")
BOWLING_GIF: Path = _resolve_asset("bowling")  # shown when it's time to "Bowl Now"
BALL_DELIVERED_GIF: Path = _resolve_asset("ball_delivered")  # shown asking the batter to type 0-6

RUN_GIFS = {
    0: _resolve_asset("0"),
    1: _resolve_asset("1"),
    2: _resolve_asset("2"),
    3: _resolve_asset("3"),
    4: _resolve_asset("4"),
    5: _resolve_asset("5"),
    6: _resolve_asset("6"),
}

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configure_logging() -> None:
    """Configure root logging once at process start."""
    logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)
    # Silence the very chatty httpx/telegram internals a bit.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram.ext.Application").setLevel(logging.INFO)
