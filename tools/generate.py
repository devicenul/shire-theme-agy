#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for The Shire (shire-theme-agy) Antigravity theme plugin.

Outputs:
  - themes/shire-light.json
  - themes/shire-dark.json
  - assets/shire-light-home.svg
  - assets/shire-light-chat.svg
  - assets/shire-dark-home.svg
  - assets/shire-dark-chat.svg

Also validates WCAG 2.1 contrast ratios, XML well-formedness, forbidden tokens,
and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DAY = ROOT / "tools" / "source" / "shire-day-base.jpg"
SRC_NIGHT = ROOT / "tools" / "source" / "shire-night-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_LIGHT = {
    "id": "shire-light",
    "label": "The Shire",
    "mode": "light",
    "seeds": {
        "background": "#f7f4ec",
        "foreground": "#1f291e",
        "primary": "#2d6a3e",
        "primaryForeground": "#f9f7f2",
        "codeForeground": "#7a4a0c",
        "sidebar": "#efebe0",
        "card": "#f2eee4",
        "homeGlow": "#78b85a26",
        "border": "#3c4a351f",
        "cardBorder": "#3c4a3529",
        "link": "#1a5d8f",
        "success": "#236b3b",
        "warning": "#995c00",
        "error": "#b8322a",
        "sidebarStrong": "#e6e0d2",
        "cardStrong": "#ebe6d9",
        "borderStrong": "#2f3d2945",
        "cardBorderStrong": "#2f3d2954",
    },
    "syntax": {
        "comment": "#5e6b58",
        "punctuation": "#556150",
        "property": "#1a5d8f",
        "deleted": "#b8322a",
        "inserted": "#236b3b",
        "tag": "#2d6a3e",
        "constant": "#8c4f0a",
        "number": "#995c00",
        "string": "#2b6b3f",
        "attrName": "#7a4a0c",
        "builtin": "#1d6473",
        "operator": "#6e4b2a",
        "variable": "#1f291e",
        "attrValue": "#2b6b3f",
        "keyword": "#6e3c85",
        "function": "#1f5a8a",
        "className": "#7a4a0c",
        "regex": "#a13558",
    },
    "wallpapers": {
        "home": {
            "src": "assets/shire-light-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/shire-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.46,
        },
    },
}

