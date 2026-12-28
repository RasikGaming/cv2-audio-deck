"""Offline unit tests for cv2-audio-deck."""
import os
import discord

from cv2_audio_deck import (
    AudioDeckView,
    DeckCard,
    DeckState,
    DeckTheme,
    QueueFinishedCard,
    build_banner_file,
    color_dot_for_hex,
    format_time,
    generate_color_pack,
    generate_theme_assets,
    parse_hex_color,
    render_scrub_bar,
)


def test_theme_colors_and_scrub_bar():
    assert parse_hex_color("#FF344E") == (255, 52, 78)
    assert color_dot_for_hex("#FF344E") == "🔴"
    assert color_dot_for_hex("#00FF00") == "🟢"
    assert format_time(125) == "02:05"
    bar = render_scrub_bar(60, 120, theme=DeckTheme(hex_color="#FF344E"))
    assert "01:00" in bar and "02:00" in bar and "🔴" in bar


def test_asset_generators_and_manifest(tmp_path):
    hashes = generate_theme_assets("#00E5FF", "cyan", str(tmp_path))
    assert len(hashes) == 30
    assert os.path.isfile(tmp_path / "eq-cyan.gif")
    assert os.path.isfile(tmp_path / "paused-cyan.png")
    assert os.path.isfile(tmp_path / "emoji_manifest.json")
    pack = generate_color_pack("#FF344E", str(tmp_path / "guilds"))
    for k in ("banner", "paused", "eq_live", "knob", "loading"):
        assert os.path.isfile(pack[k])


def test_components_v2_serialization(tmp_path):
    generate_theme_assets("#FF344E", "crimson", str(tmp_path))
    th = DeckTheme(name="TestDeck", hex_color="#FF344E", asset_theme="crimson")
    st = DeckState(title="Blinding Lights", artist="The Weeknd", duration=200.0, position=45.0, up_next_title="Starboy", up_next_artist="The Weeknd")

    async def noop(_i, _a, _v):
        return None

    deck = AudioDeckView(theme=th, state=st, on_action=noop, assets_dir=str(tmp_path))
    payload = deck.to_components()
    assert len(payload) == 1 and deck.children[0].accent_colour == discord.Color(0xFF344E)
    assert "attachment://eq-crimson.gif" in str(payload)
    assert deck.banner_file().filename == "eq-crimson.gif"

    qf = QueueFinishedCard(theme=th, on_action=noop, last_title="Blinding Lights", assets_dir=str(tmp_path))
    bf = build_banner_file(th, assets_dir=str(tmp_path), is_paused=True)
    assert bf.filename == "paused-crimson.png" and f"attachment://{bf.filename}" in str(qf.to_components())

    card = DeckCard(th, "Saved", "Track info", link_buttons=[("Open", "https://example.com")])
    assert card.children[0].accent_colour == discord.Color(0xFF344E)


def _component_tree(component):
    """Yield a Discord component and all nested children for limit checks."""
    yield component
    for child in getattr(component, "children", ()):  # LayoutView and Container expose children.
        yield from _component_tree(child)


def test_components_stay_within_discord_limits(tmp_path):
    async def noop(_i, _a, _v):
        return None

    theme = DeckTheme(name="LimitCheck", hex_color="#00E5FF", asset_theme="limit-check")
    state = DeckState(title="Track", artist="Artist", duration=180.0, position=30.0)
    views = (
        AudioDeckView(theme=theme, state=state, on_action=noop, assets_dir=str(tmp_path)),
        QueueFinishedCard(theme=theme, on_action=noop, assets_dir=str(tmp_path)),
        DeckCard(theme, "Title", "Body", link_buttons=[("Open", "https://example.com")]),
    )

    for view in views:
        components = list(_component_tree(view))
        assert len(components) <= 40
        for row in (c for c in components if isinstance(c, discord.ui.ActionRow)):
            buttons = [child for child in row.children if isinstance(child, discord.ui.Button)]
            assert len(buttons) <= 5
