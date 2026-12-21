"""Zero-CDN hex-color banner/icon generator and SHA-256 Application Emoji sync."""
import asyncio
import hashlib
import json
import math
import os

import discord
from PIL import Image, ImageDraw, ImageFilter

from .theme import parse_hex_color


def _lerp_rgb(c1, c2, t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _save_rgba_gif(rgba_frames, path: str, duration: int = 65) -> None:
    pal = []
    for im in rgba_frames:
        a = im.getchannel("A")
        rgb = im.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT)
        rgb.paste(255, Image.eval(a, lambda x: 255 if x <= 64 else 0))
        pal.append(rgb)
    pal[0].save(
        path, save_all=True, append_images=pal[1:], duration=duration, loop=0, transparency=255, disposal=2, optimize=False
    )


def generate_banner_only(hex_color: str, out_gif_path: str) -> str:
    """Generate a 600x28 46-bar animated harmonic equalizer GIF."""
    hi = parse_hex_color(hex_color)
    lo = tuple(max(18, int(c * 0.45)) for c in hi)
    bg = tuple(max(6, int(c * 0.06)) for c in hi)
    os.makedirs(os.path.dirname(os.path.abspath(out_gif_path)), exist_ok=True)
    W, H, BARS, FRAMES = 600, 28, 46, 20
    frames = []
    for f in range(FRAMES):
        ph = 2.0 * math.pi * f / FRAMES
        base = Image.new("RGB", (W, H), bg)
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd, bd = ImageDraw.Draw(gl), ImageDraw.Draw(base)
        bd.line([(0, 0), (W, 0)], fill=tuple(min(255, c + 18) for c in bg))
        step = (W - 36) / BARS
        bw = max(4, int(step * 0.56))
        amps = []
        for i in range(BARS):
            n = (i / (BARS - 1)) * 2.0 - 1.0
            env = 0.42 + 0.58 * math.cos(n * math.pi * 0.5) ** 1.3
            amp = max(0.14, min(1.0, (0.62 * (0.5 + 0.5 * math.sin(ph + i * 0.48)) + 0.38 * (0.5 + 0.5 * math.cos(ph * 2.0 - i * 0.85))) * env))
            amps.append(amp)
            bh = max(4, int(amp * (H - 8)))
            x0, y0 = int(18 + i * step), (H - bh) // 2
            gd.rounded_rectangle([x0 - 1, y0 - 1, x0 + bw + 1, y0 + bh + 1], radius=3, fill=hi + (135,))
        comp = Image.alpha_composite(base.convert("RGBA"), gl.filter(ImageFilter.GaussianBlur(3.0))).convert("RGB")
        cd = ImageDraw.Draw(comp)
        for i, amp in enumerate(amps):
            bh = max(4, int(amp * (H - 8)))
            x0, y0 = int(18 + i * step), (H - bh) // 2
            cd.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=2, fill=_lerp_rgb(lo, hi, amp))
        frames.append(comp.quantize(colors=64, method=Image.Quantize.MEDIANCUT))
    frames[0].save(out_gif_path, save_all=True, append_images=frames[1:], duration=55, loop=0, optimize=True)
    return out_gif_path


