"""Backend-agnostic Components V2 music deck views for discord.py 2.7+."""
import inspect
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

import discord
from discord import ui

from .assets import build_banner_file, resolve_banner_media
from .theme import EQ_FRAMES, DeckTheme, format_time, render_scrub_bar

ActionCallback = Callable[[discord.Interaction, str, Any], Awaitable[None] | None]


@dataclass(slots=True)
class DSPPreset:
    key: str
    label: str
    spec: str = ""


@dataclass(slots=True)
class DeckState:
    """Snapshot passed into AudioDeckView to render a Now Playing card."""

    title: str
    artist: str = "Unknown Artist"
    url: str = ""
    thumbnail: str = ""
    duration: float = 0.0
    position: float = 0.0
    is_paused: bool = False
    volume_pct: int = 100
    queue_length: int = 0
    loop_mode: str = "off"
    autoplay: bool = False
    like_count: int = 0
    requester_mention: str = ""
    dsp_mode: str = "studio"
    dsp_label: str = "Studio Master"
    up_next_title: str = ""
    up_next_artist: str = ""
    up_next_url: str = ""
    up_next_duration: float = 0.0
    anim_tick: int = 0
    guild_hex: str = ""
    dsp_presets: list[DSPPreset] = field(default_factory=lambda: [
        DSPPreset("studio", "Studio Master", "48kHz Compand"),
        DSPPreset("bass", "Sub-Bass Boost", "+5dB Shelf"),
        DSPPreset("vocal", "Vocal Clarity", "Presence + HPF"),
        DSPPreset("slowed", "Slowed + Reverb", "0.86x + Hall"),
        DSPPreset("nightcore", "Nightcore", "1.20x Speed"),
        DSPPreset("8d", "8D Spatial", "Binaural Orbit"),
        DSPPreset("flat", "Pure Flat", "Bit-Perfect"),
    ])


class _ActionButton(ui.Button):
    def __init__(self, cb: ActionCallback, action: str, **kwargs):
        super().__init__(**kwargs)
        self._cb = cb
        self._action = action

    async def callback(self, interaction: discord.Interaction):
        res = self._cb(interaction, self._action, None)
        if inspect.isawaitable(res):
            await res


class _ActionSelect(ui.Select):
    def __init__(self, cb: ActionCallback, action: str, **kwargs):
        super().__init__(**kwargs)
        self._cb = cb
        self._action = action

    async def callback(self, interaction: discord.Interaction):
        res = self._cb(interaction, self._action, self.values[0] if self.values else None)
        if inspect.isawaitable(res):
            await res


class DeckCard(ui.LayoutView):
    """Universal Components V2 notification/receipt/DM card."""

    def __init__(
        self,
        theme: DeckTheme,
        title: str,
        body: str,
        *,
        color: discord.Color | None = None,
        thumbnail: str = "",
        banner: str = "",
        footer: str | None = None,
        link_buttons: list[tuple[str, str]] | None = None,
        timeout: float | None = None,
    ):
        super().__init__(timeout=timeout)
        accent = color if color is not None else theme.color
        foot = footer if footer is not None else theme.footer
        children: list = [
            ui.TextDisplay(f"### {title}"),
            ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small),
        ]
        if thumbnail:
            children.append(ui.Section(ui.TextDisplay(body), accessory=ui.Thumbnail(media=thumbnail)))
        else:
            children.append(ui.TextDisplay(body))
        if banner:
            children.append(ui.MediaGallery(discord.MediaGalleryItem(media=banner)))
        if link_buttons:
            btns = [ui.Button(label=lbl, url=url, style=discord.ButtonStyle.link) for lbl, url in link_buttons[:5]]
            children.append(ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small))
            children.append(ui.ActionRow(*btns))
        if foot:
            children.append(ui.TextDisplay(f"-# {foot}"))
        self.add_item(ui.Container(*children, accent_colour=accent))


