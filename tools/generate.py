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
        "background": "#efeae0",
        "foreground": "#1c261b",
        "primary": "#296339",
        "primaryForeground": "#f7f5ef",
        "codeForeground": "#6e4209",
        "sidebar": "#e6e0d3",
        "card": "#e9e3d7",
        "homeGlow": "#68a64c26",
        "border": "#36453024",
        "cardBorder": "#3645302e",
        "link": "#165482",
        "success": "#1f6135",
        "warning": "#8a5200",
        "error": "#a82c24",
        "sidebarStrong": "#dcd5c6",
        "cardStrong": "#e1dacb",
        "borderStrong": "#2a38254a",
        "cardBorderStrong": "#2a382559",
    },
    "syntax": {
        "comment": "#53604e",
        "punctuation": "#556150",
        "property": "#1a5d8f",
        "deleted": "#a82c24",
        "inserted": "#236b3b",
        "tag": "#2d6a3e",
        "constant": "#8c4f0a",
        "number": "#874f00",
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
            "opacity": 0.36,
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
            "opacity": 0.62,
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
    ]
    for token, color in syntax.items():
        for surface_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{token} / {surface_key}", color, seeds[surface_key], 4.5))
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    failed = 0
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
            failed += 1
            print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
        elif not name.startswith("syntax."):
            print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    if ok:
        print(f"  PASS  all {len(syntax)} syntax tokens >= 4.5:1 on background, card, cardStrong")
    else:
        print(f"  FAIL  {failed} contrast check(s) below threshold")
    return ok


def build_chimney_smoke(is_dark: bool, is_home: bool) -> str:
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
    if is_home:
        base_op = "0.45" if is_dark else "0.66"
    else:
        base_op = "0.32" if is_dark else "0.48"
    parts = []
    for idx, (cx, cy, sc, dur, delay, cls, count) in enumerate(chimneys):
        n_puffs = count if is_home else max(1, count - 1)
        puffs = []
        for p in range(n_puffs):
            p_delay = delay - (p * (1.35 + (idx % 3) * 0.35))
            r = 5.2 + p * 1.25
            puffs.append(
                f'<circle cx="0" cy="0" r="{r:.1f}" fill="{fill}" class="{cls}" '
                f'style="animation-duration:{dur:.1f}s;animation-delay:{p_delay:.2f}s"/>'
            )
        parts.append(
            f'<g transform="translate({cx},{cy}) scale({sc:.2f})" opacity="{base_op}" filter="url(#smokeBlur)">'
            + "".join(puffs)
            + "</g>"
        )
    return "\n      ".join(parts)