def generate_color_pack(hex_color: str, base_dir: str) -> dict[str, str]:
    """Generate banner, paused flatline, eq, knob, and loading spinner in a custom hex color."""
    hex_u = hex_color.strip().lstrip("#").upper()
    hi = parse_hex_color(hex_u)
    lo = tuple(max(18, int(c * 0.45)) for c in hi)
    bg = tuple(max(6, int(c * 0.06)) for c in hi)
    os.makedirs(os.path.join(base_dir, "emojis"), exist_ok=True)
    banner_p = os.path.join(base_dir, f"eq-{hex_u}.gif")
    paused_p = os.path.join(base_dir, f"paused-{hex_u}.png")
    eq_p = os.path.join(base_dir, "emojis", f"eq_{hex_u}.gif")
    knob_p = os.path.join(base_dir, "emojis", f"knob_{hex_u}.png")
    load_p = os.path.join(base_dir, "emojis", f"load_{hex_u}.gif")

    if not os.path.isfile(banner_p):
        generate_banner_only(hex_u, banner_p)
    if not os.path.isfile(paused_p):
        pm = Image.new("RGB", (600, 28), bg)
        pd = ImageDraw.Draw(pm)
        for i in range(46):
            x0 = int(18 + i * ((600 - 36) / 46))
            pd.rounded_rectangle([x0, 12, x0 + 6, 16], radius=2, fill=lo)
        pm.save(paused_p, optimize=True)
    if not os.path.isfile(eq_p):
        eq_f = []
        for f in range(16):
            ph = 2.0 * math.pi * f / 16
            img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            for idx in range(5):
                amp = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(ph + idx * 1.25))
                bh = int(amp * 94)
                d.rounded_rectangle([14 + idx * 21, 112 - bh, 28 + idx * 21, 112], radius=6, fill=_lerp_rgb(lo, hi, amp) + (255,))
            eq_f.append(img)
        _save_rgba_gif(eq_f, eq_p, duration=65)
    if not os.path.isfile(load_p):
        ld_f = []
        for f in range(16):
            deg = f * (360 / 16)
            big = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            d = ImageDraw.Draw(big)
            d.arc([28, 28, 228, 228], 0, 360, fill=lo + (85,), width=22)
            d.arc([28, 28, 228, 228], deg, deg + 115, fill=hi + (255,), width=22)
            ld_f.append(big.resize((128, 128), Image.Resampling.LANCZOS))
        _save_rgba_gif(ld_f, load_p, duration=55)
    if not os.path.isfile(knob_p):
        core = _lerp_rgb(hi, (255, 255, 255), 0.72)
        kg = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        ImageDraw.Draw(kg).ellipse([108, 108, 404, 404], fill=hi + (210,))
        kg = kg.filter(ImageFilter.GaussianBlur(46))
        kd = ImageDraw.Draw(kg)
        kd.ellipse([156, 156, 356, 356], fill=hi + (255,))
        kd.ellipse([204, 204, 308, 308], fill=core + (255,))
        kg.resize((128, 128), Image.Resampling.LANCZOS).save(knob_p)
    return {"banner": banner_p, "paused": paused_p, "eq_live": eq_p, "knob": knob_p, "loading": load_p}