THEME_DARK = {
    "id": "shire-dark",
    "label": "The Shire",
    "mode": "dark",
    "seeds": {
        "background": "#0d1514",
        "foreground": "#e5ece8",
        "primary": "#e89b3c",
        "primaryForeground": "#120d06",
        "codeForeground": "#f2cf7e",
        "sidebar": "#111c1b",
        "card": "#162321",
        "homeGlow": "#e89b3c28",
        "border": "#a4c4b41f",
        "cardBorder": "#a4c4b429",
        "link": "#86c1eb",
        "success": "#74cc92",
        "warning": "#f0b854",
        "error": "#f07167",
        "sidebarStrong": "#09100f",
        "cardStrong": "#1c2c29",
        "borderStrong": "#b8d8c845",
        "cardBorderStrong": "#c4e2d454",
    },
    "syntax": {
        "comment": "#7f968a",
        "punctuation": "#9cb0a5",
        "property": "#86c1eb",
        "deleted": "#f07167",
        "inserted": "#74cc92",
        "tag": "#e89b3c",
        "constant": "#f0b854",
        "number": "#f2a65a",
        "string": "#8fd19e",
        "attrName": "#e5c37a",
        "builtin": "#7ac8d4",
        "operator": "#d4a46e",
        "variable": "#e5ece8",
        "attrValue": "#8fd19e",
        "keyword": "#c79ee8",
        "function": "#f0a956",
        "className": "#f2cf7e",
        "regex": "#e388a2",
    },
    "wallpapers": {
        "home": {
            "src": "assets/shire-dark-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/shire-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.74,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
        ("syntax.comment / background", syntax["comment"], seeds["background"], 3.0),
        ("syntax.comment / card", syntax["comment"], seeds["card"], 3.0),
    ]
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_chimney_smoke(is_dark: bool) -> str:
    """Occasional, pseudo-random puffs of woodsmoke drifting from the 5 Hobbit-hole chimneys."""
    chimneys = [
        # (x, y, scale, cycle_s, delay_s, drift_cls, puff_count)
        (38, 358, 1.05, 23.9, -2.3, "smoke-puff-a", 3),
        (432, 392, 0.78, 31.3, -14.7, "smoke-puff-b", 2),
        (576, 412, 0.64, 37.1, -26.5, "smoke-puff-c", 2),
        (934, 456, 0.72, 29.7, -8.4, "smoke-puff-b", 3),
        (1054, 438, 1.15, 19.3, -11.9, "smoke-puff-a", 3),
    ]
    fill = "#bcccd9" if is_dark else "#f8fafc"
    base_op = "0.45" if is_dark else "0.66"
    parts = []
    for idx, (cx, cy, sc, dur, delay, cls, count) in enumerate(chimneys):
        puffs = []
        for p in range(count):
            p_delay = delay - (p * (1.35 + (idx % 3) * 0.35))
            r = 5.2 + p * 1.25
            puffs.append(
                f'<circle cx="0" cy="0" r="{r:.1f}" fill="{fill}" class="{cls}" '
                f'style="animation-duration:{dur:.1f}s;animation-delay:{p_delay:.2f}s"/>'
            )
        parts.append(
            f'<g transform="translate({cx},{cy}) scale({sc:.2f})" opacity="{base_op}">'
            + "".join(puffs)
            + "</g>"
        )
    return "\n      ".join(parts)


def build_twinkling_stars() -> str:
    """Scattered pinprick stars across the cloudless Shire night sky."""
    stars = [
        (58, 42, 1.2, 4.3, -0.5), (122, 86, 1.0, 5.7, -2.1), (186, 34, 1.3, 6.2, -4.0),
        (248, 118, 0.9, 4.9, -1.4), (305, 62, 1.1, 7.1, -3.2), (368, 28, 1.4, 5.3, -0.8),
        (422, 95, 1.0, 6.5, -5.1), (478, 52, 1.2, 4.7, -2.6), (534, 148, 0.9, 5.9, -1.1),
        (590, 38, 1.3, 6.8, -3.9), (642, 108, 1.0, 4.5, -2.0), (698, 66, 1.1, 7.4, -4.7),
        (752, 26, 1.2, 5.1, -1.8), (804, 134, 0.9, 6.0, -3.5), (846, 78, 1.1, 4.8, -0.3),
        (1038, 46, 1.3, 5.6, -2.9), (1094, 112, 1.0, 6.7, -4.2), (1148, 36, 1.2, 4.4, -1.6),
        (1204, 88, 1.1, 7.0, -5.5), (1262, 54, 1.3, 5.2, -0.9), (1308, 128, 0.9, 6.3, -3.1),
        (88, 168, 0.9, 5.8, -2.4), (218, 186, 1.0, 6.4, -4.5), (392, 178, 0.9, 5.0, -1.3),
        (556, 214, 0.85, 6.9, -3.7), (724, 198, 0.95, 4.6, -0.7), (1012, 206, 0.9, 5.4, -2.8),
        (1176, 192, 1.0, 6.1, -4.9), (1288, 224, 0.85, 4.9, -1.5),
    ]
    out = []
    for x, y, r, dur, delay in stars:
        out.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eef5ff" class="star-twinkle" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
    return "\n      ".join(out)


def build_hearth_windows() -> str:
    """Warm, pseudo-randomly flickering fireplace light glowing from all 9 round Hobbit-hole windows."""
    windows = [
        # (cx, cy, r_glass, r_halo, dur, delay, cls)
        (110, 456, 8.5, 28, 4.3, -0.7, "hearth-a"),
        (206, 456, 8.5, 28, 6.7, -4.1, "hearth-b"),
        (356, 460, 7.0, 22, 5.9, -2.3, "hearth-c"),
        (424, 460, 7.0, 22, 8.3, -5.8, "hearth-a"),
        (582, 465, 5.5, 18, 7.1, -1.4, "hearth-b"),
        (856, 562, 8.5, 28, 3.7, -2.9, "hearth-c"),
        (924, 565, 8.5, 28, 6.1, -0.3, "hearth-a"),
        (1064, 582, 12.0, 42, 5.3, -3.6, "hearth-b"),
        (1216, 596, 13.0, 46, 7.9, -6.2, "hearth-c"),
    ]
    out = []
    for cx, cy, rg, rh, dur, delay, cls in windows:
        out.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#hearthHalo)" filter="url(#blurGlow)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rg:.1f}" fill="url(#hearthCore)" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_butterflies() -> str:
    """Very, very tiny butterflies flitting gently between garden flower patches (Light mode)."""
    # (x, y, color, path_cls, dur, delay)
    flies = [
        (96, 468, "#fde047", "bfly-a", 15.0, -2.0),
        (228, 456, "#fed7aa", "bfly-b", 18.5, -7.5),
        (742, 572, "#fef08a", "bfly-a", 16.5, -11.0),
        (964, 588, "#bae6fd", "bfly-b", 20.0, -4.5),
        (1196, 658, "#fbcfe8", "bfly-a", 17.0, -9.0),
    ]
    out = []
    for x, y, col, cls, dur, delay in flies:
        out.append(
            f'<g transform="translate({x},{y})">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<g class="wing-flap" style="animation-delay:{delay:.1f}s">'
            f'<ellipse cx="-1.6" cy="0" rx="1.8" ry="1.05" fill="{col}" opacity="0.92" transform="rotate(-18 -1.6 0)"/>'
            f'<ellipse cx="1.6" cy="0" rx="1.8" ry="1.05" fill="{col}" opacity="0.92" transform="rotate(18 1.6 0)"/>'
            f"</g></g></g>"
        )
    return "\n      ".join(out)


def build_firework(fx: int, fy: int, top_y: int, delay_s: float, c1: str, c2: str, c3: str, is_dark: bool) -> str:
    """A single stray firework popping up from behind the hill crest and bursting into curved spark trails."""
    dy = top_y - fy  # negative rise distance
    op = "0.96" if is_dark else "0.82"
    # Curved drooping willow/chrysanthemum spark trails + glowing ember tips
    arcs = [
        # (ctrl_x, ctrl_y, end_x, end_y, color)
        (2, -16, 4, -24, c1),
        (12, -15, 20, -14, c2),
        (18, -6, 26, 2, c3),
        (16, 6, 22, 18, c1),
        (6, 12, 9, 25, c2),
        (-6, 12, -11, 24, c3),
        (-16, 5, -24, 15, c1),
        (-18, -7, -25, -2, c2),
        (-11, -15, -18, -16, c3),
        (-3, -15, -6, -22, "#fff8d6"),
        (9, -8, 14, -4, "#fff8d6"),
        (-9, -6, -15, 2, "#fff8d6"),
    ]
    trails = []
    for cx, cy, ex, ey, sc in arcs:
        trails.append(
            f'<path d="M 0 0 Q {cx} {cy} {ex} {ey}" fill="none" stroke="{sc}" '
            f'stroke-width="1.2" stroke-linecap="round" stroke-dasharray="1.5 3.2" opacity="0.82"/>'
            f'<circle cx="{ex}" cy="{ey}" r="1.45" fill="{sc}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="0.95" fill="#fffbe6" opacity="0.85"/>'
        )
    rays = "\n          ".join(trails)
    return f"""
      <g opacity="{op}" style="mix-blend-mode:screen">
        <!-- Ascending spark streak from Gandalf's cart behind the hill -->
        <g transform="translate({fx},{fy})">
          <g class="fw-rise" style="animation-delay:{delay_s:.1f}s;--fw-dy:{dy}px">
            <line x1="0" y1="0" x2="-3" y2="16" stroke="#ffd86b" stroke-width="1.6" stroke-linecap="round" filter="url(#blurTight)"/>
            <circle cx="0" cy="0" r="2.1" fill="#fff7d6"/>
          </g>
        </g>
        <!-- Sky burst of curved spark trails -->
        <g transform="translate({fx + 10},{top_y})">
          <g class="fw-burst" style="animation-delay:{delay_s:.1f}s">
            <circle cx="0" cy="0" r="28" fill="url(#fwGlow)" filter="url(#blurGlow)"/>
            <g filter="url(#blurTight)">
              {rays}
            </g>
            <circle cx="0" cy="0" r="3.4" fill="#fffbe6" filter="url(#blurTight)"/>
          </g>
        </g>
      </g>"""


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    y_shift = -48 if surface == "home" else 0

    smoke_xml = build_chimney_smoke(is_dark)
    stars_xml = build_twinkling_stars() if is_dark else ""
    hearth_xml = build_hearth_windows() if is_dark else ""
    butterflies_xml = "" if is_dark else build_butterflies()

    # Two rare stray fireworks popping off from Gandalf's cart behind the hill crest
    # Cycle is 90s; firework 1 launches at ~18% (cart near x=505, hill crest y=306)
    # Firework 2 launches at ~66% (cart near x=815, hill crest y=334)
    fw1 = build_firework(505, 310, 138, -74.0, "#ffd86b", "#6ee7b7", "#ff8a4c", is_dark)
    fw2 = build_firework(815, 338, 162, -31.0, "#ffe082", "#f472b6", "#7dd3fc", is_dark)

    base_bg = "#0d1514" if is_dark else "#f7f4ec"
    hat_body = "#637286" if is_dark else "#555f6e"
    hat_shadow = "#445163" if is_dark else "#3e4654"
    hat_rim = "#a8c0dc" if is_dark else "#8c96a6"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    # Surface-specific fade / readability glaze
    if surface == "home":
        extra_fade = (
            '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
        )
    else:
        extra_fade = (
            '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        )

    # Day clouds vs Night moon halo + stars + cool moonlight terrain glaze
    if is_dark:
        sky_fx = f"""
    <!-- 2. Cool Moonlit Terrain Glaze (pulls foreground into serene midnight tones before hearth glows) -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightTerrainGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Cloudless Starlit Sky: Moon Halo & Twinkling Stars -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      <circle cx="932" cy="154" r="105" fill="url(#moonHaloGrad)" class="moon-halo" filter="url(#blurSoft)"/>
      {stars_xml}
    </g>"""
        terrain_fx = f"""
    <!-- 6. Warm Flickering Fireplace Glow in Hobbit Windows -->
    <g id="hearth-windows" style="mix-blend-mode:screen">
      {hearth_xml}
    </g>"""
    else:
        sky_fx = """
    <!-- 2. Sparse Happy Floating Clouds across the Clear Blue Sky -->
    <g id="day-clouds-fx" mask="url(#behindHillMask)">
      <g class="cloud-1" filter="url(#happyCloud)">
        <ellipse cx="145" cy="92" rx="145" ry="38" fill="url(#dayCloudGrad)"/>
        <ellipse cx="205" cy="74" rx="95" ry="42" fill="url(#dayCloudGrad)"/>
        <ellipse cx="82" cy="86" rx="85" ry="30" fill="url(#dayCloudGrad)"/>
      </g>
      <g class="cloud-2" filter="url(#happyCloud)">
        <ellipse cx="125" cy="148" rx="125" ry="30" fill="url(#dayCloudGrad)" opacity="0.90"/>
        <ellipse cx="178" cy="134" rx="84" ry="34" fill="url(#dayCloudGrad)" opacity="0.94"/>
      </g>
      <g class="cloud-3" filter="url(#happyCloud)">
        <ellipse cx="130" cy="64" rx="110" ry="26" fill="url(#dayCloudGrad)" opacity="0.86"/>
        <ellipse cx="182" cy="54" rx="72" ry="28" fill="url(#dayCloudGrad)" opacity="0.90"/>
      </g>
    </g>"""
        terrain_fx = f"""
    <!-- 6. Very Tiny Butterflies Flitting Between Garden Flower Patches -->
    <g id="garden-butterflies">
      {butterflies_xml}
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
    <filter id="blurSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="16"/>
    </filter>
    <filter id="blurGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>
    <filter id="smokeBlur" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.4"/>
    </filter>
    <!-- Subtle vibrancy and contrast lift for Light mode so the Shire feels crisp, never washed out -->
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.16" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="1.05" intercept="-0.03"/>
        <feFuncG type="linear" slope="1.06" intercept="-0.03"/>
        <feFuncB type="linear" slope="1.05" intercept="-0.02"/>
      </feComponentTransfer>
    </filter>
    <filter id="happyCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.012 0.022" numOctaves="5" seed="14" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.2 0 0 0 -0.84" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>

    <!-- Exact Hill-Crest Mask: WHITE in open sky above the rolling hills, BLACK on/below the hills.
         Clips Gandalf's cart completely behind the ridge so only the pointed tip of his hat peeks out! -->
    <mask id="behindHillMask">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1344 0 L 1344 388 L 1220 385 L 1120 376 L 1050 372 L 1000 362 L 950 351 L 900 342 L 850 335 L 800 334 L 750 336 L 700 331 L 650 320 L 600 313 L 550 311 L 500 306 L 450 300 L 400 299 L 360 302 L 315 316 L 260 318 L 0 308 Z"
            fill="#ffffff"/>
    </mask>

    <!-- Day Cloud Gradient (radial fade so outer edges feather into soft fractal wisps) -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="42%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.96"/>
      <stop offset="48%" stop-color="#f7fafd" stop-opacity="0.82"/>
      <stop offset="78%" stop-color="#e4eff9" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#d6e8f7" stop-opacity="0"/>
    </radialGradient>

    <!-- Night Moonlight & Hearth Gradients -->
    <linearGradient id="nightTerrainGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="36%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="44%" stop-color="#4e6c8f" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#2c4362" stop-opacity="0.72"/>
    </linearGradient>
    <radialGradient id="moonHaloGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e8f3ff" stop-opacity="0.34"/>
      <stop offset="42%" stop-color="#a8c8ec" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#6c8eb8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffcf6b" stop-opacity="0.82"/>
      <stop offset="40%" stop-color="#f28c28" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#b84a0c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4c4" stop-opacity="0.95"/>
      <stop offset="58%" stop-color="#ffb84d" stop-opacity="0.86"/>
      <stop offset="100%" stop-color="#e87a1c" stop-opacity="0.25"/>
    </radialGradient>
    <radialGradient id="fwGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4bf" stop-opacity="0.85"/>
      <stop offset="45%" stop-color="#ffb84d" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#ff7a24" stop-opacity="0"/>
    </radialGradient>

    <!-- Surface Fades -->
    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.14 if is_dark else 0.03}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.24 if is_dark else 0.09}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.52 if is_dark else 0.20}"/>
    </radialGradient>
  </defs>

  <style>
    /* Sparse Happy Clouds (Light) */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      8% {{ opacity: 0.92; }}
      90% {{ opacity: 0.92; }}
      100% {{ transform: translateX(1440px); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 136s linear infinite -24s; }}
    .cloud-2 {{ animation: cloudFloat 168s linear infinite -92s; }}
    .cloud-3 {{ animation: cloudFloat 152s linear infinite -130s; }}

    /* Occasional Chimney Smoke Puffs (3 distinct asynchronous drift patterns) */
    @keyframes smokeDriftA {{
      0%, 54% {{ transform: translate(0px, 0px) scale(0.45); opacity: 0; }}
      62% {{ opacity: 0.74; }}
      82% {{ opacity: 0.34; }}
      100% {{ transform: translate(24px, -64px) scale(2.15); opacity: 0; }}
    }}
    @keyframes smokeDriftB {{
      0%, 62% {{ transform: translate(0px, 0px) scale(0.42); opacity: 0; }}
      70% {{ opacity: 0.68; }}
      86% {{ opacity: 0.28; }}
      100% {{ transform: translate(16px, -56px) scale(1.95); opacity: 0; }}
    }}
    @keyframes smokeDriftC {{
      0%, 68% {{ transform: translate(0px, 0px) scale(0.40); opacity: 0; }}
      75% {{ opacity: 0.64; }}
      89% {{ opacity: 0.25; }}
      100% {{ transform: translate(28px, -52px) scale(1.85); opacity: 0; }}
    }}
    .smoke-puff-a {{ animation: smokeDriftA 23.9s ease-out infinite; }}
    .smoke-puff-b {{ animation: smokeDriftB 31.3s ease-out infinite; }}
    .smoke-puff-c {{ animation: smokeDriftC 37.1s ease-out infinite; }}

    /* Night Moon Halo and Twinkling Stars */
    @keyframes moonBreathe {{
      0%, 100% {{ opacity: 0.72; transform: scale(0.97); }}
      50% {{ opacity: 1; transform: scale(1.05); }}
    }}
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.28; transform: scale(0.82); }}
      50% {{ opacity: 1; transform: scale(1.22); }}
    }}
    /* 3 independent organic hearth-flicker rhythms so windows never pulse in sync */
    @keyframes hearthFlickerA {{
      0%, 100% {{ opacity: 0.66; }}
      18% {{ opacity: 0.98; }}
      31% {{ opacity: 0.72; }}
      54% {{ opacity: 0.92; }}
      76% {{ opacity: 0.60; }}
      88% {{ opacity: 0.95; }}
    }}
    @keyframes hearthFlickerB {{
      0%, 100% {{ opacity: 0.88; }}
      14% {{ opacity: 0.62; }}
      38% {{ opacity: 1.00; }}
      52% {{ opacity: 0.76; }}
      69% {{ opacity: 0.94; }}
      85% {{ opacity: 0.68; }}
    }}
    @keyframes hearthFlickerC {{
      0%, 100% {{ opacity: 0.74; }}
      24% {{ opacity: 0.58; }}
      43% {{ opacity: 0.96; }}
      61% {{ opacity: 0.82; }}
      74% {{ opacity: 1.00; }}
      91% {{ opacity: 0.64; }}
    }}
    .moon-halo {{ transform-origin: 932px 154px; animation: moonBreathe 14s ease-in-out infinite; }}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.2s ease-in-out infinite; }}
    .hearth-a {{ animation: hearthFlickerA 4.3s ease-in-out infinite; }}
    .hearth-b {{ animation: hearthFlickerB 6.7s ease-in-out infinite; }}
    .hearth-c {{ animation: hearthFlickerC 5.9s ease-in-out infinite; }}

    /* Tiny Garden Butterflies (Light) */
    @keyframes bflyPathA {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      20% {{ transform: translate(18px, -11px); }}
      45% {{ transform: translate(38px, -3px); }}
      70% {{ transform: translate(22px, -16px); }}
      88% {{ transform: translate(6px, -7px); }}
    }}
    @keyframes bflyPathB {{
      0%, 100% {{ transform: translate(0px, 0px); }}
      25% {{ transform: translate(-20px, -12px); }}
      55% {{ transform: translate(-34px, -4px); }}
      80% {{ transform: translate(-12px, -15px); }}
    }}
    @keyframes wingFlap {{
      0%, 100% {{ transform: scaleX(1); }}
      50% {{ transform: scaleX(0.32); }}
    }}
    .bfly-a {{ animation: bflyPathA 16s ease-in-out infinite; }}
    .bfly-b {{ animation: bflyPathB 18s ease-in-out infinite; }}
    .wing-flap {{ transform-box: fill-box; transform-origin: center; animation: wingFlap 0.32s ease-in-out infinite; }}

    /* Gandalf's Hat Peeking and Bobbing from BEHIND the Rolling Hill Crest */
    @keyframes gandalfRide {{
      0% {{ transform: translate(348px, 326px); opacity: 0; }}
      4% {{ transform: translate(365px, 315px); opacity: 0.96; }}
      14% {{ transform: translate(448px, 307px); opacity: 0.96; }}
      25% {{ transform: translate(535px, 320px); opacity: 0.96; }}
      36% {{ transform: translate(615px, 323px); opacity: 0.96; }}
      48% {{ transform: translate(705px, 339px); opacity: 0.96; }}
      60% {{ transform: translate(792px, 342px); opacity: 0.96; }}
      72% {{ transform: translate(876px, 345px); opacity: 0.96; }}
      84% {{ transform: translate(962px, 365px); opacity: 0.96; }}
      90%, 100% {{ transform: translate(1010px, 386px); opacity: 0; }}
    }}
    @keyframes hatBob {{
      0%, 100% {{ transform: translateY(0px) rotate(-1.8deg); }}
      50% {{ transform: translateY(-2.2px) rotate(1.8deg); }}
    }}
    /* Follow-through flop on Gandalf's bent hat tip, slightly lagged behind the cart bounce */
    @keyframes hatFlop {{
      0%, 100% {{ transform: rotate(-7deg); }}
      50% {{ transform: rotate(10deg); }}
    }}
    .gandalf-ride {{ animation: gandalfRide 90s linear infinite; }}
    .hat-bob {{ transform-box: fill-box; transform-origin: center bottom; animation: hatBob 0.85s ease-in-out infinite; }}
    .hat-flop {{ transform-origin: 0px -11px; animation: hatFlop 0.85s ease-in-out infinite -0.18s; }}

    /* Rare Stray Fireworks Popping from Gandalf's Hidden Cart */
    @keyframes fwRise {{
      0%, 94% {{ transform: translate(0px, 0px); opacity: 0; }}
      94.5% {{ transform: translate(0px, 0px); opacity: 1; }}
      96.4% {{ transform: translate(10px, var(--fw-dy)); opacity: 1; }}
      96.8%, 100% {{ transform: translate(10px, var(--fw-dy)); opacity: 0; }}
    }}
    @keyframes fwBurst {{
      0%, 96.1% {{ transform: scale(0.08); opacity: 0; }}
      96.7% {{ transform: scale(0.95); opacity: 1; }}
      98.4% {{ transform: scale(1.45); opacity: 0.72; }}
      100% {{ transform: scale(1.75); opacity: 0; }}
    }}
    .fw-rise {{ animation: fwRise 90s ease-out infinite; }}
    .fw-burst {{ transform-box: fill-box; transform-origin: center; animation: fwBurst 90s ease-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(180px); opacity: 0.86; }}
      .cloud-2 {{ transform: translateX(780px); opacity: 0.80; }}
      .cloud-3 {{ transform: translateX(1060px); opacity: 0.72; }}
      .gandalf-ride {{ transform: translate(448px, 307px); opacity: 0.92; }}
      .hearth-a, .hearth-b, .hearth-c {{ opacity: 0.90; }}
      .star-twinkle {{ opacity: 0.8; }}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Hobbiton Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {sky_fx}

    <!-- 4. Gandalf's Pointy Hat Peeking Behind the Hill Crest + Occasional Stray Fireworks -->
    <g id="gandalf-and-fireworks" mask="url(#behindHillMask)">
      <g class="gandalf-ride">
        <g class="hat-bob">
          <!-- Pointed grey wizard hat with bent-over floppy tip; lower half clipped behind the hill crest -->
          <path d="M -9.5 4 L -3.8 -12 Q 0 -13.5 4.2 -11.5 L 8.5 4 Z" fill="{hat_body}"/>
          <path d="M -9.5 4 L -3.8 -12 L -0.5 -12 L -4.2 4 Z" fill="{hat_shadow}" opacity="0.65"/>
          <path d="M 4.2 -11.5 L 8.5 4" fill="none" stroke="{hat_rim}" stroke-width="1.2" stroke-linecap="round" opacity="{0.68 if is_dark else 0.30}"/>
          <!-- Bent-over upper tip flopping in rhythm with the cart bounce -->
          <g class="hat-flop">
            <path d="M -3.8 -11.5 Q -1.5 -19.5 5.5 -21.5 Q 10.5 -22.2 13.5 -18.2 Q 9.2 -17.8 6.8 -15.5 Q 4.8 -13.6 4.2 -11.2 Z" fill="{hat_body}"/>
            <path d="M -3.8 -11.5 Q -1.5 -19.5 5.5 -21.5 Q 1.5 -17.5 0.5 -11.5 Z" fill="{hat_shadow}" opacity="0.55"/>
            <path d="M 4.5 -21.2 Q 9.8 -22.0 13.3 -18.2" fill="none" stroke="{hat_rim}" stroke-width="1.25" stroke-linecap="round" opacity="{0.78 if is_dark else 0.38}"/>
          </g>
          <ellipse cx="0" cy="4" rx="14" ry="2.6" fill="{hat_shadow}"/>
        </g>
      </g>
      {fw1}
      {fw2}
    </g>

    <!-- 5. Occasional Chimney Smoke Puffs -->
    <g id="chimney-smoke" filter="url(#smokeBlur)">
      {smoke_xml}
    </g>
    {terrain_fx}
  </g>

  <!-- 7. Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    for src in (SRC_DAY, SRC_NIGHT):
        if not src.is_file():
            print(f"ERROR: Missing source matte painting: {src}", file=sys.stderr)
            return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_day = base64.b64encode(SRC_DAY.read_bytes()).decode("ascii")
    b64_night = base64.b64encode(SRC_NIGHT.read_bytes()).decode("ascii")

    jobs = [
        (b64_day, "light", "home", "shire-light-home.svg"),
        (b64_day, "light", "chat", "shire-light-chat.svg"),
        (b64_night, "dark", "home", "shire-dark-home.svg"),
        (b64_night, "dark", "chat", "shire-dark-chat.svg"),
    ]
    for b64_img, variant, surface, fname in jobs:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
