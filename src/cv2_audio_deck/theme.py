"""Theme configuration, color helpers, and animated scrub bar rendering."""
from dataclasses import dataclass, field
import discord

EQ_FRAMES = ("▁▃▆█▆▃▁", "▃▆█▃▁▆▃", "▆█▃▁▃█▆", "█▃▁▆█▃▁")


def parse_hex_color(val: str) -> tuple[int, int, int]:
    c = val.strip().lstrip("#").removeprefix("0x")
    if len(c) != 6:
        raise ValueError(f"Expected 6-digit hex color, got: {val}")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def color_dot_for_hex(hex_color: str | None) -> str:
    """Map any hex color to the closest colored circle indicator."""
    if not hex_color:
        return "🔘"
    try:
        r, g, b = parse_hex_color(hex_color)
    except ValueError:
        return "🔘"
    if r > 180 and g < 100 and b < 100:
        return "🔴"
    if r < 100 and g > 160 and b < 120:
        return "🟢"
    if r > 160 and g < 120 and b > 160:
        return "🟣"
    if r > 200 and g > 180 and b < 80:
        return "🟡"
    if r > 200 and g > 110 and b < 70:
        return "🟠"
    if r < 100 and g < 160 and b > 180:
        return "🔵"
    if r > 220 and g > 220 and b > 220:
        return "⚪"
    return "🔴" if r > max(g, b) else ("🟢" if g > max(r, b) else "🔵")


def format_time(seconds: float) -> str:
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


@dataclass(slots=True)
class DeckTheme:
    """Visual styling & custom emoji mapping for Components V2 audio decks."""

    name: str = "SoundDeck"
    footer: str = "Studio Sound 48kHz"
    symbol: str = "✦"
    hex_color: str = "#00E5FF"
    error_hex: str = "#E74C3C"
    asset_theme: str = "sounddeck"
    pipeline_label: str = "48kHz Opus"
    bar_fill: str = "━"
    bar_empty: str = "─"
    banner_url: str = ""
    paused_banner_url: str = ""
    emojis: dict[str, str] = field(default_factory=dict)

    @property
    def color(self) -> discord.Color:
        try:
            r, g, b = parse_hex_color(self.hex_color)
            return discord.Color((r << 16) | (g << 8) | b)
        except ValueError:
            return discord.Color(0x00E5FF)

    @property
    def error_color(self) -> discord.Color:
        try:
            r, g, b = parse_hex_color(self.error_hex)
            return discord.Color((r << 16) | (g << 8) | b)
        except ValueError:
            return discord.Color(0xE74C3C)

    def emoji(self, key: str, fallback: str = "") -> str:
        return self.emojis.get(key, fallback)

    def ui_emoji(self, key: str, fallback: str):
        raw = self.emoji(key, fallback).strip()
        if raw.startswith("<") and raw.endswith(">"):
            try:
                return discord.PartialEmoji.from_str(raw)
            except Exception:
                return fallback
        return raw or fallback


def render_scrub_bar(
    position: float,
    duration: float,
    *,
    is_paused: bool = False,
    theme: DeckTheme | None = None,
    length: int = 7,
) -> str:
    """Render a dual-tone scrub bar using themed play/pause & glowing knob icons."""
    th = theme or DeckTheme()
    knob = th.emoji("knob") or color_dot_for_hex(th.hex_color)
    state_ico = th.emoji("pause", "⏸️") if is_paused else th.emoji("play", "▶️")
    if not duration or duration <= 0:
        return f"{state_ico} `00:00` {th.bar_fill * length} `LIVE`"
    cur = min(float(duration), max(0.0, float(position)))
    ratio = min(1.0, max(0.0, cur / float(duration)))
    filled = int(ratio * length)
    bar = (th.bar_fill * filled) + knob + (th.bar_empty * max(0, length - filled))
    return f"{state_ico} `{format_time(cur)}` {bar} `{format_time(duration)}`"