def generate_theme_assets(hex_color: str = "#00E5FF", theme: str = "sounddeck", out_dir: str = "assets") -> dict[str, str]:
    """Generate full Zero-CDN theme pack (banners, animated icons, monochrome buttons, and SHA-256 manifest)."""
    theme = theme.strip().lower()
    hi = parse_hex_color(hex_color)
    lo = tuple(max(18, int(c * 0.45)) for c in hi)
    emo = os.path.join(out_dir, "emojis")
    os.makedirs(emo, exist_ok=True)
    generate_color_pack(hex_color, out_dir)
    hex_u = hex_color.strip().lstrip("#").upper()
    for src_n, dst_n in (
        (f"eq-{hex_u}.gif", f"eq-{theme}.gif"),
        (f"paused-{hex_u}.png", f"paused-{theme}.png"),
    ):
        os.replace(os.path.join(out_dir, src_n), os.path.join(out_dir, dst_n))
    for src_n, dst_n in (
        (f"eq_{hex_u}.gif", f"eq_{theme}.gif"),
        (f"knob_{hex_u}.png", f"knob_{theme}.png"),
        (f"load_{hex_u}.gif", f"load_{theme}.gif"),
    ):
        os.replace(os.path.join(emo, src_n), os.path.join(emo, dst_n))

    meq = []
    for f in range(16):
        ph = 2.0 * math.pi * f / 16
        img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for idx in range(5):
            amp = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(ph + idx * 1.25))
            bh = int(amp * 94)
            d.rounded_rectangle([14 + idx * 21, 112 - bh, 28 + idx * 21, 112], radius=6, fill=_lerp_rgb((160, 168, 182), (245, 248, 255), amp) + (255,))
        meq.append(img)
    _save_rgba_gif(meq, os.path.join(emo, "eq_mono.gif"), duration=65)

    mk = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(mk).ellipse([114, 114, 398, 398], fill=(225, 232, 245, 195))
    mk = mk.filter(ImageFilter.GaussianBlur(42))
    mkc = ImageDraw.Draw(mk)
    mkc.ellipse([158, 158, 354, 354], fill=(225, 232, 245, 255))
    mkc.ellipse([204, 204, 308, 308], fill=(255, 255, 255, 255))
    mk.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(emo, "knob_mono.png"))

    WHT, DIM, RED = (242, 245, 250, 255), (180, 188, 200, 185), (255, 58, 86, 255)

    def make_icon(fname, fn):
        big = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        fn(ImageDraw.Draw(big))
        big.resize((128, 128), Image.Resampling.LANCZOS).save(os.path.join(emo, fname))

    def draw_heart(d, col, outline_only=False):
        pts = [(256 + 16 * (math.sin(2 * math.pi * k / 120) ** 3) * 11.2, 268 - (13 * math.cos(2 * math.pi * k / 120) - 5 * math.cos(4 * math.pi * k / 120) - 2 * math.cos(6 * math.pi * k / 120) - math.cos(8 * math.pi * k / 120)) * 11.2) for k in range(120)]
        d.line(pts + [pts[0]], fill=col, width=30, joint="curve") if outline_only else d.polygon(pts, fill=col)

    def draw_cpu(d):
        d.rounded_rectangle([136, 136, 376, 376], radius=34, outline=WHT, width=28)
        d.rounded_rectangle([198, 198, 314, 314], radius=18, fill=WHT)
        for pos in (184, 244, 304):
            for rect in ([pos, 72, pos + 24, 134], [pos, 378, pos + 24, 440], [72, pos, 134, pos + 24], [378, pos, 440, pos + 24]):
                d.rounded_rectangle(rect, radius=10, fill=WHT)

    def draw_ram(d):
        d.rounded_rectangle([72, 152, 440, 332], radius=26, outline=WHT, width=26)
        for x in (116, 200, 284, 368):
            d.rounded_rectangle([x, 196, x + 46, 284], radius=10, fill=WHT)
        for x in range(106, 406, 38):
            d.rounded_rectangle([x, 336, x + 20, 378], radius=6, fill=DIM)

    make_icon("btn_prev.png", lambda d: (d.rounded_rectangle([96, 118, 152, 394], radius=22, fill=WHT), d.polygon([(178, 256), (402, 118), (402, 394)], fill=WHT)))
    make_icon("btn_skip.png", lambda d: (d.polygon([(110, 118), (334, 256), (110, 394)], fill=WHT), d.rounded_rectangle([360, 118, 416, 394], radius=22, fill=WHT)))
    make_icon("btn_play.png", lambda d: d.polygon([(148, 104), (408, 256), (148, 408)], fill=WHT))
    make_icon("btn_pause.png", lambda d: (d.rounded_rectangle([136, 108, 224, 404], radius=32, fill=WHT), d.rounded_rectangle([288, 108, 376, 404], radius=32, fill=WHT)))
    make_icon("btn_stop.png", lambda d: d.rounded_rectangle([124, 124, 388, 388], radius=48, fill=WHT))
    make_icon("btn_like_off.png", lambda d: draw_heart(d, WHT, True))
    make_icon("btn_like_on.png", lambda d: draw_heart(d, RED, False))
    make_icon("btn_queue.png", lambda d: (d.rounded_rectangle([96, 126, 416, 174], radius=22, fill=WHT), d.rounded_rectangle([96, 232, 416, 280], radius=22, fill=WHT), d.rounded_rectangle([96, 338, 320, 386], radius=22, fill=WHT)))
    make_icon("btn_logs.png", lambda d: (d.rounded_rectangle([104, 270, 176, 404], radius=22, fill=WHT), d.rounded_rectangle([220, 134, 292, 404], radius=22, fill=WHT), d.rounded_rectangle([336, 206, 408, 404], radius=22, fill=WHT)))
    make_icon("btn_loop.png", lambda d: (d.arc([96, 120, 416, 392], 195, 345, fill=WHT, width=34), d.polygon([(392, 130), (434, 204), (350, 200)], fill=WHT), d.arc([96, 120, 416, 392], 15, 165, fill=WHT, width=34), d.polygon([(120, 382), (78, 308), (162, 312)], fill=WHT)))
    make_icon("btn_shuffle.png", lambda d: (d.line([(96, 344), (204, 344), (312, 168), (402, 168)], fill=WHT, width=32, joint="curve"), d.line([(96, 168), (204, 168), (312, 344), (402, 344)], fill=WHT, width=32, joint="curve"), d.polygon([(368, 122), (436, 168), (368, 214)], fill=WHT), d.polygon([(368, 298), (436, 344), (368, 390)], fill=WHT)))
    make_icon("btn_autoplay.png", lambda d: (d.ellipse([96, 172, 266, 342], outline=WHT, width=32), d.ellipse([246, 172, 416, 342], outline=WHT, width=32)))
    make_icon("ico_vol.png", lambda d: (d.polygon([(82, 204), (174, 204), (272, 122), (272, 390), (174, 308), (82, 308)], fill=WHT), d.arc([246, 170, 366, 342], 308, 52, fill=WHT, width=30), d.arc([272, 114, 434, 398], 308, 52, fill=WHT, width=30)))
    make_icon("ico_mute.png", lambda d: (d.polygon([(78, 204), (168, 204), (264, 122), (264, 390), (168, 308), (78, 308)], fill=DIM), d.line([(312, 190), (424, 322)], fill=RED, width=34), d.line([(424, 190), (312, 322)], fill=RED, width=34)))
    make_icon("ico_dsp.png", lambda d: (d.rounded_rectangle([126, 92, 158, 420], radius=16, fill=DIM), d.rounded_rectangle([240, 92, 272, 420], radius=16, fill=DIM), d.rounded_rectangle([354, 92, 386, 420], radius=16, fill=DIM), d.rounded_rectangle([96, 144, 188, 212], radius=24, fill=WHT), d.rounded_rectangle([210, 294, 302, 362], radius=24, fill=WHT), d.rounded_rectangle([324, 188, 416, 256], radius=24, fill=WHT)))
    make_icon("ico_user.png", lambda d: (d.ellipse([178, 86, 334, 242], fill=WHT), d.pieslice([96, 266, 416, 512], 180, 360, fill=WHT)))
    make_icon("ico_lyrics.png", lambda d: (d.rounded_rectangle([194, 78, 318, 276], radius=62, fill=WHT), d.arc([132, 166, 380, 344], 0, 180, fill=WHT, width=28), d.rounded_rectangle([242, 338, 270, 424], radius=12, fill=WHT), d.rounded_rectangle([176, 404, 336, 436], radius=16, fill=WHT)))
    make_icon("ico_cpu.png", draw_cpu)
    make_icon("ico_ram.png", draw_ram)
    make_icon("ico_net.png", lambda d: (d.arc([76, 108, 436, 468], 222, 318, fill=WHT, width=30), d.arc([136, 168, 376, 408], 222, 318, fill=WHT, width=30), d.arc([196, 228, 316, 348], 222, 318, fill=WHT, width=30), d.ellipse([224, 342, 288, 406], fill=WHT)))
    make_icon("ico_clock.png", lambda d: (d.ellipse([86, 86, 426, 426], outline=WHT, width=30), d.line([(256, 256), (256, 150)], fill=WHT, width=30), d.line([(256, 256), (338, 294)], fill=WHT, width=30), d.ellipse([236, 236, 276, 276], fill=WHT)))
    make_icon("ico_trash.png", lambda d: (d.rounded_rectangle([196, 82, 316, 118], radius=16, fill=WHT), d.rounded_rectangle([104, 126, 408, 162], radius=18, fill=WHT), d.rounded_rectangle([136, 178, 376, 428], radius=28, outline=WHT, width=28), d.rounded_rectangle([204, 224, 232, 376], radius=12, fill=WHT), d.rounded_rectangle([280, 224, 308, 376], radius=12, fill=WHT)))
    make_icon("ico_fire.png", lambda d: d.polygon([(256, 68), (304, 208), (444, 256), (304, 304), (256, 444), (208, 304), (68, 256), (208, 208)], fill=WHT))
    make_icon("ico_pg_prev.png", lambda d: d.line([(322, 112), (174, 256), (322, 400)], fill=WHT, width=42, joint="curve"))
    make_icon("ico_pg_next.png", lambda d: d.line([(190, 112), (338, 256), (190, 400)], fill=WHT, width=42, joint="curve"))

    mp = os.path.join(out_dir, "emoji_manifest.json")
    manifest = json.load(open(mp, "r", encoding="utf-8")) if os.path.isfile(mp) else {}
    hashes = {fn: _sha256_file(os.path.join(emo, fn)) for fn in sorted(os.listdir(emo))}
    manifest[theme] = {"color": f"#{hex_u}", "files": hashes}
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return hashes