class AudioDeckView(ui.LayoutView):
    """4-row zero-truncation Components V2 music hardware deck."""

    def __init__(
        self,
        *,
        theme: DeckTheme,
        state: DeckState,
        on_action: ActionCallback,
        assets_dir: str = "assets",
        timeout: float | None = None,
    ):
        super().__init__(timeout=timeout)
        self.theme = theme
        self.state = state
        self.on_action = on_action
        self.assets_dir = assets_dir
        self.rebuild()

    def banner_file(self) -> discord.File | None:
        return build_banner_file(
            self.theme, assets_dir=self.assets_dir, guild_hex=self.state.guild_hex, is_paused=self.state.is_paused
        )

    def rebuild(self) -> None:
        self.clear_items()
        th, st, cb = self.theme, self.state, self.on_action
        eq_bars = "▁▁▁▁▁▁▁" if st.is_paused else EQ_FRAMES[st.anim_tick % len(EQ_FRAMES)]
        if st.is_paused:
            header = f"### ◌  {th.symbol} PAUSED  •  STUDIO HOLD"
        else:
            eq_ico = th.emoji("eq_live") or "◉"
            header = f"### {eq_ico} {th.symbol} NOW PLAYING  •  `{eq_bars}`"

        vol_ico = th.emoji("mute", "🔇") if st.volume_pct == 0 else th.emoji("vol", "🔊")
        q_ico = th.emoji("queue", "📋")
        dsp_ico = th.emoji("dsp", "🎛️")
        usr_ico = th.emoji("user", "👤")
        scrub = render_scrub_bar(st.position, st.duration, is_paused=st.is_paused, theme=th)

        title_md = f"## [{st.title}]({st.url})\nby **{st.artist}**" if st.url else f"## **{st.title}**\nby **{st.artist}**"
        meta_md = (
            f"{scrub}\n"
            f"-# {vol_ico} `{st.volume_pct}%`  •  {q_ico} `{st.queue_length}`  •  {dsp_ico} `{st.dsp_label}`"
            + (f"\n-# {usr_ico} {st.requester_mention}" if st.requester_mention else "")
        )

        children: list = [
            ui.TextDisplay(header),
            ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small),
        ]
        if st.thumbnail:
            children.append(ui.Section(ui.TextDisplay(title_md), ui.TextDisplay(meta_md), accessory=ui.Thumbnail(media=st.thumbnail)))
        else:
            children.append(ui.TextDisplay(f"{title_md}\n\n{meta_md}"))

        banner_uri, _ = resolve_banner_media(th, assets_dir=self.assets_dir, guild_hex=st.guild_hex, is_paused=st.is_paused)
        if banner_uri:
            children.append(ui.MediaGallery(discord.MediaGalleryItem(media=banner_uri)))

        if st.up_next_title:
            nxt_t = f"[{st.up_next_title[:40]}]({st.up_next_url})" if st.up_next_url else f"**{st.up_next_title[:40]}**"
            up_md = f"-# **❯ Up Next:** {nxt_t} • `{st.up_next_artist[:18]}` • `{format_time(st.up_next_duration)}`"
        else:
            up_md = "-# **❯ Up Next:** `Autoplay • Smart Pick`" if st.autoplay else "-# **❯ Up Next:** `No tracks queued`"

        lk_key, lk_fb = ("like_on", "❤️") if st.like_count > 0 else ("like_off", "🤍")
        children.append(
            ui.Section(
                ui.TextDisplay(up_md),
                accessory=_ActionButton(
                    cb, "like", emoji=th.ui_emoji(lk_key, lk_fb), label=(str(st.like_count) if st.like_count > 0 else None),
                    style=discord.ButtonStyle.secondary, custom_id="cv2_like",
                ),
            )
        )
        children.append(ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small))

        pp_key, pp_fb = ("play", "▶️") if st.is_paused else ("pause", "⏸️")
        children.append(ui.ActionRow(
            _ActionButton(cb, "prev", emoji=th.ui_emoji("prev", "⏮️"), style=discord.ButtonStyle.secondary, custom_id="cv2_prev"),
            _ActionButton(cb, "pause_resume", emoji=th.ui_emoji(pp_key, pp_fb), style=discord.ButtonStyle.secondary, custom_id="cv2_pp"),
            _ActionButton(cb, "skip", emoji=th.ui_emoji("skip", "⏭️"), style=discord.ButtonStyle.secondary, custom_id="cv2_skip"),
            _ActionButton(cb, "stop", emoji=th.ui_emoji("stop", "⏹️"), style=discord.ButtonStyle.danger, custom_id="cv2_stop"),
        ))

        loop_labels = {"off": "Loop", "track": "Track", "queue": "Queue"}
        loop_styles = {"off": discord.ButtonStyle.secondary, "track": discord.ButtonStyle.primary, "queue": discord.ButtonStyle.success}
        children.append(ui.ActionRow(
            _ActionButton(cb, "loop", emoji=th.ui_emoji("loop", "🔁"), label=loop_labels.get(st.loop_mode, "Loop"), style=loop_styles.get(st.loop_mode, discord.ButtonStyle.secondary), custom_id="cv2_loop"),
            _ActionButton(cb, "shuffle", emoji=th.ui_emoji("shuffle", "🔀"), label=None, style=discord.ButtonStyle.secondary, custom_id="cv2_shuffle"),
            _ActionButton(cb, "autoplay", emoji=th.ui_emoji("autoplay", "🔄"), label="Auto", style=(discord.ButtonStyle.success if st.autoplay else discord.ButtonStyle.secondary), custom_id="cv2_autoplay"),
        ))

        children.append(ui.ActionRow(
            _ActionButton(cb, "queue", emoji=th.ui_emoji("queue", "📜"), label="Queue", style=discord.ButtonStyle.secondary, custom_id="cv2_queue"),
            _ActionButton(cb, "logs", emoji=th.ui_emoji("logs", "📊"), label="Logs", style=discord.ButtonStyle.secondary, custom_id="cv2_logs"),
            _ActionButton(cb, "lyrics", emoji=th.ui_emoji("lyrics", "🎤"), label=None, style=discord.ButtonStyle.secondary, custom_id="cv2_lyrics"),
        ))

        if st.dsp_presets:
            dsp_ui = th.ui_emoji("dsp", "🎛️")
            opts = [
                discord.SelectOption(label=f"DSP: {p.label}", value=p.key, description=p.spec, emoji=dsp_ui, default=(p.key == st.dsp_mode))
                for p in st.dsp_presets[:25]
            ]
            children.append(ui.ActionRow(
                _ActionSelect(cb, "dsp", placeholder="Studio Mastering DSP Rack...", min_values=1, max_values=1, options=opts, custom_id="cv2_dsp")
            ))

        pipe_tag = f"`{th.pipeline_label}`" if st.dsp_mode == "studio" else f"`{th.pipeline_label}` • `{st.dsp_label}`"
        children.append(ui.TextDisplay(f"-# {th.footer}  •  {pipe_tag}"))
        self.add_item(ui.Container(*children, accent_colour=th.color))