def build_twinkling_stars(is_home: bool) -> str:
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
    active = stars if is_home else stars[::2]
    out = []
    for idx, (x, y, r, dur, delay) in enumerate(active):
        cls = "star-twinkle" if idx % 2 == 0 else "star-twinkle-b"
        out.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eef5ff" class="{cls}" '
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
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#hearthHalo)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rg:.1f}" fill="url(#hearthCore)" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_fireflies() -> str:
    """Faint warm golden-green fireflies drifting over the lower Hobbiton meadow (Dark Home)."""
    flies = [
        # (x, y, r, dur, delay, cls)
        (210, 586, 1.5, 11.3, -2.4, "ffly-a"),
        (512, 548, 1.3, 13.7, -7.1, "ffly-b"),
        (788, 616, 1.6, 16.9, -11.3, "ffly-a"),
        (1124, 642, 1.4, 19.1, -4.8, "ffly-b"),
    ]
    out = []
    for x, y, r, dur, delay, cls in flies:
        out.append(
            f'<g transform="translate({x},{y})">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="0" cy="0" r="{r * 4.5:.1f}" fill="url(#fireflyGlow)"/>'
            f'<circle cx="0" cy="0" r="{r:.1f}" fill="#fff7b8"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_butterflies(is_home: bool) -> str:
    """Tiny Shire butterflies in 4 distinct species with two-tone wings, staggered group cycles, and depth parallax (Light mode)."""
    species = {
        # (forewing, hindwing, tip_color_or_None)
        "brimstone": ("#f5e056", "#e6c32e", None),
        "cabbage_white": ("#fbfbf5", "#f0f0e6", "#4c524a"),
        "common_blue": ("#8ec8f6", "#5aa4e6", None),
        "tortoiseshell": ("#e8843c", "#c95724", "#4a2a18"),
    }
    # (x, y, species_key, scale, path_cls, path_dur, delay, flap_dur)
    # Mix of distant hill-ridge solos (0.65-0.75x), a loose meadow trio, and foreground garden butterflies (1.05-1.20x)
    flies = [
        (92, 476, "brimstone", 1.12, "bfly-a", 19.3, -2.7, 0.25),
        (236, 434, "cabbage_white", 0.68, "bfly-d", 37.9, -18.4, 0.38),
        (528, 466, "common_blue", 0.72, "bfly-d", 43.7, -31.2, 0.37),
        (726, 568, "brimstone", 0.94, "bfly-c", 23.9, -5.8, 0.29),
        (764, 582, "common_blue", 0.88, "bfly-a", 29.3, -8.1, 0.31),
        (798, 562, "cabbage_white", 0.92, "bfly-b", 31.7, -11.4, 0.30),
        (1018, 608, "tortoiseshell", 1.18, "bfly-b", 26.9, -15.3, 0.26),
        (1184, 654, "tortoiseshell", 1.08, "bfly-c", 34.1, -22.6, 0.27),
    ]
    active = flies if is_home else [flies[0], flies[4], flies[6]]
    out = []
    for x, y, sp_key, sc, cls, dur, delay, flap_dur in active:
        fore, hind, tip = species[sp_key]
        tips_xml = (
            f'<circle cx="-2.85" cy="-0.92" r="0.45" fill="{tip}" opacity="0.74"/>'
            f'<circle cx="2.85" cy="-0.92" r="0.45" fill="{tip}" opacity="0.74"/>'
            if tip
            else ""
        )
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<g class="wing-flap" style="animation-duration:{flap_dur:.2f}s;animation-delay:{delay:.1f}s">'
            f'<g opacity="0.93">'
            f'<ellipse cx="-1.15" cy="0.72" rx="1.20" ry="0.78" fill="{hind}" transform="rotate(16 -1.15 0.72)"/>'
            f'<ellipse cx="1.15" cy="0.72" rx="1.20" ry="0.78" fill="{hind}" transform="rotate(-16 1.15 0.72)"/>'
            f'<ellipse cx="-1.55" cy="-0.45" rx="1.75" ry="0.95" fill="{fore}" transform="rotate(-22 -1.55 -0.45)"/>'
            f'<ellipse cx="1.55" cy="-0.45" rx="1.75" ry="0.95" fill="{fore}" transform="rotate(22 1.55 -0.45)"/>'
            f"{tips_xml}"
            f'<ellipse cx="0" cy="0.1" rx="0.32" ry="1.25" fill="#2e2a25"/>'
            f"</g></g></g></g>"
        )
    return "\n      ".join(out)


def build_distant_birds(is_home: bool) -> str:
    """Distant flock of 4 tiny birds gliding peacefully across the far Shire hills (Light mode)."""
    # (dx, dy, scale, flap_dur, flap_delay)
    flock = [
        (0, 0, 1.00, 0.89, -0.14),
        (-18, 9, 0.86, 1.03, -0.52),
        (-34, -7, 0.78, 0.97, -0.78),
        (-52, 5, 0.70, 1.13, -0.31),
    ]
    birds_xml = "\n        ".join(
        f'<g transform="translate({dx},{dy}) scale({sc:.2f})">'
        f'<path d="M -4.2 0.8 Q -2.1 -1.8 0 0 Q 2.1 -1.8 4.2 0.8" fill="none" stroke="#4f5f70" '
        f'stroke-width="1.15" stroke-linecap="round" class="flock-wing" '
        f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
        f"</g>"
        for dx, dy, sc, f_dur, f_del in flock
    )
    calm_cls = '' if is_home else ' class="calm-hide"'
    return (
        f'<g id="distant-bird-flock"{calm_cls} mask="url(#behindHillMask)" opacity="0.72">\n'
        '      <g class="flock-glide">\n'
        f'        {birds_xml}\n'
        '      </g>\n'
        '    </g>'
    )