def emoji_manifest_for_theme(theme: str) -> dict[str, tuple[str, str]]:
    return {
        "eq_live": (f"eq_{theme}", f"eq_{theme}.gif"),
        "eq_mono": ("eq_mono", "eq_mono.gif"),
        "loading": (f"load_{theme}", f"load_{theme}.gif"),
        "knob": (f"knob_{theme}", f"knob_{theme}.png"),
        "knob_mono": ("knob_mono", "knob_mono.png"),
        "prev": ("btn_prev", "btn_prev.png"),
        "play": ("btn_play", "btn_play.png"),
        "pause": ("btn_pause", "btn_pause.png"),
        "skip": ("btn_skip", "btn_skip.png"),
        "stop": ("btn_stop", "btn_stop.png"),
        "like_off": ("btn_like_off", "btn_like_off.png"),
        "like_on": ("btn_like_on", "btn_like_on.png"),
        "loop": ("btn_loop", "btn_loop.png"),
        "shuffle": ("btn_shuffle", "btn_shuffle.png"),
        "autoplay": ("btn_autoplay", "btn_autoplay.png"),
        "queue": ("btn_queue", "btn_queue.png"),
        "logs": ("btn_logs", "btn_logs.png"),
        "vol": ("ico_vol", "ico_vol.png"),
        "mute": ("ico_mute", "ico_mute.png"),
        "dsp": ("ico_dsp", "ico_dsp.png"),
        "user": ("ico_user", "ico_user.png"),
        "lyrics": ("ico_lyrics", "ico_lyrics.png"),
        "cpu": ("ico_cpu", "ico_cpu.png"),
        "ram": ("ico_ram", "ico_ram.png"),
        "net": ("ico_net", "ico_net.png"),
        "clock": ("ico_clock", "ico_clock.png"),
        "trash": ("ico_trash", "ico_trash.png"),
        "fire": ("ico_fire", "ico_fire.png"),
        "pg_prev": ("ico_pg_prev", "ico_pg_prev.png"),
        "pg_next": ("ico_pg_next", "ico_pg_next.png"),
    }


