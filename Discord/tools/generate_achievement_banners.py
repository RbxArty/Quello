# Copyright (c) 2026 Quello. All rights reserved.
"""Generate achievement banner PNGs for the Quello website and unlock DMs.

Self-contained: run from the repo root (or anywhere) with Pillow installed.

    python tools/generate_achievement_banners.py

Writes assets/achievements/<key>.png        (unlocked, full colour)
   and assets/achievements/<key>-locked.png  (not yet unlocked, dimmed)

Style: 1160x352 dark banner, violet base glow with a per-rarity accent,
rounded corners, custom-drawn icon badge (see icon_pack.py), Inter
variable font (bundled). The font lives in tools/fonts, nothing is
downloaded.
"""
import os
import random
import zlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from icon_pack import draw_icon

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(HERE, "fonts", "InterVariable.ttf")
OUT_DIR = os.path.join(os.path.dirname(HERE), "assets", "achievements")
LOCK_TINT = (158, 164, 184)  # neutral, rarity-independent tint for the lock glyph

W, H = 1160, 352          # final size
S = 2                     # supersampling factor (draw at 2x, downscale)
CW, CH = W * S, H * S
RADIUS = 18 * S
SEED_BASE = 1337

# rarity -> accent colour
RARITY_COLORS = {
    "common":    (154, 164, 184),
    "uncommon":  (87, 217, 142),
    "rare":      (88, 133, 255),
    "epic":      (168, 85, 247),
    "legendary": (245, 185, 66),
}
SPECIAL_COLOR = (139, 92, 246)          # pending "special" achievements
LOCKED_COLOR = (86, 92, 110)
BASE_GLOW = (123, 92, 255)              # the violet glow from the reference banner

# achievement key -> custom badge glyph. The glyphs themselves live in
# icon_pack.py and are drawn in code (tinted to each rarity's accent
# colour), so there is no longer an external icon file to override here.

RARITY_LABELS = {
    "common": "COMMON", "uncommon": "UNCOMMON", "rare": "RARE",
    "epic": "EPIC", "legendary": "LEGENDARY", "special": "SPECIAL",
    "locked": "LOCKED",
}

# Short showcase lines shown on the banner itself (English, language-neutral).
BLURBS = {
    "first_answer":        "Answer your very first Question of the Day.",
    "getting_started":     "Five answers in — you are on your way.",
    "active_member":       "25 QOTDs answered and counting.",
    "community_voice":     "100 answers — a true voice of the community.",
    "qotd_veteran":        "500 answers. A living legend of QOTD.",
    "three_in_a_row":      "Three days in a row — the streak begins.",
    "weekly_habit":        "Seven straight days of daily answers.",
    "dedicated":           "Fourteen days of quiet dedication.",
    "unstoppable":         "30 days without missing a beat.",
    "long_term_member":    "100 days of an unbroken streak.",
    "early_bird":          "Catch the morning: 04:00 - 11:59 server time.",
    "quick_thinker":       "Strike within 10 minutes of the post.",
    "explorer":            "Answer QOTDs on 5 different servers.",
    "night_owl":           "Own the night: 23:00 - 03:59 server time.",
    "hundred_answers":     "A full century of answers.",
    "365_answers":         "A whole year, one answer at a time.",
    "fifty_different_qotds": "Fifty different questions answered.",
    "ten_achievements":    "Ten achievements, one journey.",
}

# The achievement definitions mirror achievement_catalog.py (kept in sync by hand).
ACHIEVEMENTS = [
    ("first_answer",         "First Answer",          "common"),
    ("getting_started",      "Getting Started",      "common"),
    ("active_member",        "Active Member",         "uncommon"),
    ("community_voice",      "Community Voice",       "rare"),
    ("qotd_veteran",         "QOTD Veteran",          "legendary"),
    ("three_in_a_row",       "Three in a Row",       "common"),
    ("weekly_habit",         "Weekly Habit",         "uncommon"),
    ("dedicated",            "Dedicated",             "rare"),
    ("unstoppable",          "Unstoppable",           "epic"),
    ("long_term_member",     "Long-Term Member",      "legendary"),
    ("early_bird",           "Early Bird",            "uncommon"),
    ("quick_thinker",        "Quick Thinker",         "rare"),
    ("explorer",             "Explorer",              "rare"),
    ("night_owl",            "Night Owl",             "uncommon"),
    ("hundred_answers",      "100 Answers",            "uncommon"),
    ("365_answers",          "365 Answers",            "epic"),
    ("fifty_different_qotds", "50 Different QOTDs",  "rare"),
    ("ten_achievements",     "10 Achievements Unlocked", "epic"),
]

