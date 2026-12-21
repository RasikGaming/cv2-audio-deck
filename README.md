# cv2-audio-deck

**Components V2 animated music deck UI kit, zero-CDN hex theme generator, and SHA-256 Application Emoji sync for `discord.py >= 2.7.1`.**

[![PyPI](https://img.shields.io/pypi/v/cv2-audio-deck.svg?cacheSeconds=300&v=1?cacheSeconds=300&v=1)](https://pypi.org/project/cv2-audio-deck/)
[![CI](https://github.com/RasikGaming/cv2-audio-deck/actions/workflows/ci.yml/badge.svg?v=1?v=1)](https://github.com/RasikGaming/cv2-audio-deck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

## Features
- **Zero-CDN Animated Assets:** Generate 46-bar harmonic equalizer banner GIFs, paused flatline PNGs, animated 5-bar header EQ icons, glowing scrub knobs, orbital loaders, and 23 crisp 4x-supersampled monochrome buttons locally in any hex color.
- **SHA-256 Application Emoji Sync:** Auto-uploads generated PNG/GIFs straight to Discord via `bot.create_application_emoji()` and replaces only changed files when you recolor.
- **Components V2 Containers:** Drop-in `DeckCard`, `AudioDeckView` (callback-driven 4-row mobile-safe hardware console), and `QueueFinishedCard` — works with FFmpeg, Wavelink/Lavalink, or any custom audio engine.

## Install
~~~bash
pip install cv2-audio-deck
~~~

## Quickstart
~~~python
from cv2_audio_deck import DeckState, DeckTheme, AudioDeckView, generate_theme_assets, sync_application_emojis

# 1. Generate local Zero-CDN assets once in any hex color
generate_theme_assets(hex_color="#FF344E", theme="crimson", out_dir="assets")

# 2. On bot startup, auto-upload icons to Discord Application Emojis
emojis = await sync_application_emojis(bot, assets_dir="assets", theme="crimson")

# 3. Render a Components V2 Now Playing deck
theme = DeckTheme(name="MyBot", hex_color="#FF344E", asset_theme="crimson", emojis=emojis)
state = DeckState(title="Blinding Lights", artist="The Weeknd", duration=200.0, position=45.0)
view = AudioDeckView(theme=theme, state=state, on_action=my_handler)
await channel.send(view=view)
~~~

## License
MIT - extracted from [SoundDeck](https://github.com/RasikGaming/sounddeck).