async def sync_application_emojis(
    bot: discord.Client,
    *,
    assets_dir: str = "assets",
    theme: str = "sounddeck",
    slot: int = 1,
    existing_overrides: dict[str, str] | None = None,
) -> dict[str, str]:
    """Auto-upload local PNG/GIF icons to Discord Application Emojis using SHA-256 diff tracking."""
    result = dict(existing_overrides or {})
    emo_dir = os.path.join(assets_dir, "emojis")
    manifest_path = os.path.join(assets_dir, "emoji_manifest.json")
    state_path = os.path.join(assets_dir, f".emoji_synced_{slot}.json")

    local_hashes = {}
    if os.path.isfile(manifest_path):
        try:
            local_hashes = (json.load(open(manifest_path, "r", encoding="utf-8")).get(theme) or {}).get("files", {})
        except Exception:
            pass
    prev_hashes = {}
    if os.path.isfile(state_path):
        try:
            prev_hashes = json.load(open(state_path, "r", encoding="utf-8"))
        except Exception:
            pass

    existing = {e.name: e for e in await bot.fetch_application_emojis()}
    new_hashes = dict(prev_hashes)
    manifest = emoji_manifest_for_theme(theme)

    for key, (ename, fname) in manifest.items():
        if result.get(key):
            continue
        cur_hash = local_hashes.get(fname, "")
        changed = bool(cur_hash and prev_hashes.get(fname) and prev_hashes.get(fname) != cur_hash)
        if ename in existing and not changed:
            result[key] = str(existing[ename])
            if cur_hash:
                new_hashes[fname] = cur_hash
            continue
        lfile = os.path.join(emo_dir, fname)
        if not os.path.isfile(lfile):
            if ename in existing:
                result[key] = str(existing[ename])
            continue
        with open(lfile, "rb") as f:
            raw = f.read()
        if ename in existing and changed:
            await existing[ename].delete()
        created = await bot.create_application_emoji(name=ename, image=raw)
        result[key] = str(created)
        if cur_hash:
            new_hashes[fname] = cur_hash
        await asyncio.sleep(0.35)

    if new_hashes:
        os.makedirs(assets_dir, exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(new_hashes, f)
    return result


def resolve_banner_media(theme, *, assets_dir: str = "assets", guild_hex: str = "", is_paused: bool = False) -> tuple[str, str]:
    """Return (media_url_or_attachment_uri, local_file_path) for active/paused banners."""
    ext = theme.paused_banner_url if is_paused else theme.banner_url
    if ext:
        return ext, ""
    hx = guild_hex.strip().lstrip("#").upper()
    if hx:
        gname = f"paused-{hx}.png" if is_paused else f"eq-{hx}.gif"
        gpath = os.path.join(assets_dir, "guilds", gname)
        if os.path.isfile(gpath):
            return f"attachment://{gname}", gpath
    fname = f"paused-{theme.asset_theme}.png" if is_paused else f"eq-{theme.asset_theme}.gif"
    fpath = os.path.join(assets_dir, fname)
    if os.path.isfile(fpath):
        return f"attachment://{fname}", fpath
    return "", ""


def build_banner_file(theme, *, assets_dir: str = "assets", guild_hex: str = "", is_paused: bool = False) -> discord.File | None:
    uri, lpath = resolve_banner_media(theme, assets_dir=assets_dir, guild_hex=guild_hex, is_paused=is_paused)
    if lpath and uri.startswith("attachment://"):
        return discord.File(lpath, filename=os.path.basename(lpath))
    return None