TITLES = {  # short display names used on the banner itself
    "ten_achievements": "Achievement Hunter",
    "fifty_different_qotds": "50 Different QOTDs",
    "hundred_answers": "100 Answers",
    "365_answers": "365 Answers",
    "long_term_member": "Long-Term Member",
}


# ---------------------------------------------------------------- helpers
def font(size, weight=400):
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([14, weight])  # [opsz, wght]
    except Exception:
        try:
            f.set_variation_by_name({400: "Regular", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}[weight])
        except Exception:
            pass
    return f


def radial_mask(size, invert=False):
    """Greyscale mask: bright at the centre, fading to black at the edges."""
    m = Image.radial_gradient("L").resize(size, Image.LANCZOS)
    return m.point(lambda v: 255 - v) if not invert else m


def glow_layer(size, color, center, radius, peak_alpha):
    """Soft radial glow: colour visible near `center`, fading out at `radius`."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    mask = radial_mask(size).point(lambda v: int(v * peak_alpha / 255))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color + (255,))
    layer.putalpha(Image.composite(mask, Image.new("L", size, 0), layer.split()[3]))
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.08))


def streak_layer(size, color, alpha, angle, width, offset_y):
    """Diagonal light streak across the banner."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    long = int(size[0] * 2.2)
    band = Image.new("RGBA", (long, width), color + (alpha,))
    band = band.filter(ImageFilter.GaussianBlur(width // 6))
    layer.alpha_composite(band, (-long // 4, size[1] // 2 + offset_y))
    return layer.rotate(angle, center=(size[0] // 2, size[1] // 2), resample=Image.BICUBIC)


def letterspaced(draw_or_image, xy, text, fnt, fill, tracking):
    """Draw text with manual letter spacing; returns end x."""
    if isinstance(draw_or_image, Image.Image):
        d = ImageDraw.Draw(draw_or_image)
    else:
        d = draw_or_image
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return x


def rounded_base(color_bg_top, color_bg_bottom, accent):
    """Banner base: vertical gradient + vignette + top sheen + hairline border."""
    base = Image.new("RGBA", (CW, CH), (0, 0, 0, 255))
    grad = Image.new("L", (1, CH))
    for y in range(CH):
        t = y / (CH - 1)
        grad.putpixel((0, y), int(t * 255))
    grad = grad.resize((CW, CH))
    top = Image.new("RGBA", (CW, CH), color_bg_top + (255,))
    bottom = Image.new("RGBA", (CW, CH), color_bg_bottom + (255,))
    base = Image.composite(bottom, top, grad)

    # top sheen: subtle horizontal light near the top edge
    sheen = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheen)
    d.rectangle([0, 0, CW, CH // 5], fill=(255, 255, 255, 8))
    sheen = sheen.filter(ImageFilter.GaussianBlur(30 * S))
    base.alpha_composite(sheen)

    # vignette: darken the very corners
    vin = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dv = ImageDraw.Draw(vin)
    m = CH // 7
    dv.rounded_rectangle([-m, -m, CW + m, CH + m], radius=RADIUS + m, outline=(0, 0, 0, 90), width=m)
    vin = vin.filter(ImageFilter.GaussianBlur(m // 2))
    base.alpha_composite(vin)
    return base


def crop_rounded(img, radius):
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, CW, CH], radius=radius, fill=255)
    out = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


# ---------------------------------------------------------------- banner
def make_banner(key, title, rarity, locked=False):
    accent = LOCKED_COLOR if locked else (
        SPECIAL_COLOR if rarity == "special" else RARITY_COLORS[rarity])
    glow_boost = 0.32 if locked else 1.0
    rng = random.Random(zlib.crc32(key.encode()) + SEED_BASE)

    base = rounded_base((6, 6, 15), (13, 13, 32), accent)

    # glows: violet base on the left/centre, rarity accent on the right
    base.alpha_composite(glow_layer((CW, CH), BASE_GLOW, (int(CW * 0.30), int(CH * 0.55)), int(CH * 0.95), int(46 * glow_boost)))
    base.alpha_composite(glow_layer((CW, CH), accent, (int(CW * 0.80), int(CH * 0.50)), int(CH * 0.85), int(80 * glow_boost)))

    # diagonal light streaks
    base.alpha_composite(streak_layer((CW, CH), (255, 255, 255), int(14 * glow_boost), 28, int(26 * S), -60 * S))
    base.alpha_composite(streak_layer((CW, CH), accent, int(20 * glow_boost), 28, int(16 * S), 40 * S))

    # star particles
    d = ImageDraw.Draw(base)
    for _ in range(46):
        x, y = rng.randrange(CW), rng.randrange(CH)
        r = rng.choice([1, 1, 2, 2, 3]) * S
        col = rng.choice([(255, 255, 255), accent])
        a = rng.randrange(20, 90)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(a * (0.5 if locked else 1.0)),))

    # big watermark icon on the right
    icon = draw_icon(key, 380 * S, accent, font_path=FONT_PATH)
    wm = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    wm.alpha_composite(icon, (CW - 330 * S, -30 * S))
    wm.putalpha(wm.split()[3].point(lambda v: int(v * (0.10 if locked else 0.16))))
    base.alpha_composite(wm)

    # ---- icon badge (rounded square with accent border + glow)
    badge = 148 * S
    bx, by = 64 * S, (CH - badge) // 2
    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [bx - 8 * S, by - 8 * S, bx + badge + 8 * S, by + badge + 8 * S],
        radius=34 * S, fill=accent + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(18 * S)).point(lambda v: v)
    glow.putalpha(glow.split()[3].point(lambda v: int(v * (0.35 if locked else 0.75))))
    base.alpha_composite(glow)

    d = ImageDraw.Draw(base)
    d.rounded_rectangle([bx, by, bx + badge, by + badge], radius=30 * S,
                        fill=(20, 20, 38, 235), outline=accent + (200,), width=3 * S)
    # inner translucent accent wash
    wash = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(wash).rounded_rectangle([bx, by, bx + badge, by + badge], radius=30 * S, fill=accent + (36,))
    base.alpha_composite(wash)

    big_icon = draw_icon(key, 100 * S, accent, font_path=FONT_PATH)
    if locked:
        big_icon = big_icon.convert("LA").convert("RGBA")
    base.alpha_composite(big_icon, (bx + (badge - 100 * S) // 2, by + (badge - 100 * S) // 2))

    if locked:  # small padlock in the badge corner
        lock = draw_icon("_lock", 46 * S, LOCK_TINT)
        base.alpha_composite(lock, (bx + badge - 52 * S, by + badge - 52 * S))

    # ---- text
    title_x = bx + badge + 56 * S
    ey_y = 66 * S
    t_y = 172 * S
    r_y = 252 * S

    if locked:
        c_eyebrow, c_title, c_rarity = (150, 156, 170, 160), (152, 158, 173, 255), (255, 255, 255, 255)
        c_blurb = (163, 169, 190, 150)
    else:
        c_eyebrow, c_title, c_rarity = (203, 208, 230, 175), (245, 246, 250, 255), (255, 255, 255, 255)
        c_blurb = (206, 211, 233, 170)

    # eyebrow: "QUELLO · ACHIEVEMENT"
    letterspaced(d, (title_x, ey_y), "QUELLO  ·  ACHIEVEMENT", font(19 * S, 600), c_eyebrow, 5 * S)

    # main title (auto-shrink to fit)
    size = 58 * S
    max_w = CW - title_x - 40 * S
    while size > 30 * S:
        f = font(size, 800)
        if d.textlength(title, font=f) <= max_w:
            break
        size -= 2 * S
    d.text((title_x, t_y), title, font=f, fill=c_title, anchor="lm")

    # rarity line
    label = "LOCKED" if locked else RARITY_LABELS[rarity]
    letterspaced(d, (title_x, r_y), label, font(23 * S, 700), c_rarity, 7 * S)

    # short showcase blurb under the rarity line
    blurb = BLURBS.get(key, "")
    if blurb:
        size = 19 * S
        max_w = CW - title_x - 70 * S
        while size > 13 * S and d.textlength(blurb, font=font(size, 500)) > max_w:
            size -= 1 * S
        d.text((title_x, r_y + 40 * S), blurb, font=font(size, 500), fill=c_blurb, anchor="lm")

    # ---- finish: hairline border + rounded corners + downscale
    d2 = ImageDraw.Draw(base)
    d2.rounded_rectangle([1 * S, 1 * S, CW - 2 * S, CH - 2 * S], radius=RADIUS,
                         outline=accent + (70 if locked else 120,), width=1 * S)

    img = crop_rounded(base, RADIUS).resize((W, H), Image.LANCZOS)
    return img


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for key, name, rarity in ACHIEVEMENTS:
        title = TITLES.get(key, name)
        make_banner(key, title, rarity, locked=False).save(
            os.path.join(OUT_DIR, key + ".png"), optimize=True)
        make_banner(key, title, rarity, locked=True).save(
            os.path.join(OUT_DIR, key + "-locked.png"), optimize=True)
        print("generated", key)
    print("done ->", OUT_DIR)


if __name__ == "__main__":
    main()