def build_firework(
    fx: int,
    fy: int,
    top_y: int,
    delay_s: float,
    cycle_tag: str,
    c1: str,
    c2: str,
    c3: str,
    is_dark: bool,
) -> str:
    """A single stray firework popping up from behind the hill crest and bursting into curved spark trails."""
    dy = top_y - fy  # negative rise distance
    op = "0.96" if is_dark else "0.90"
    blend_attr = ' style="mix-blend-mode:screen"' if is_dark else ""
    hi_spark = "#fff8d6" if is_dark else "#ffe066"
    mid_dot = "#fffbe6" if is_dark else "#fff0a6"
    rise_stroke = "#ffd86b" if is_dark else "#ea580c"
    rise_tip = "#fff7d6" if is_dark else "#fbbf24"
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
        (-3, -15, -6, -22, hi_spark),
        (9, -8, 14, -4, hi_spark),
        (-9, -6, -15, 2, hi_spark),
    ]
    trails = []
    for cx, cy, ex, ey, sc in arcs:
        trails.append(
            f'<path d="M 0 0 Q {cx} {cy} {ex} {ey}" fill="none" stroke="{sc}" '
            f'stroke-width="1.3" stroke-linecap="round" stroke-dasharray="1.5 3.2" opacity="0.88"/>'
            f'<circle cx="{ex}" cy="{ey}" r="1.55" fill="{sc}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1.0" fill="{mid_dot}" opacity="0.88"/>'
        )
    rays = "\n          ".join(trails)
    return f"""
      <g opacity="{op}"{blend_attr}>
        <!-- Ascending spark streak from Gandalf's cart behind the hill -->
        <g transform="translate({fx},{fy})">
          <g class="fw-rise-{cycle_tag}" style="animation-delay:{delay_s:.1f}s;--fw-dy:{dy}px">
            <line x1="0" y1="0" x2="-3" y2="16" stroke="{rise_stroke}" stroke-width="1.8" stroke-linecap="round"/>
            <circle cx="0" cy="0" r="2.2" fill="{rise_tip}"/>
          </g>
        </g>
        <!-- Sky burst of curved spark trails -->
        <g transform="translate({fx - 8},{top_y})">
          <g class="fw-burst-{cycle_tag}" style="animation-delay:{delay_s:.1f}s">
            <circle cx="0" cy="0" r="28" fill="url(#fwGlow)"/>
            <g filter="url(#blurTight)">
              {rays}
            </g>
            <circle cx="0" cy="0" r="3.4" fill="{mid_dot}" filter="url(#blurTight)"/>
          </g>
        </g>
      </g>"""


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -48 if is_home else 0

    smoke_xml = build_chimney_smoke(is_dark, is_home)
    stars_xml = build_twinkling_stars(is_home) if is_dark else ""
    hearth_xml = build_hearth_windows() if is_dark else ""
    fireflies_xml = build_fireflies() if is_dark else ""
    butterflies_xml = "" if is_dark else build_butterflies(is_home)

    base_bg = "#0d1514" if is_dark else "#efeae0"
    hat_body = "#637286" if is_dark else "#555f6e"
    hat_shadow = "#445163" if is_dark else "#3e4654"
    hat_rim = "#a8c0dc" if is_dark else "#8c96a6"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    # Conditional <defs> per (variant, surface)
    defs_parts = [
        """    <filter id="smokeBlur" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.4"/>
    </filter>
    <filter id="blurTight" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>"""
    ]
    if not is_dark:
        defs_parts.append(
            """    <!-- Filmic midtone richness for Light mode (tames bright sky glare so nothing looks blown out) -->
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.14" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.93" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.94" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.92" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>
    <filter id="happyCloud" x="-25%" y="-35%" width="150%" height="170%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.012 0.022" numOctaves="3" seed="14" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                3.2 0 0 0 -0.84" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="1.6"/>
    </filter>"""
        )
    defs_parts.append(
        """    <!-- Exact Hill-Crest Mask: WHITE in open sky above the rolling hills, BLACK on/below the hills. -->
    <mask id="behindHillMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="756" fill="#000000"/>
      <path d="M 0 0 L 1344 0 L 1344 388 L 1220 385 L 1120 376 L 1050 372 L 1000 362 L 950 351 L 900 342 L 850 335 L 800 334 L 750 336 L 700 331 L 650 320 L 600 313 L 550 311 L 500 306 L 450 300 L 400 299 L 360 302 L 315 316 L 260 318 L 0 308 Z"
            fill="#ffffff"/>
    </mask>"""
    )
    if not is_dark:
        defs_parts.append(
            """    <!-- Day Cloud Gradient (radial fade so outer edges feather into soft fractal wisps) -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="42%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.96"/>
      <stop offset="48%" stop-color="#f7fafd" stop-opacity="0.82"/>
      <stop offset="78%" stop-color="#e4eff9" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#d6e8f7" stop-opacity="0"/>
    </radialGradient>"""
        )
    else:
        defs_parts.append(
            """    <!-- Night Moonlight & Hearth Gradients -->
    <linearGradient id="nightTerrainGlaze" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="36%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="44%" stop-color="#4e6c8f" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#2c4362" stop-opacity="0.72"/>
    </linearGradient>
    <radialGradient id="moonHaloGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e8f3ff" stop-opacity="0.32"/>
      <stop offset="42%" stop-color="#a8c8ec" stop-opacity="0.13"/>
      <stop offset="100%" stop-color="#6c8eb8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffcf6b" stop-opacity="0.78"/>
      <stop offset="42%" stop-color="#f28c28" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#b84a0c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hearthCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4c4" stop-opacity="0.95"/>
      <stop offset="58%" stop-color="#ffb84d" stop-opacity="0.86"/>
      <stop offset="100%" stop-color="#e87a1c" stop-opacity="0.25"/>
    </radialGradient>
    <radialGradient id="fireflyGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4a8" stop-opacity="0.65"/>
      <stop offset="45%" stop-color="#d8f078" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#98c848" stop-opacity="0"/>
    </radialGradient>"""
        )
    defs_parts.append(
        """    <radialGradient id="fwGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4bf" stop-opacity="0.85"/>
      <stop offset="45%" stop-color="#ffb84d" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#ff7a24" stop-opacity="0"/>
    </radialGradient>"""
    )
    if is_home:
        defs_parts.append(
            f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
        )
    else:
        defs_parts.append(
            f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.28 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.36 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.58 if is_dark else 0.22}"/>
    </radialGradient>"""
        )
    defs_xml = "\n".join(defs_parts)

    # Conditional <style> per (variant, surface)
    style_parts = [
        """    /* Occasional Chimney Smoke Puffs (3 asynchronous S-curve drift patterns) */
    @keyframes smokeDriftA {
      0%, 54% { transform: translate(0px, 0px) scale(0.45); opacity: 0; }
      63% { transform: translate(9px, -16px) scale(0.92); opacity: 0.72; }
      82% { transform: translate(26px, -40px) scale(1.62); opacity: 0.32; }
      100% { transform: translate(19px, -64px) scale(2.15); opacity: 0; }
    }
    @keyframes smokeDriftB {
      0%, 62% { transform: translate(0px, 0px) scale(0.42); opacity: 0; }
      71% { transform: translate(11px, -15px) scale(0.88); opacity: 0.66; }
      86% { transform: translate(6px, -36px) scale(1.48); opacity: 0.28; }
      100% { transform: translate(18px, -56px) scale(1.95); opacity: 0; }
    }
    @keyframes smokeDriftC {
      0%, 68% { transform: translate(0px, 0px) scale(0.40); opacity: 0; }
      76% { transform: translate(14px, -14px) scale(0.84); opacity: 0.62; }
      89% { transform: translate(29px, -34px) scale(1.42); opacity: 0.24; }
      100% { transform: translate(23px, -52px) scale(1.85); opacity: 0; }
    }
    .smoke-puff-a { animation: smokeDriftA 23.9s ease-out infinite; }
    .smoke-puff-b { animation: smokeDriftB 31.3s ease-out infinite; }
    .smoke-puff-c { animation: smokeDriftC 37.1s ease-out infinite; }"""
    ]

    reduced_parts = [
        "      * { animation: none !important; }",
        "      .smoke-puff-a, .smoke-puff-b, .smoke-puff-c { opacity: 0; }",
    ]

    if not is_dark:
        bfly_extra_kf = (
            """
    @keyframes bflyPathC {
      0%, 16% { transform: translate(-6px, 8px) rotate(-4deg); opacity: 0; }
      24% { transform: translate(10px, -6px) rotate(10deg); opacity: 0.94; }
      38% { transform: translate(28px, -12px) rotate(-8deg); opacity: 1; }
      52% { transform: translate(14px, -2px) rotate(7deg); opacity: 0.95; }
      64% { transform: translate(-4px, -14px) rotate(-6deg); opacity: 0.82; }
      72%, 100% { transform: translate(-16px, -20px) rotate(3deg); opacity: 0; }
    }
    @keyframes bflyPathD {
      0%, 20% { transform: translate(0px, 4px) rotate(4deg); opacity: 0; }
      30% { transform: translate(16px, -7px) rotate(-7deg); opacity: 0.88; }
      48% { transform: translate(34px, -11px) rotate(6deg); opacity: 0.92; }
      62% { transform: translate(48px, -4px) rotate(-5deg); opacity: 0.78; }
      70%, 100% { transform: translate(60px, -10px) rotate(3deg); opacity: 0; }
    }"""
            if is_home
            else ""
        )
        bfly_extra_cls = (
            """
    .bfly-c { transform-box: fill-box; transform-origin: center; animation: bflyPathC 23.9s ease-in-out infinite; }
    .bfly-d { transform-box: fill-box; transform-origin: center; animation: bflyPathD 37.9s ease-in-out infinite; }"""
            if is_home
            else ""
        )
        style_parts.append(
            f"""    /* Sparse Happy Clouds (Light) */
    @keyframes cloudFloat {{
      0% {{ transform: translateX(-280px); opacity: 0; }}
      8% {{ opacity: 0.92; }}
      90% {{ opacity: 0.92; }}
      100% {{ transform: translateX(1440px); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 137s linear infinite -24s; }}
    .cloud-2 {{ animation: cloudFloat 167s linear infinite -92s; }}
    .cloud-3 {{ animation: cloudFloat 151s linear infinite -130s; }}

    /* Tiny Garden Butterflies (Light) with staggered quiet stretches, banking and glide pauses */
    @keyframes bflyPathA {{
      0%, 6% {{ transform: translate(-10px, 6px) rotate(-6deg); opacity: 0; }}
      14% {{ transform: translate(4px, -4px) rotate(8deg); opacity: 0.96; }}
      28% {{ transform: translate(24px, -14px) rotate(-7deg); opacity: 1; }}
      44% {{ transform: translate(44px, -5px) rotate(9deg); opacity: 0.96; }}
      56% {{ transform: translate(56px, -16px) rotate(-5deg); opacity: 0.85; }}
      64%, 100% {{ transform: translate(68px, -22px) rotate(4deg); opacity: 0; }}
    }}
    @keyframes bflyPathB {{
      0%, 10% {{ transform: translate(12px, 5px) rotate(6deg); opacity: 0; }}
      18% {{ transform: translate(-4px, -5px) rotate(-9deg); opacity: 0.95; }}
      35% {{ transform: translate(-26px, -15px) rotate(7deg); opacity: 1; }}
      50% {{ transform: translate(-42px, -4px) rotate(-8deg); opacity: 0.92; }}
      60% {{ transform: translate(-28px, -18px) rotate(5deg); opacity: 0.80; }}
      68%, 100% {{ transform: translate(-18px, -26px) rotate(-4deg); opacity: 0; }}
    }}{bfly_extra_kf}
    @keyframes wingFlap {{
      0%, 18%, 100% {{ transform: scaleX(1); }}
      52% {{ transform: scaleX(0.32); }}
      78% {{ transform: scaleX(0.96); }}
    }}
    .bfly-a {{ transform-box: fill-box; transform-origin: center; animation: bflyPathA 19.3s ease-in-out infinite; }}
    .bfly-b {{ transform-box: fill-box; transform-origin: center; animation: bflyPathB 26.9s ease-in-out infinite; }}{bfly_extra_cls}
    .wing-flap {{ transform-box: fill-box; transform-origin: center; animation: wingFlap 0.31s ease-in-out infinite; }}

    /* Distant Flock of Tiny Birds Gliding Across the Far Hills (73s prime cycle, appears ~6.4s after load) */
    @keyframes flockGlide {{
      0%, 28% {{ transform: translate(160px, 232px); opacity: 0; }}
      34% {{ transform: translate(275px, 224px); opacity: 0.88; }}
      54% {{ transform: translate(625px, 204px); opacity: 0.90; }}
      70% {{ transform: translate(910px, 192px); opacity: 0.82; }}
      76%, 100% {{ transform: translate(1040px, 186px); opacity: 0; }}
    }}
    @keyframes flockWing {{
      0%, 100% {{ transform: scaleY(1); }}
      28% {{ transform: scaleY(0.28); }}
      56% {{ transform: scaleY(0.95); }}
      78% {{ transform: scaleY(0.76); }}
    }}
    .flock-glide {{ animation: flockGlide 73s linear infinite -14s; }}
    .flock-wing {{ transform-box: fill-box; transform-origin: center; animation: flockWing 0.97s ease-in-out infinite; }}"""
        )
        bfly_rm_sel = ".bfly-a, .bfly-b, .bfly-c, .bfly-d" if is_home else ".bfly-a, .bfly-b"
        reduced_parts.extend([
            "      .cloud-1 { transform: translateX(180px); opacity: 0.86; }",
            "      .cloud-2 { transform: translateX(780px); opacity: 0.80; }",
            "      .cloud-3 { transform: translateX(1060px); opacity: 0.72; }",
            f"      {bfly_rm_sel} {{ opacity: 0.65; }}",
            "      .flock-glide { opacity: 0; display: none; }",
        ])
    else:
        style_parts.append(
            """    /* Night Moon Halo, Asymmetric Twinkling Stars and Hearth Windows */
    @keyframes moonBreathe {
      0%, 100% { opacity: 0.72; transform: scale(0.97); }
      50% { opacity: 1; transform: scale(1.05); }
    }
    @keyframes starTwinkle {
      0%, 100% { opacity: 0.28; transform: scale(0.82); }
      50% { opacity: 1; transform: scale(1.22); }
    }
    @keyframes starTwinkleB {
      0%, 100% { opacity: 0.34; transform: scale(0.86); }
      34% { opacity: 1; transform: scale(1.24); }
      72% { opacity: 0.22; transform: scale(0.78); }
    }
    /* 3 independent organic hearth-flicker rhythms so windows never pulse in sync */
    @keyframes hearthFlickerA {
      0%, 100% { opacity: 0.66; }
      18% { opacity: 0.98; }
      31% { opacity: 0.72; }
      54% { opacity: 0.92; }
      76% { opacity: 0.60; }
      88% { opacity: 0.95; }
    }
    @keyframes hearthFlickerB {
      0%, 100% { opacity: 0.88; }
      14% { opacity: 0.62; }
      38% { opacity: 1.00; }
      52% { opacity: 0.76; }
      69% { opacity: 0.94; }
      85% { opacity: 0.68; }
    }
    @keyframes hearthFlickerC {
      0%, 100% { opacity: 0.74; }
      24% { opacity: 0.58; }
      43% { opacity: 0.96; }
      61% { opacity: 0.82; }
      74% { opacity: 1.00; }
      91% { opacity: 0.64; }
    }
    .moon-halo { transform-origin: 932px 154px; animation: moonBreathe 13.7s ease-in-out infinite -4.3s; }
    .star-twinkle { transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.3s ease-in-out infinite; }
    .star-twinkle-b { transform-box: fill-box; transform-origin: center; animation: starTwinkleB 6.1s ease-in-out infinite; }
    .hearth-a { animation: hearthFlickerA 4.3s ease-in-out infinite; }
    .hearth-b { animation: hearthFlickerB 6.7s ease-in-out infinite; }
    .hearth-c { animation: hearthFlickerC 5.9s ease-in-out infinite; }"""
        )
        reduced_parts.extend([
            "      .hearth-a, .hearth-b, .hearth-c { opacity: 0.90; }",
            "      .star-twinkle, .star-twinkle-b { opacity: 0.8; }",
        ])
        style_parts.append(
            """    /* Faint Warm Meadow Fireflies (Dark mode) */
    @keyframes fflyDriftA {
      0%, 100% { transform: translate(0px, 0px); opacity: 0.14; }
      28% { transform: translate(14px, -9px); opacity: 0.68; }
      58% { transform: translate(24px, 3px); opacity: 0.22; }
      82% { transform: translate(9px, -5px); opacity: 0.60; }
    }
    @keyframes fflyDriftB {
      0%, 100% { transform: translate(0px, 0px); opacity: 0.18; }
      32% { transform: translate(-16px, -7px); opacity: 0.64; }
      66% { transform: translate(-22px, 6px); opacity: 0.16; }
      86% { transform: translate(-8px, -3px); opacity: 0.56; }
    }
    .ffly-a { animation: fflyDriftA 13.7s ease-in-out infinite; }
    .ffly-b { animation: fflyDriftB 16.9s ease-in-out infinite; }"""
        )
        reduced_parts.append("      .ffly-a, .ffly-b { opacity: 0.35; }")

    style_parts.append(
        """    /* Gandalf's Hat Peeking and Bobbing from BEHIND the Rolling Hill Crest */
    @keyframes gandalfRide {
      0% { transform: translate(332px, 323px); opacity: 0; }
      4% { transform: translate(365px, 315px); opacity: 0.96; }
      14% { transform: translate(448px, 307px); opacity: 0.96; }
      25% { transform: translate(535px, 320px); opacity: 0.96; }
      36% { transform: translate(615px, 323px); opacity: 0.96; }
      48% { transform: translate(705px, 339px); opacity: 0.96; }
      60% { transform: translate(792px, 342px); opacity: 0.96; }
      72% { transform: translate(876px, 345px); opacity: 0.96; }
      84% { transform: translate(962px, 365px); opacity: 0.96; }
      90%, 100% { transform: translate(1010px, 386px); opacity: 0; }
    }
    @keyframes hatBob {
      0%, 100% { transform: translateY(0px) rotate(-1.4deg); }
      17% { transform: translateY(-2.4px) rotate(1.6deg); }
      38% { transform: translateY(-0.5px) rotate(-0.8deg); }
      61% { transform: translateY(-2.8px) rotate(2.1deg); }
      82% { transform: translateY(-0.8px) rotate(-1.9deg); }
    }
    /* Follow-through flop on Gandalf's slightly bent hat tip, lagged behind the cart bounce */
    @keyframes hatFlop {
      0%, 100% { transform: rotate(-4.5deg); }
      19% { transform: rotate(8.5deg); }
      42% { transform: rotate(-2.5deg); }
      64% { transform: rotate(10.5deg); }
      84% { transform: rotate(-6.0deg); }
    }
    .gandalf-ride { animation: gandalfRide 90s linear infinite -6.0s; }
    .hat-bob { transform-box: fill-box; transform-origin: center bottom; animation: hatBob 2.13s ease-in-out infinite; }
    .hat-flop { transform-origin: 0.2px -14px; animation: hatFlop 2.13s ease-in-out infinite -0.22s; }

    /* Stray Fireworks Popping from Gandalf's Hidden Cart (coprime 67s and 89s cycles + willow droop) */
    @keyframes fwRise67 {
      0%, 91.5% { transform: translate(0px, 0px); opacity: 0; }
      92.2% { transform: translate(0px, 0px); opacity: 1; }
      94.5% { transform: translate(-8px, var(--fw-dy)); opacity: 1; }
      95.0%, 100% { transform: translate(-8px, var(--fw-dy)); opacity: 0; }
    }
    @keyframes fwBurst67 {
      0%, 94.2% { transform: translateY(0px) scale(0.08); opacity: 0; }
      95.2% { transform: translateY(0px) scale(0.95); opacity: 1; }
      97.8% { transform: translateY(4px) scale(1.42); opacity: 0.76; }
      100% { transform: translateY(10px) scale(1.70); opacity: 0; }
    }
    @keyframes fwRise89 {
      0%, 93.5% { transform: translate(0px, 0px); opacity: 0; }
      94.1% { transform: translate(0px, 0px); opacity: 1; }
      95.8% { transform: translate(-8px, var(--fw-dy)); opacity: 1; }
      96.2%, 100% { transform: translate(-8px, var(--fw-dy)); opacity: 0; }
    }
    @keyframes fwBurst89 {
      0%, 95.6% { transform: translateY(0px) scale(0.08); opacity: 0; }
      96.4% { transform: translateY(0px) scale(0.95); opacity: 1; }
      98.3% { transform: translateY(4px) scale(1.42); opacity: 0.76; }
      100% { transform: translateY(10px) scale(1.70); opacity: 0; }
    }
    .fw-rise-67 { animation: fwRise67 67s ease-out infinite; }
    .fw-burst-67 { transform-box: fill-box; transform-origin: center; animation: fwBurst67 67s ease-out infinite; }
    .fw-rise-89 { animation: fwRise89 89s ease-out infinite; }
    .fw-burst-89 { transform-box: fill-box; transform-origin: center; animation: fwBurst89 89s ease-out infinite; }"""
    )
    reduced_parts.extend([
        "      .gandalf-ride { transform: translate(448px, 307px); opacity: 0.92; }",
        "      .fw-rise-67, .fw-burst-67, .fw-rise-89, .fw-burst-89 { opacity: 0; }",
    ])

    style_xml = "\n\n".join(style_parts) + "\n\n    @media (prefers-reduced-motion: reduce) {\n" + "\n".join(reduced_parts) + "\n    }"

    # Surface-specific fade / readability glaze
    if is_home:
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    # Day clouds vs Night moon halo + stars + cool moonlight terrain glaze
    if is_dark:
        hearth_op = "1" if is_home else "0.72"
        sky_fx = f"""
    <!-- 2. Cool Moonlit Terrain Glaze (pulls foreground into serene midnight tones before hearth glows) -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightTerrainGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Cloudless Starlit Sky: Moon Halo & Twinkling Stars -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      <circle cx="932" cy="154" r="105" fill="url(#moonHaloGrad)" class="moon-halo"/>
      {stars_xml}
    </g>"""
        ffly_calm = '' if is_home else ' class="calm-hide"'
        fireflies_layer = f"""
    <!-- 6b. Faint Warm Meadow Fireflies (Dark mode) -->
    <g id="meadow-fireflies"{ffly_calm} style="mix-blend-mode:screen">
      {fireflies_xml}
    </g>"""
        terrain_fx = f"""
    <!-- 6. Warm Flickering Fireplace Glow in Hobbit Windows -->
    <g id="hearth-windows" opacity="{hearth_op}" style="mix-blend-mode:screen">
      {hearth_xml}
    </g>{fireflies_layer}"""
    else:
        birds_layer = f"\n    <!-- 2b. Distant Flock of Tiny Birds (Light mode) -->\n    {build_distant_birds(is_home)}"
        sky_fx = f"""
    <!-- 2. Sparse Happy Floating Clouds across the Clear Blue Sky (filter on static inner <g> for GPU caching) -->
    <g id="day-clouds-fx" mask="url(#behindHillMask)">
      <g class="cloud-1">
        <g filter="url(#happyCloud)">
          <ellipse cx="145" cy="92" rx="145" ry="38" fill="url(#dayCloudGrad)"/>
          <ellipse cx="205" cy="74" rx="95" ry="42" fill="url(#dayCloudGrad)"/>
          <ellipse cx="82" cy="86" rx="85" ry="30" fill="url(#dayCloudGrad)"/>
        </g>
      </g>
      <g class="cloud-2">
        <g filter="url(#happyCloud)">
          <ellipse cx="125" cy="148" rx="125" ry="30" fill="url(#dayCloudGrad)" opacity="0.90"/>
          <ellipse cx="178" cy="134" rx="84" ry="34" fill="url(#dayCloudGrad)" opacity="0.94"/>
        </g>
      </g>
      <g class="cloud-3">
        <g filter="url(#happyCloud)">
          <ellipse cx="130" cy="64" rx="110" ry="26" fill="url(#dayCloudGrad)" opacity="0.86"/>
          <ellipse cx="182" cy="54" rx="72" ry="28" fill="url(#dayCloudGrad)" opacity="0.90"/>
        </g>
      </g>
    </g>{birds_layer}"""
        bfly_op = "1" if is_home else "0.75"
        terrain_fx = f"""
    <!-- 6. Very Tiny Butterflies Flitting Between Garden Flower Patches -->
    <g id="garden-butterflies" opacity="{bfly_op}">
      {butterflies_xml}
    </g>"""

    # Gandalf & decoupled stray fireworks (coprime 67s and 89s cycles; first pop ~10s, second ~45s)
    if is_dark:
        fw1 = build_firework(402, 304, 132, -51.0, "67", "#ffd86b", "#6ee7b7", "#ff8a4c", is_dark)
        fw2 = build_firework(760, 340, 158, -38.0, "89", "#ffe082", "#f472b6", "#7dd3fc", is_dark)
    else:
        fw1 = build_firework(402, 304, 132, -51.0, "67", "#ea580c", "#16a34a", "#dc2626", is_dark)
        fw2 = build_firework(760, 340, 158, -38.0, "89", "#d97706", "#db2777", "#2563eb", is_dark)
    gandalf_calm = '' if is_home else ' class="calm-hide"'
    gandalf_fx = f"""
    <!-- 4. Gandalf's Pointy Hat Peeking Behind the Hill Crest + Occasional Stray Fireworks -->
    <g id="gandalf-and-fireworks"{gandalf_calm} mask="url(#behindHillMask)">
      <g class="gandalf-ride">
        <g class="hat-bob">
          <!-- Classic pointed grey wizard hat; lower half clipped behind the hill crest -->
          <path d="M -9 4 L -3.2 -14 L 3.8 -14 L 8 4 Z" fill="{hat_body}"/>
          <path d="M -9 4 L -3.2 -14 L -0.4 -14 L -4.2 4 Z" fill="{hat_shadow}" opacity="0.65"/>
          <path d="M 3.8 -14 L 8 4" fill="none" stroke="{hat_rim}" stroke-width="1.2" stroke-linecap="round" opacity="{0.68 if is_dark else 0.30}"/>
          <!-- Slightly bent upper tip flexing along the crease in rhythm with the cart bounce -->
          <g class="hat-flop">
            <path d="M -3.2 -13.6 Q -1.2 -19.5 5.2 -23.0 Q 5.6 -18.5 3.8 -13.6 Z" fill="{hat_body}"/>
            <path d="M -3.2 -13.6 Q -1.2 -19.5 5.2 -23.0 Q 1.0 -18.5 -0.4 -13.6 Z" fill="{hat_shadow}" opacity="0.55"/>
            <path d="M 5.1 -22.8 Q 5.5 -18.4 3.8 -13.8" fill="none" stroke="{hat_rim}" stroke-width="1.2" stroke-linecap="round" opacity="{0.74 if is_dark else 0.35}"/>
          </g>
          <ellipse cx="0" cy="4" rx="14" ry="2.6" fill="{hat_shadow}"/>
        </g>
      </g>
      {fw1}
      {fw2}
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_xml}
  </defs>

  <style>
{style_xml}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Hobbiton Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {sky_fx}{gandalf_fx}

    <!-- 5. Occasional Chimney Smoke Puffs -->
    <g id="chimney-smoke">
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
