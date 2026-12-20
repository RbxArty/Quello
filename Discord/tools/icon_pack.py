# Copyright (c) 2026 Quello. All rights reserved.
"""Premium SVG badge icons for achievement banners.

A cohesive hand-authored set rendered as real vector art (gradients,
highlights, soft neon glow) through the resvg renderer. The banner
generator only needs draw_icon(key, px, accent, font_path).
"""
import os
import subprocess
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(HERE, "fonts", "InterVariable.ttf")
RESVG = os.environ.get("RESVG_BIN", "/tmp/resvg")

# shared gradient/filter scaffolding
_HEAD = """<svg width="512" height="512" viewBox="0 0 512 512" xmlns="http://www.w3.org/2000/svg">
<defs>
<linearGradient id="body" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff"/><stop offset="0.55" stop-color="#eef1fc"/><stop offset="1" stop-color="#b7c0e6"/>
</linearGradient>
<linearGradient id="acc" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{a1}"/><stop offset="1" stop-color="{a2}"/>
</linearGradient>
<linearGradient id="acc2" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{a2}"/><stop offset="1" stop-color="{a1}"/>
</linearGradient>
<radialGradient id="halo" cx="0.5" cy="0.45" r="0.55">
<stop offset="0" stop-color="{a1}" stop-opacity="{halo1}"/>
<stop offset="0.7" stop-color="{a1}" stop-opacity="{halo2}"/>
<stop offset="1" stop-color="{a1}" stop-opacity="0"/>
</radialGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%">
<feGaussianBlur stdDeviation="26"/>
</filter>
<filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
<feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="#0a0a18" flood-opacity="0.35"/>
</filter>
</defs>
<circle cx="256" cy="250" r="246" fill="url(#halo)"/>"""

_SPARK = "M0 -16C1.8 -4 4 -1.8 16 0C4 1.8 1.8 4 0 16C-1.8 4 -4 1.8 -16 0C-4 -1.8 -1.8 -4 0 -16z"


def _sparkles(a2):
    return (
        f'<path d="{_SPARK}" transform="translate(428 82) scale(0.62)" fill="{a2}" opacity="0.9"/>'
        f'<path d="{_SPARK}" transform="translate(98 424) scale(0.42)" fill="{a2}" opacity="0.65"/>'
    )


def _svg(a1, a2, body, halo=1.0):
    head = _HEAD.format(a1=a1, a2=a2, halo1=f"{0.20 * halo:.2f}", halo2=f"{0.07 * halo:.2f}")
    return head + f'<g filter="url(#soft)">{body}</g>' + _sparkles(a2) + "</svg>"


def _glow(shape):
    return f'<g filter="url(#glow)" opacity="0.5">{shape}</g>'


SVGS = {}

# 1. first_answer — sprout
SVGS["first_answer"] = _svg("#57d989", "#22c55e", _glow('<path d="M256 290v-110" stroke="#57d989" stroke-width="26" stroke-linecap="round" fill="none"/><ellipse cx="185" cy="180" rx="95" ry="48" transform="rotate(-35 185 180)" fill="url(#acc)"/><ellipse cx="327" cy="170" rx="95" ry="48" transform="rotate(35 327 170)" fill="url(#acc2)"/>') + '<path d="M132 306H380l-20 96c-4 20-30 30-104 30s-100-10-104-30z" fill="url(#body)"/><rect x="118" y="290" width="276" height="42" rx="20" fill="url(#body)"/><rect x="118" y="290" width="276" height="16" rx="8" fill="#ffffff" opacity="0.55"/><path d="M256 296V186" stroke="#3fbf7f" stroke-width="26" stroke-linecap="round" fill="none"/><ellipse cx="182" cy="180" rx="96" ry="50" transform="rotate(-35 182 180)" fill="url(#acc)"/><ellipse cx="330" cy="170" rx="96" ry="50" transform="rotate(35 330 170)" fill="url(#acc2)"/><ellipse cx="148" cy="168" rx="34" ry="14" transform="rotate(-35 148 168)" fill="#ffffff" opacity="0.45"/>')

