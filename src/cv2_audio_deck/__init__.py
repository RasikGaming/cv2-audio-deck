"""cv2-audio-deck - Components V2 animated music UI kit and zero-CDN asset generator for discord.py 2.7+."""
from .assets import (
    build_banner_file,
    emoji_manifest_for_theme,
    generate_banner_only,
    generate_color_pack,
    generate_theme_assets,
    resolve_banner_media,
    sync_application_emojis,
)
from .theme import EQ_FRAMES, DeckTheme, color_dot_for_hex, format_time, parse_hex_color, render_scrub_bar
from .views import AudioDeckView, DSPPreset, DeckCard, DeckState, QueueFinishedCard

__version__ = "0.1.0"
__all__ = [
    "__version__",
    "EQ_FRAMES",
    "DeckTheme",
    "parse_hex_color",
    "color_dot_for_hex",
    "format_time",
    "render_scrub_bar",
    "generate_banner_only",
    "generate_color_pack",
    "generate_theme_assets",
    "emoji_manifest_for_theme",
    "sync_application_emojis",
    "resolve_banner_media",
    "build_banner_file",
    "DSPPreset",
    "DeckState",
    "DeckCard",
    "AudioDeckView",
    "QueueFinishedCard",
]