class QueueFinishedCard(ui.LayoutView):
    """Components V2 end-of-session card with static paused flatline banner."""

    def __init__(
        self,
        *,
        theme: DeckTheme,
        on_action: ActionCallback,
        last_title: str = "",
        last_artist: str = "",
        last_url: str = "",
        last_duration: float = 0.0,
        guild_hex: str = "",
        assets_dir: str = "assets",
        disabled: bool = False,
    ):
        super().__init__(timeout=None)
        last_md = ""
        if last_title:
            link = f"[{last_title}]({last_url})" if last_url else f"**{last_title}**"
            last_md = f"\n-# **Last Played:** {link} • `{last_artist}` • `{format_time(last_duration)}`"
        children: list = [
            ui.TextDisplay(f"### ◌  {theme.symbol} STUDIO QUEUE FINISHED"),
            ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small),
            ui.TextDisplay(f"The playback queue has ended. Choose an action below:{last_md}"),
        ]
        paused_uri, _ = resolve_banner_media(theme, assets_dir=assets_dir, guild_hex=guild_hex, is_paused=True)
        if paused_uri:
            children.append(ui.MediaGallery(discord.MediaGalleryItem(media=paused_uri)))
        children.append(ui.Separator(visible=True, spacing=discord.SeparatorSpacing.small))
        children.append(ui.ActionRow(
            _ActionButton(on_action, "autoplay", emoji=theme.ui_emoji("autoplay", "🔄"), label="Auto", style=discord.ButtonStyle.success, disabled=disabled, custom_id="cv2_qf_ap"),
            _ActionButton(on_action, "replay", emoji=theme.ui_emoji("loop", "🔁"), label="Replay", style=discord.ButtonStyle.primary, disabled=disabled, custom_id="cv2_qf_rep"),
            _ActionButton(on_action, "logs", emoji=theme.ui_emoji("logs", "📊"), label="Logs", style=discord.ButtonStyle.secondary, disabled=disabled, custom_id="cv2_qf_logs"),
            _ActionButton(on_action, "disconnect", emoji=theme.ui_emoji("stop", "⏹️"), label="Leave", style=discord.ButtonStyle.danger, disabled=disabled, custom_id="cv2_qf_dc"),
        ))
        children.append(ui.TextDisplay(f"-# {theme.footer}"))
        self.add_item(ui.Container(*children, accent_colour=theme.color))