# 2. getting_started — rocket
SVGS["getting_started"] = _svg("#8b5cf6", "#ec4899", _glow('<path d="M256 60c60 52 78 120 78 190v70H178v-70c0-70 18-138 78-190z" fill="#8b5cf6"/>') + '<path d="M256 60c60 52 78 120 78 190v70H178v-70c0-70 18-138 78-190z" fill="url(#body)"/><path d="M256 60c30 26 48 58 60 92H196c12-34 30-66 60-92z" fill="url(#acc)"/><circle cx="256" cy="204" r="42" fill="#141426"/><circle cx="256" cy="204" r="30" fill="url(#acc2)"/><circle cx="246" cy="194" r="10" fill="#ffffff" opacity="0.8"/><path d="M178 262l-46 78 62-16z" fill="url(#acc)"/><path d="M334 262l46 78-62-16z" fill="url(#acc2)"/><path d="M234 344h44l14 60c-22 14-50 14-72 0z" fill="#fb923c"/><path d="M246 344h20l8 40c-10 8-26 8-36 0z" fill="#fde68a"/>')

# 3. active_member — speech bubble
SVGS["active_member"] = _svg("#8b5cf6", "#ec4899", _glow('<path d="M76 96c0-22 18-40 40-40h280c22 0 40 18 40 40v190c0 22-18 40-40 40H210l-92 74 6-74h-8c-22 0-40-18-40-40z" fill="#8b5cf6"/>') + '<path d="M76 96c0-22 18-40 40-40h280c22 0 40 18 40 40v190c0 22-18 40-40 40H210l-92 74 6-74h-8c-22 0-40-18-40-40z" fill="url(#body)"/><circle cx="176" cy="191" r="24" fill="url(#acc)"/><circle cx="256" cy="191" r="24" fill="url(#acc2)"/><circle cx="336" cy="191" r="24" fill="url(#acc)"/><circle cx="169" cy="184" r="8" fill="#ffffff" opacity="0.7"/><circle cx="249" cy="184" r="8" fill="#ffffff" opacity="0.7"/><circle cx="329" cy="184" r="8" fill="#ffffff" opacity="0.7"/>')

# 4. community_voice — megaphone
SVGS["community_voice"] = _svg("#ec4899", "#f472b6", _glow('<ellipse cx="360" cy="200" rx="46" ry="100" fill="#ec4899"/><path d="M148 178 L314 128 V272 L148 322 Z" fill="#ec4899"/><path d="M420 130a110 110 0 0 1 0 140" stroke="#ec4899" stroke-width="24" fill="none" stroke-linecap="round"/>') + '<ellipse cx="360" cy="200" rx="46" ry="100" fill="url(#acc)"/><ellipse cx="360" cy="200" rx="30" ry="78" fill="#141426"/><path d="M148 178L314 128v144L148 322z" fill="url(#body)"/><path d="M148 178L314 128l8 24-166 50z" fill="#ffffff" opacity="0.55"/><rect x="112" y="186" width="44" height="128" rx="18" fill="url(#acc2)"/><rect x="176" y="292" width="40" height="98" rx="16" transform="rotate(18 196 341)" fill="url(#acc2)"/><path d="M428 120a128 128 0 0 1 0 160" stroke="url(#acc)" stroke-width="26" fill="none" stroke-linecap="round"/><path d="M476 84a186 186 0 0 1 0 232" stroke="url(#acc2)" stroke-width="22" fill="none" stroke-linecap="round" opacity="0.85"/>')

# 5. qotd_veteran — medal
SVGS["qotd_veteran"] = _svg("#fbbf24", "#f59e0b", _glow('<circle cx="256" cy="330" r="150" fill="#fbbf24"/><path d="M196 66h64v180l-32-28-32 28z" fill="#fbbf24"/><path d="M316 66h-64v180l32-28 32 28z" fill="#fbbf24"/>') + '<g transform="rotate(-10 228 150)"><path d="M196 66h64v186l-32-28-32 28z" fill="url(#acc)"/></g><g transform="rotate(10 284 150)"><path d="M252 66h64v186l-32-28-32 28z" fill="url(#acc2)"/></g><path d="M256 176l30 20-30 20-30-20z" fill="url(#acc)"/><circle cx="256" cy="330" r="146" fill="url(#body)"/><circle cx="256" cy="330" r="112" fill="#141426"/><path d="M256 238l34 70 77 11-56 54 14 78-69-37-69 37 14-78-56-54 77-11z" fill="url(#acc)"/><ellipse cx="204" cy="258" rx="28" ry="12" fill="#ffffff" opacity="0.35" transform="rotate(-30 204 258)"/>')

# 6. three_in_a_row — streak tiles
def _tiles():
    t = ""
    xs = (66, 196, 326)
    for i, x in enumerate(xs):
        if i < 2:
            t += f'<rect x="{x}" y="170" width="120" height="180" rx="34" fill="url(#body)"/>'
            t += f'<text x="{x + 60}" y="292" font-family="Inter Variable, Inter" font-weight="800" font-size="104" fill="#141426" text-anchor="middle">{i + 1}</text>'
        else:
            t += f'<rect x="{x}" y="170" width="120" height="180" rx="34" fill="url(#acc)"/>'
            t += f'<text x="{x + 60}" y="292" font-family="Inter Variable, Inter" font-weight="800" font-size="104" fill="#ffffff" text-anchor="middle">3</text>'
    t += '<path d="M96 408h320" stroke="url(#acc)" stroke-width="22" stroke-linecap="round"/>'
    return t
SVGS["three_in_a_row"] = _svg("#fb923c", "#f59e0b", _glow('<rect x="326" y="170" width="120" height="180" rx="34" fill="#fb923c"/><path d="M96 408h320" stroke="#fb923c" stroke-width="22" stroke-linecap="round"/>') + _tiles())

# 7. weekly_habit — calendar + check
SVGS["weekly_habit"] = _svg("#8b5cf6", "#a78bfa", _glow('<rect x="80" y="110" width="352" height="310" rx="44" fill="#8b5cf6"/>') + '<rect x="80" y="110" width="352" height="310" rx="44" fill="url(#body)"/><rect x="80" y="110" width="352" height="86" rx="44" fill="url(#acc)"/><rect x="80" y="160" width="352" height="36" fill="url(#acc)"/><rect x="136" y="70" width="38" height="80" rx="16" fill="#c7cdec"/><rect x="338" y="70" width="38" height="80" rx="16" fill="#c7cdec"/><path d="M168 300l62 62 116-124" stroke="url(#acc)" stroke-width="40" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

# 8. dedicated — dumbbell
SVGS["dedicated"] = _svg("#8b5cf6", "#6366f1", _glow('<rect x="60" y="200" width="80" height="180" rx="30" fill="#8b5cf6"/><rect x="372" y="200" width="80" height="180" rx="30" fill="#8b5cf6"/>') + '<rect x="140" y="240" width="232" height="72" rx="24" fill="url(#body)"/><rect x="44" y="150" width="110" height="280" rx="34" fill="url(#body)"/><rect x="358" y="150" width="110" height="280" rx="34" fill="url(#body)"/><rect x="20" y="200" width="60" height="180" rx="24" fill="url(#acc)"/><rect x="432" y="200" width="60" height="180" rx="24" fill="url(#acc)"/><rect x="60" y="170" width="24" height="40" rx="10" fill="#ffffff" opacity="0.5"/><rect x="374" y="170" width="24" height="40" rx="10" fill="#ffffff" opacity="0.5"/>')

# 9. unstoppable — flame
SVGS["unstoppable"] = _svg("#fb923c", "#ef4444", _glow('<path d="M256 60c60 80 130 130 130 230 0 90-58 152-130 152s-130-62-130-152c0-100 70-150 130-230z" fill="#fb923c"/>') + '<path d="M256 60c60 80 130 130 130 230 0 90-58 152-130 152s-130-62-130-152c0-100 70-150 130-230z" fill="url(#acc)"/><path d="M256 210c34 48 66 76 66 140 0 56-30 92-66 92s-66-36-66-92c0-64 32-92 66-140z" fill="#fbbf24"/><path d="M256 300c18 26 32 42 32 72 0 30-14 48-32 48s-32-18-32-48c0-30 14-46 32-72z" fill="url(#body)"/>')

# 10. long_term_member — crown
SVGS["long_term_member"] = _svg("#fbbf24", "#f59e0b", _glow('<path d="M96 150l100 92 60-140 60 140 100-92-44 240H140z" fill="#fbbf24"/><rect x="120" y="380" width="272" height="60" rx="24" fill="#fbbf24"/>') + '<path d="M96 150l100 92 60-140 60 140 100-92-40 236H136z" fill="url(#body)"/><path d="M196 242l60-140 60 140z" fill="url(#acc)"/><rect x="122" y="382" width="268" height="58" rx="24" fill="url(#acc)"/><circle cx="96" cy="140" r="26" fill="url(#acc2)"/><circle cx="416" cy="140" r="26" fill="url(#acc)"/><circle cx="256" cy="86" r="30" fill="url(#acc)"/><circle cx="256" cy="86" r="12" fill="#ffffff" opacity="0.7"/>')

# 11. early_bird — sunrise
SVGS["early_bird"] = _svg("#fbbf24", "#f59e0b", _glow('<path d="M136 320a120 120 0 0 1 240 0z" fill="#fbbf24"/><path d="M256 96v70M136 150l50 50M376 150l-50 50" stroke="#fbbf24" stroke-width="26" stroke-linecap="round"/>') + '<path d="M136 320a120 120 0 0 1 240 0z" fill="url(#acc)"/><path d="M256 88v74M128 146l52 52M384 146l-52 52M96 256h56M404 256h-56" stroke="url(#acc2)" stroke-width="26" stroke-linecap="round"/><rect x="64" y="330" width="384" height="42" rx="21" fill="url(#body)"/><rect x="64" y="330" width="384" height="18" rx="9" fill="#ffffff" opacity="0.5"/>')

# 12. quick_thinker — thought bubble + bolt
SVGS["quick_thinker"] = _svg("#8b5cf6", "#ec4899", _glow('<ellipse cx="256" cy="200" rx="170" ry="120" fill="#8b5cf6"/><circle cx="120" cy="350" r="34" fill="#8b5cf6"/><circle cx="84" cy="410" r="22" fill="#8b5cf6"/>') + '<ellipse cx="256" cy="196" rx="172" ry="122" fill="url(#body)"/><circle cx="122" cy="352" r="34" fill="url(#body)"/><circle cx="84" cy="414" r="22" fill="url(#body)"/><ellipse cx="256" cy="150" rx="120" ry="60" fill="#ffffff" opacity="0.55"/><path d="M282 118l-52 92h44l-30 84 76-108h-48l34-68z" fill="url(#acc)"/>')

# 13. explorer — compass
SVGS["explorer"] = _svg("#5885ff", "#38bdf8", _glow('<circle cx="256" cy="256" r="190" fill="#5885ff"/>') + '<circle cx="256" cy="256" r="196" fill="url(#body)"/><circle cx="256" cy="256" r="160" fill="#141426" stroke="url(#acc)" stroke-opacity="0.4" stroke-width="6"/><path d="M356 156l-60 160-140 40 60-160z" fill="url(#body)"/><path d="M356 156l-60 160-70-20z" fill="url(#acc)"/><path d="M156 356l70-20-20-70z" fill="url(#acc2)" opacity="0.9"/><circle cx="256" cy="256" r="26" fill="url(#body)"/><circle cx="256" cy="256" r="10" fill="#ec4899"/>')

# 14. night_owl — owl
SVGS["night_owl"] = _svg("#8b5cf6", "#6366f1", _glow('<path d="M158 118l52-34 22 46z" fill="#8b5cf6"/><path d="M354 118l-52-34-22 46z" fill="#8b5cf6"/><ellipse cx="256" cy="296" rx="178" ry="180" fill="#8b5cf6"/>') + '<path d="M162 112l50-32 24 48z" fill="url(#acc)"/><path d="M350 112l-50-32-24 48z" fill="url(#acc2)"/><ellipse cx="256" cy="296" rx="178" ry="180" fill="url(#body)"/><ellipse cx="256" cy="316" rx="120" ry="150" fill="url(#acc)" opacity="0.14"/><path d="M236 306q20 24 40 0M236 344q20 24 40 0" stroke="#c7cdec" stroke-width="12" fill="none" stroke-linecap="round"/><path d="M256 240l-34 40 34 40 34-40z" fill="#fbbf24"/><path d="M256 320c0 34-10 52-10 52M256 320c0 34 10 52 10 52" stroke="#f59e0b" stroke-width="16" fill="none" stroke-linecap="round"/><circle cx="196" cy="228" r="62" fill="#ffffff"/><circle cx="316" cy="228" r="62" fill="#ffffff"/><circle cx="196" cy="228" r="42" fill="#141426"/><circle cx="316" cy="228" r="42" fill="#141426"/><circle cx="208" cy="214" r="13" fill="#ffffff" opacity="0.9"/><circle cx="328" cy="214" r="13" fill="#ffffff" opacity="0.9"/><path d="M196 286l-20 14M316 286l20 14" stroke="#c7cdec" stroke-width="14" stroke-linecap="round"/><path d="M150 260q-18 60 20 112" stroke="#c7cdec" stroke-width="20" fill="none" stroke-linecap="round"/><path d="M362 260q18 60-20 112" stroke="#c7cdec" stroke-width="20" fill="none" stroke-linecap="round"/><path d="M212 372q22 16 44 0 22 16 44 0" stroke="#c7cdec" stroke-width="10" fill="none" stroke-linecap="round"/>')

# 15-17. numbered badges
def _badge(num, a1, a2):
    body = _glow(f'<rect x="76" y="76" width="360" height="360" rx="96" fill="{a1}"/>') + (
        f'<rect x="76" y="76" width="360" height="360" rx="96" fill="url(#acc)"/>'
        f'<rect x="76" y="76" width="360" height="150" rx="96" fill="#ffffff" opacity="0.14"/>'
        f'<text x="256" y="330" font-family="Inter Variable, Inter" font-weight="800" font-size="{170 if len(num) <= 2 else 136}" fill="url(#body)" text-anchor="middle">{num}</text>'
        
    )
    return _svg(a1, a2, body)

SVGS["hundred_answers"] = _badge("100", "#8b5cf6", "#ec4899")
SVGS["365_answers"] = _badge("365", "#3b82f6", "#38bdf8")
SVGS["fifty_different_qotds"] = _badge("50", "#ec4899", "#f472b6")

# 18. ten_achievements — trophy
SVGS["ten_achievements"] = _svg("#fbbf24", "#f59e0b", _glow('<path d="M150 96h212v110c0 80-45 130-106 130s-106-50-106-130z" fill="#fbbf24"/><path d="M150 120h-42c-10 0-16 7-16 16v4c0 46 26 72 66 78" stroke="#fbbf24" stroke-width="16" fill="none"/><path d="M362 120h42c10 0 16 7 16 16v4c0-46-26 72-66 78" stroke="#fbbf24" stroke-width="16" fill="none"/>') + '<path d="M150 96h212v110c0 80-45 130-106 130s-106-50-106-130z" fill="url(#body)"/><path d="M150 96h212v54H150z" fill="url(#acc)"/><path d="M150 120h-42c-10 0-16 7-16 16v4c0 46 26 72 66 78" stroke="url(#acc2)" stroke-width="16" fill="none" stroke-linecap="round"/><path d="M362 120h42c10 0 16 7 16 16v4c0 46-26 72-66 78" stroke="url(#acc)" stroke-width="16" fill="none" stroke-linecap="round"/><path d="M256 128l26 52 58 8-42 41 10 57-52-28-52 28 10-57-42-41 58-8z" fill="url(#acc2)"/><path d="M238 332h36l10 56h-56z" fill="url(#acc2)"/><rect x="196" y="388" width="120" height="32" rx="14" fill="url(#acc)"/><rect x="178" y="420" width="156" height="26" rx="13" fill="url(#acc2)"/><ellipse cx="180" cy="130" rx="18" ry="40" fill="#ffffff" opacity="0.45" transform="rotate(12 180 130)"/>')

# 19. _lock — padlock
SVGS["_lock"] = _svg("#c7cdec", "#a5b0d6", '<path d="M176 210v-44a80 80 0 0 1 160 0v44" stroke="url(#body)" stroke-width="36" fill="none" stroke-linecap="round"/><rect x="136" y="204" width="240" height="210" rx="44" fill="url(#body)"/><rect x="136" y="204" width="240" height="64" rx="44" fill="#ffffff" opacity="0.5"/><circle cx="256" cy="292" r="28" fill="#141426"/><rect x="246" y="300" width="20" height="60" rx="10" fill="#141426"/>')


def draw_icon(key, px, accent=None, font_path=None, ss=4):
    """Render the badge glyph for `key` at px x px via resvg."""
    svg = SVGS.get(key)
    if svg is None:
        raise KeyError(f"No custom icon for {key!r}")
    px = int(px)
    with tempfile.TemporaryDirectory() as td:
        svg_path = os.path.join(td, "icon.svg")
        with open(svg_path, "w", encoding="utf-8") as handle:
            handle.write(svg)
        out = os.path.join(td, "icon.png")
        cmd = [RESVG, "--use-font-file", FONT_PATH, "-w", str(px), "-h", str(px), svg_path, out]
        subprocess.run(cmd, check=True, capture_output=True)
        return Image.open(out).convert("RGBA")


# Per-icon halo strength (1.0 = default; lower for icons whose glow floods them).
_HALO_STRENGTH = {"night_owl": 0.55, "unstoppable": 0.6}
import re as _re

for _key, _mult in _HALO_STRENGTH.items():
    SVGS[_key] = _re.sub(
        r'(id="halo"[\s\S]*?stop-opacity=")([\d.]+)(")',
        lambda _m, _k=_mult: _m.group(1) + f"{float(_m.group(2)) * _k:.2f}" + _m.group(3),
        SVGS[_key],
    )
