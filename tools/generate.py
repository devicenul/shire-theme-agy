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
        "sidebar": "#d9d1c0",
        "card": "#faf8f3",
        "homeGlow": "#68a64c26",
        "border": "#3645303d",
        "cardBorder": "#3645304d",
        "link": "#165482",
        "success": "#1f6135",
        "warning": "#8a5200",
        "error": "#a82c24",
        "sidebarStrong": "#cbc2ae",
        "cardStrong": "#f1ede4",
        "borderStrong": "#2a382561",
        "cardBorderStrong": "#2a382573",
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
    """Cozy woodsmoke drifting lazily from the 5 Hobbit-hole chimneys."""
    if is_dark:
        chimneys = [
            # (x, y, scale, cycle_s, delay_s, drift_cls, puff_count)
            (38, 358, 1.05, 23.9, -2.3, "smoke-puff-a", 3),
            (432, 392, 0.78, 31.3, -14.7, "smoke-puff-b", 2),
            (576, 412, 0.64, 37.1, -26.5, "smoke-puff-c", 2),
            (934, 456, 0.72, 29.7, -8.4, "smoke-puff-b", 3),
            (1054, 438, 1.15, 19.3, -11.9, "smoke-puff-a", 3),
        ]
        fill = "#bcccd9"
        base_op = "0.48" if is_home else "0.34"
    else:
        chimneys = [
            # Continuous gentle Hobbiton woodsmoke in daylight (coprime 13.7–21.1s cycles)
            (38, 358, 1.12, 15.7, -2.3, "smoke-puff-a", 4),
            (432, 392, 0.88, 17.9, -6.7, "smoke-puff-b", 3),
            (576, 412, 0.76, 21.1, -11.5, "smoke-puff-c", 3),
            (934, 456, 0.84, 16.3, -4.4, "smoke-puff-b", 3),
            (1054, 438, 1.24, 13.7, -1.9, "smoke-puff-a", 4),
        ]
        fill = "#ffffff"
        base_op = "0.88" if is_home else "0.68"
    parts = []
    for idx, (cx, cy, sc, dur, delay, cls, count) in enumerate(chimneys):
        n_puffs = count if is_home else max(2, count - 1)
        puffs = []
        for p in range(n_puffs):
            if is_dark:
                p_delay = delay - (p * (1.35 + (idx % 3) * 0.35))
                r = 5.2 + p * 1.25
            else:
                # Evenly stagger puffs across the cycle so chimneys always emit a gentle curling trail
                p_delay = delay - (p * (dur / n_puffs))
                r = 6.2 + (p % 3) * 1.35
            static_cls = " smoke-static" if p == 0 else ""
            puffs.append(
                f'<circle cx="0" cy="0" r="{r:.1f}" fill="{fill}" class="{cls}{static_cls}" '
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
        (58, 42, 1.2, 7.3, -0.5), (122, 86, 1.0, 9.7, -2.1), (186, 34, 1.3, 10.9, -4.0),
        (248, 118, 0.9, 8.3, -1.4), (305, 62, 1.1, 12.1, -3.2), (368, 28, 1.4, 9.1, -0.8),
        (422, 95, 1.0, 11.3, -5.1), (478, 52, 1.2, 7.9, -2.6), (534, 148, 0.9, 10.3, -1.1),
        (590, 38, 1.3, 11.7, -3.9), (642, 108, 1.0, 7.7, -2.0), (698, 66, 1.1, 12.7, -4.7),
        (752, 26, 1.2, 8.9, -1.8), (804, 134, 0.9, 10.1, -3.5), (846, 78, 1.1, 8.1, -0.3),
        (1038, 46, 1.3, 9.5, -2.9), (1094, 112, 1.0, 11.5, -4.2), (1148, 36, 1.2, 7.5, -1.6),
        (1204, 88, 1.1, 12.3, -5.5), (1262, 54, 1.3, 8.7, -0.9), (1308, 128, 0.9, 10.7, -3.1),
        (88, 168, 0.9, 9.9, -2.4), (218, 186, 1.0, 11.1, -4.5), (392, 178, 0.9, 8.5, -1.3),
        (556, 214, 0.85, 11.9, -3.7), (724, 198, 0.95, 7.9, -0.7), (1012, 206, 0.9, 9.3, -2.8),
        (1176, 192, 1.0, 10.5, -4.9), (1288, 224, 0.85, 8.3, -1.5),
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
    """Faint warm golden-green fireflies drifting over the lower Hobbiton meadow (Dark mode)."""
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


def build_butterflies() -> str:
    """Tiny muted Shire butterflies in 4 naturalistic species with staggered cycles and depth parallax (Light mode)."""
    species = {
        # (forewing, hindwing, tip_color_or_None) — muted, naturalistic tones (never bright/cartoonish)
        "brimstone": ("#ddd07e", "#c9b864", None),
        "cabbage_white": ("#eceae0", "#dedbd0", "#5b6159"),
        "common_blue": ("#93b4cc", "#7498b3", None),
        "tortoiseshell": ("#c98352", "#a86239", "#4f3728"),
    }
    # (x, y, species_key, scale, path_cls, path_dur, delay, flap_dur)
    flies = [
        (92, 476, "brimstone", 1.42, "bfly-a", 19.3, -2.7, 0.28),
        (236, 434, "cabbage_white", 0.92, "bfly-d", 37.9, -18.4, 0.40),
        (528, 466, "common_blue", 0.96, "bfly-d", 43.7, -31.2, 0.39),
        (726, 568, "brimstone", 1.24, "bfly-c", 23.9, -5.8, 0.32),
        (764, 582, "common_blue", 1.18, "bfly-a", 29.3, -8.1, 0.34),
        (798, 562, "cabbage_white", 1.22, "bfly-b", 31.7, -11.4, 0.33),
        (1018, 608, "tortoiseshell", 1.46, "bfly-b", 26.9, -15.3, 0.29),
        (1184, 654, "tortoiseshell", 1.36, "bfly-c", 34.1, -22.6, 0.30),
    ]
    out = []
    for x, y, sp_key, sc, cls, dur, delay, flap_dur in flies:
        fore, hind, tip = species[sp_key]
        tips_xml = (
            f'<circle cx="-2.85" cy="-0.92" r="0.45" fill="{tip}" opacity="0.62"/>'
            f'<circle cx="2.85" cy="-0.92" r="0.45" fill="{tip}" opacity="0.62"/>'
            if tip
            else ""
        )
        out.append(
            f'<g transform="translate({x},{y}) scale({sc:.2f})">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<g class="wing-flap" style="animation-duration:{flap_dur:.2f}s;animation-delay:{delay:.1f}s">'
            f'<g opacity="0.78">'
            f'<ellipse cx="-1.15" cy="0.72" rx="1.20" ry="0.78" fill="{hind}" transform="rotate(16 -1.15 0.72)"/>'
            f'<ellipse cx="1.15" cy="0.72" rx="1.20" ry="0.78" fill="{hind}" transform="rotate(-16 1.15 0.72)"/>'
            f'<ellipse cx="-1.55" cy="-0.45" rx="1.75" ry="0.95" fill="{fore}" transform="rotate(-22 -1.55 -0.45)"/>'
            f'<ellipse cx="1.55" cy="-0.45" rx="1.75" ry="0.95" fill="{fore}" transform="rotate(22 1.55 -0.45)"/>'
            f"{tips_xml}"
            f'<ellipse cx="0" cy="0.1" rx="0.30" ry="1.20" fill="#3a352f"/>'
            f"</g></g></g></g>"
        )
    return "\n      ".join(out)


def build_distant_birds(is_home: bool) -> str:
    """Distant flock of 4 tiny atmospheric birds gliding peacefully across the far Shire hills (Light mode)."""
    # (dx, dy, scale, flap_dur, flap_delay)
    flock = [
        (0, 0, 0.92, 0.89, -0.14),
        (-18, 9, 0.80, 1.03, -0.52),
        (-34, -7, 0.72, 0.97, -0.78),
        (-52, 5, 0.64, 1.13, -0.31),
    ]
    birds_xml = "\n        ".join(
        f'<g transform="translate({dx},{dy}) scale({sc:.2f})">'
        f'<path d="M -4.0 0.8 Q -2.0 -1.6 0 0 Q 2.0 -1.6 4.0 0.8" fill="none" stroke="#536270" '
        f'stroke-width="1.05" stroke-linecap="round" class="flock-wing" '
        f'style="animation-duration:{f_dur:.2f}s;animation-delay:{f_del:.2f}s"/>'
        f"</g>"
        for dx, dy, sc, f_dur, f_del in flock
    )
    calm_cls = '' if is_home else ' class="calm-hide"'
    return (
        f'<g id="distant-bird-flock"{calm_cls} mask="url(#behindHillMask)" opacity="0.56">\n'
        '      <g class="flock-glide">\n'
        f'        {birds_xml}\n'
        '      </g>\n'
        '    </g>'
    )


def build_firework(
    fx: int,
    fy: int,
    top_y: int,
    slot_tag: str,
    is_dark: bool,
    variant_idx: int,
) -> str:
    """A single stray Gandalf firework launching from the cart's position and blooming into asymmetric drooping willow arcs + falling embers."""
    dy = top_y - fy  # negative rise distance
    op = "0.94" if is_dark else "0.56"
    blend_attr = ' style="mix-blend-mode:screen"' if is_dark else ""
    c_gold = "#ffd86b" if is_dark else "#d9822b"
    c_cream = "#fff4d0" if is_dark else "#f5cf7a"
    c_amber = "#ff9c4a" if is_dark else "#c86428"
    c_accent = "#ff7847" if is_dark else "#b84b2c"
    rise_stroke = "#ffd86b" if is_dark else "#c96f28"
    rise_tip = "#fff7d6" if is_dark else "#f2c66d"

    # 7-8 asymmetric drooping quadratic willow arcs (44-68px long, gentle parabolic droop — no hairpin loops)
    if variant_idx == 1:
        arcs = [
            # (ctrl_x, ctrl_y, end_x, end_y, color, stroke_w)
            (22, -26, 48, 8, c_gold, 1.10),
            (-24, -24, -52, 12, c_cream, 1.05),
            (32, -14, 62, 22, c_amber, 0.95),
            (-30, -10, -56, 24, c_gold, 0.95),
            (12, -28, 28, -6, c_cream, 0.90),
            (-14, -26, -30, -2, c_accent, 0.90),
            (18, -4, 34, 30, c_amber, 0.85),
            (-16, -4, -30, 28, c_gold, 0.85),
        ]
    else:
        arcs = [
            (-22, -28, -50, 10, c_gold, 1.10),
            (26, -22, 54, 14, c_cream, 1.05),
            (-32, -12, -60, 20, c_amber, 0.95),
            (28, -8, 54, 26, c_gold, 0.95),
            (-12, -26, -26, -4, c_cream, 0.90),
            (16, -26, 32, 0, c_accent, 0.90),
            (-18, -4, -32, 28, c_amber, 0.85),
        ]

    arc_paths = []
    ember_dots = []
    arc_op = "0.78" if is_dark else "0.62"
    for cx, cy, ex, ey, col, sw in arcs:
        arc_paths.append(
            f'<path d="M 0 0 Q {cx} {cy} {ex} {ey}" pathLength="100" fill="none" stroke="{col}" '
            f'stroke-width="{sw:.2f}" stroke-linecap="round" stroke-dasharray="100" stroke-opacity="{arc_op}" '
            f'class="fw-arc-{slot_tag}"/>'
        )
        # Falling ember at willow tip (+ subtle halo in Dark mode)
        if is_dark:
            ember_dots.append(
                f'<circle cx="{ex}" cy="{ey}" r="3.6" fill="{col}" opacity="0.30"/>'
                f'<circle cx="{ex}" cy="{ey}" r="1.45" fill="{c_cream}"/>'
            )
        else:
            ember_dots.append(
                f'<circle cx="{ex}" cy="{ey}" r="1.35" fill="{col}" opacity="0.88"/>'
            )
        # Trailing sparks along the droop (t=0.55 and t=0.80)
        for t_s, r_s, o_s in ((0.55, 0.85, 0.65), (0.80, 1.05, 0.82)):
            mt = 1.0 - t_s
            sx = round(2 * mt * t_s * cx + t_s * t_s * ex, 1)
            sy = round(2 * mt * t_s * cy + t_s * t_s * ey, 1)
            ember_dots.append(
                f'<circle cx="{sx}" cy="{sy}" r="{r_s}" fill="{c_gold}" opacity="{o_s}"/>'
            )

    arcs_xml = "\n            ".join(arc_paths)
    embers_xml = "\n            ".join(ember_dots)
    glow_xml = '<circle cx="0" cy="0" r="24" fill="url(#fwGlow)" class="fw-flash-' + slot_tag + '"/>' if is_dark else ""
    return f"""
      <g opacity="{op}"{blend_attr}>
        <!-- Ascending spark streak from Gandalf's cart behind the hill -->
        <g transform="translate({fx},{fy})">
          <g class="fw-rise-{slot_tag}" style="--fw-dy:{dy}px">
            <line x1="0" y1="0" x2="0.8" y2="16" stroke="{rise_stroke}" stroke-width="1.5" stroke-linecap="round"/>
            <circle cx="0" cy="0" r="1.8" fill="{rise_tip}"/>
          </g>
        </g>
        <!-- Sky burst of asymmetric drooping willow arcs + falling embers -->
        <g transform="translate({fx - 8},{top_y})">
          <g class="fw-burst-{slot_tag}">
            {glow_xml}
            {arcs_xml}
          </g>
          <g class="fw-embers-{slot_tag}">
            {embers_xml}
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
    butterflies_xml = build_butterflies() if (not is_dark) else ""
    calm_cls = '' if is_home else ' class="calm-hide"'

    base_bg = "#0d1514" if is_dark else "#efeae0"
    hat_body = "#1b232e" if is_dark else "#596573"
    hat_shadow = "#131922" if is_dark else "#424d59"
    hat_rim = "#8fa8c8" if is_dark else "#8c96a6"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    # Conditional <defs> per (variant, surface)
    defs_parts = [
        """    <filter id="smokeBlur" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.4"/>
    </filter>"""
    ]
    if is_dark:
        defs_parts.append(
            """    <filter id="blurTight" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>"""
        )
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
            """    <!-- Soft multi-lobe day cloud gradients (zero feTurbulence per-frame cost) -->
    <radialGradient id="dayCloudGrad" cx="50%" cy="40%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.92"/>
      <stop offset="46%" stop-color="#f7fafd" stop-opacity="0.72"/>
      <stop offset="76%" stop-color="#e5f0f9" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#d6e8f7" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="dayCloudShade" cx="50%" cy="55%" r="50%">
      <stop offset="0%" stop-color="#dce8f4" stop-opacity="0.56"/>
      <stop offset="55%" stop-color="#d4e3f2" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#c9dcf0" stop-opacity="0"/>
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
    </radialGradient>
    <radialGradient id="fwGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4bf" stop-opacity="0.72"/>
      <stop offset="45%" stop-color="#ffb84d" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#ff7a24" stop-opacity="0"/>
    </radialGradient>"""
        )
    if is_home:
        defs_parts.append(
            f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{base_bg}" stop-opacity="0.68"/>
      <stop offset="82%" stop-color="{base_bg}" stop-opacity="0.96"/>
      <stop offset="96%" stop-color="{base_bg}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
        )
    else:
        defs_parts.append(
            f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.12 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.28 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.50 if is_dark else 0.22}"/>
    </radialGradient>"""
        )
    defs_xml = "\n".join(defs_parts)

    # Conditional <style> per (variant, surface)
    smoke_css = (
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
        if is_dark
        else """    /* Cozy Continuous Hobbiton Chimney Woodsmoke (3 asynchronous S-curve drift patterns) */
    @keyframes smokeDriftA {
      0% { transform: translate(0px, 0px) scale(0.46); opacity: 0; }
      16% { transform: translate(8px, -16px) scale(0.95); opacity: 0.86; }
      54% { transform: translate(24px, -42px) scale(1.65); opacity: 0.48; }
      84% { transform: translate(18px, -66px) scale(2.15); opacity: 0.16; }
      100% { transform: translate(28px, -82px) scale(2.45); opacity: 0; }
    }
    @keyframes smokeDriftB {
      0% { transform: translate(0px, 0px) scale(0.44); opacity: 0; }
      18% { transform: translate(-7px, -15px) scale(0.92); opacity: 0.82; }
      56% { transform: translate(12px, -38px) scale(1.56); opacity: 0.44; }
      85% { transform: translate(24px, -60px) scale(2.05); opacity: 0.14; }
      100% { transform: translate(16px, -74px) scale(2.35); opacity: 0; }
    }
    @keyframes smokeDriftC {
      0% { transform: translate(0px, 0px) scale(0.42); opacity: 0; }
      20% { transform: translate(12px, -14px) scale(0.88); opacity: 0.78; }
      58% { transform: translate(26px, -36px) scale(1.48); opacity: 0.40; }
      86% { transform: translate(20px, -56px) scale(1.92); opacity: 0.12; }
      100% { transform: translate(30px, -68px) scale(2.20); opacity: 0; }
    }
    .smoke-puff-a { animation: smokeDriftA 15.7s ease-out infinite; }
    .smoke-puff-b { animation: smokeDriftB 17.9s ease-out infinite; }
    .smoke-puff-c { animation: smokeDriftC 21.1s ease-out infinite; }"""
    )
    style_parts = [smoke_css]

    reduced_parts = [
        "      * { animation: none !important; }",
        "      .smoke-puff-a, .smoke-puff-b, .smoke-puff-c { opacity: 0; }",
        "      .smoke-static { transform: translate(10px, -16px) scale(0.92); opacity: 0.50; }",
    ]

    if not is_dark:
        style_parts.append(
            """    /* Sparse Soft Clouds (Light) — off-canvas entry/exit */
    @keyframes cloudFloat {
      0% { transform: translateX(-460px); opacity: 0; }
      5% { opacity: 0.90; }
      94% { opacity: 0.90; }
      100% { transform: translateX(1500px); opacity: 0; }
    }
    .cloud-1 { animation: cloudFloat 137s linear infinite -24s; }
    .cloud-2 { animation: cloudFloat 167s linear infinite -92s; }
    .cloud-3 { animation: cloudFloat 151s linear infinite -130s; }"""
        )
        reduced_parts.extend([
            "      .cloud-1 { transform: translateX(180px); opacity: 0.86; }",
            "      .cloud-2 { transform: translateX(780px); opacity: 0.80; }",
            "      .cloud-3 { transform: translateX(1060px); opacity: 0.72; }",
        ])
        style_parts.append(
            """    /* Tiny Muted Garden Butterflies (Light mode) */
    @keyframes bflyPathA {
      0%, 4% { transform: translate(-10px, 6px) rotate(-6deg); opacity: 0; }
      12% { transform: translate(4px, -4px) rotate(8deg); opacity: 0.92; }
      34% { transform: translate(24px, -14px) rotate(-7deg); opacity: 0.96; }
      58% { transform: translate(44px, -5px) rotate(9deg); opacity: 0.92; }
      74% { transform: translate(56px, -16px) rotate(-5deg); opacity: 0.78; }
      84%, 100% { transform: translate(68px, -22px) rotate(4deg); opacity: 0; }
    }
    @keyframes bflyPathB {
      0%, 6% { transform: translate(12px, 5px) rotate(6deg); opacity: 0; }
      14% { transform: translate(-4px, -5px) rotate(-9deg); opacity: 0.90; }
      38% { transform: translate(-26px, -15px) rotate(7deg); opacity: 0.95; }
      60% { transform: translate(-42px, -4px) rotate(-8deg); opacity: 0.88; }
      76% { transform: translate(-28px, -18px) rotate(5deg); opacity: 0.76; }
      86%, 100% { transform: translate(-18px, -26px) rotate(-4deg); opacity: 0; }
    }
    @keyframes bflyPathC {
      0%, 8% { transform: translate(-6px, 8px) rotate(-4deg); opacity: 0; }
      16% { transform: translate(10px, -6px) rotate(10deg); opacity: 0.90; }
      40% { transform: translate(28px, -12px) rotate(-8deg); opacity: 0.95; }
      62% { transform: translate(14px, -2px) rotate(7deg); opacity: 0.90; }
      78% { transform: translate(-4px, -14px) rotate(-6deg); opacity: 0.76; }
      88%, 100% { transform: translate(-16px, -20px) rotate(3deg); opacity: 0; }
    }
    @keyframes bflyPathD {
      0%, 10% { transform: translate(0px, 4px) rotate(4deg); opacity: 0; }
      20% { transform: translate(16px, -7px) rotate(-7deg); opacity: 0.84; }
      48% { transform: translate(34px, -11px) rotate(6deg); opacity: 0.88; }
      72% { transform: translate(48px, -4px) rotate(-5deg); opacity: 0.76; }
      86%, 100% { transform: translate(60px, -10px) rotate(3deg); opacity: 0; }
    }
    @keyframes wingFlap {
      0%, 18%, 100% { transform: scaleX(1); }
      52% { transform: scaleX(0.34); }
      78% { transform: scaleX(0.96); }
    }
    .bfly-a { transform-box: fill-box; transform-origin: center; animation: bflyPathA 19.3s ease-in-out infinite; }
    .bfly-b { transform-box: fill-box; transform-origin: center; animation: bflyPathB 26.9s ease-in-out infinite; }
    .bfly-c { transform-box: fill-box; transform-origin: center; animation: bflyPathC 23.9s ease-in-out infinite; }
    .bfly-d { transform-box: fill-box; transform-origin: center; animation: bflyPathD 37.9s ease-in-out infinite; }
    .wing-flap { transform-box: fill-box; transform-origin: center; animation: wingFlap 0.32s ease-in-out infinite; }

    /* Distant Flock of Tiny Birds Gliding Across the Far Hills (73s prime cycle) */
    @keyframes flockGlide {
      0%, 28% { transform: translate(160px, 232px); opacity: 0; }
      34% { transform: translate(275px, 224px); opacity: 0.86; }
      54% { transform: translate(625px, 204px); opacity: 0.88; }
      70% { transform: translate(910px, 192px); opacity: 0.80; }
      76%, 100% { transform: translate(1040px, 186px); opacity: 0; }
    }
    @keyframes flockWing {
      0%, 100% { transform: scaleY(1); }
      28% { transform: scaleY(0.28); }
      56% { transform: scaleY(0.95); }
      78% { transform: scaleY(0.76); }
    }
    .flock-glide { animation: flockGlide 73s linear infinite -14s; }
    .flock-wing { transform-box: fill-box; transform-origin: center; animation: flockWing 0.97s ease-in-out infinite; }"""
        )
        reduced_parts.extend([
            "      .bfly-a, .bfly-b, .bfly-c, .bfly-d { opacity: 0.55; }",
            "      .flock-glide { opacity: 0; display: none; }",
        ])
    else:
        style_parts.append(
            """    /* Night Moon Halo, Calm Twinkling Stars and Hearth Windows */
    @keyframes moonBreathe {
      0%, 100% { opacity: 0.85; }
      50% { opacity: 0.97; }
    }
    @keyframes starTwinkle {
      0%, 100% { opacity: 0.56; }
      50% { opacity: 0.94; }
    }
    @keyframes starTwinkleB {
      0%, 100% { opacity: 0.62; }
      34% { opacity: 0.95; }
      72% { opacity: 0.54; }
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
    .moon-halo { animation: moonBreathe 31s ease-in-out infinite -8.3s; }
    .star-twinkle { animation: starTwinkle 9.1s ease-in-out infinite; }
    .star-twinkle-b { animation: starTwinkleB 10.7s ease-in-out infinite; }
    .hearth-a { animation: hearthFlickerA 4.3s ease-in-out infinite; }
    .hearth-b { animation: hearthFlickerB 6.7s ease-in-out infinite; }
    .hearth-c { animation: hearthFlickerC 5.9s ease-in-out infinite; }"""
        )
        reduced_parts.extend([
            "      .hearth-a, .hearth-b, .hearth-c { opacity: 0.90; }",
            "      .star-twinkle, .star-twinkle-b { opacity: 0.78; }",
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
        """    /* Rare Easter Egg: Gandalf's Distant Cart and Hat Peeking Behind the Far Hill Crest (168s cycle, visible ~29%) */
    @keyframes gandalfRide {
      0% { transform: translate(332px, 314px); opacity: 0; }
      2% { transform: translate(365px, 305px); opacity: 0.92; }
      6% { transform: translate(448px, 303px); opacity: 0.92; }
      10% { transform: translate(535px, 313px); opacity: 0.92; }
      14% { transform: translate(615px, 318px); opacity: 0.92; }
      18% { transform: translate(705px, 335px); opacity: 0.92; }
      22% { transform: translate(792px, 337px); opacity: 0.92; }
      26% { transform: translate(876px, 342px); opacity: 0.92; }
      29% { transform: translate(962px, 357px); opacity: 0.85; }
      31%, 100% { transform: translate(1010px, 372px); opacity: 0; }
    }
    @keyframes hatBob {
      0%, 100% { transform: translateY(0px) rotate(-0.7deg); }
      22% { transform: translateY(-1.2px) rotate(0.9deg); }
      48% { transform: translateY(-0.3px) rotate(-0.5deg); }
      72% { transform: translateY(-1.4px) rotate(1.0deg); }
    }
    @keyframes hatFlop {
      0%, 100% { transform: rotate(-2.0deg); }
      24% { transform: rotate(3.8deg); }
      52% { transform: rotate(-1.2deg); }
      76% { transform: rotate(4.4deg); }
    }
    .gandalf-ride { animation: gandalfRide 168s linear infinite -10.0s; }
    .hat-bob { transform-box: fill-box; transform-origin: center bottom; animation: hatBob 3.1s ease-in-out infinite; }
    .hat-flop { transform-origin: 0.2px -14px; animation: hatFlop 3.1s ease-in-out infinite -0.26s; }

    /* Synced Stray Fireworks Launching from Gandalf's Cart at 8% (x=491) and 20.5% (x=759) of the 168s ride */
    @keyframes fwRise1 {
      0%, 7.7% { transform: translate(0px, 0px); opacity: 0; }
      7.9% { transform: translate(0px, 0px); opacity: 0.95; }
      8.55% { transform: translate(-8px, var(--fw-dy)); opacity: 0.95; }
      8.75%, 100% { transform: translate(-8px, var(--fw-dy)); opacity: 0; }
    }
    @keyframes fwBurst1 {
      0%, 8.45% { transform: translateY(0px); opacity: 0; }
      8.65% { transform: translateY(0px); opacity: 1; }
      9.60% { transform: translateY(6px); opacity: 0.82; }
      10.55%, 100% { transform: translateY(15px); opacity: 0; }
    }
    @keyframes fwArc1 {
      0%, 8.45% { stroke-dashoffset: 100; }
      9.25% { stroke-dashoffset: 0; }
      100% { stroke-dashoffset: 0; }
    }
    @keyframes fwFlash1 {
      0%, 8.45% { opacity: 0; }
      8.65% { opacity: 0.90; }
      9.15%, 100% { opacity: 0; }
    }
    @keyframes fwEmbers1 {
      0%, 8.85% { transform: translateY(0px); opacity: 0; }
      9.20% { transform: translateY(3px); opacity: 0.92; }
      10.20% { transform: translateY(15px); opacity: 0.45; }
      10.95%, 100% { transform: translateY(25px); opacity: 0; }
    }
    @keyframes fwRise2 {
      0%, 20.2% { transform: translate(0px, 0px); opacity: 0; }
      20.4% { transform: translate(0px, 0px); opacity: 0.95; }
      21.05% { transform: translate(-8px, var(--fw-dy)); opacity: 0.95; }
      21.25%, 100% { transform: translate(-8px, var(--fw-dy)); opacity: 0; }
    }
    @keyframes fwBurst2 {
      0%, 20.95% { transform: translateY(0px); opacity: 0; }
      21.15% { transform: translateY(0px); opacity: 1; }
      22.10% { transform: translateY(6px); opacity: 0.82; }
      23.05%, 100% { transform: translateY(15px); opacity: 0; }
    }
    @keyframes fwArc2 {
      0%, 20.95% { stroke-dashoffset: 100; }
      21.75% { stroke-dashoffset: 0; }
      100% { stroke-dashoffset: 0; }
    }
    @keyframes fwFlash2 {
      0%, 20.95% { opacity: 0; }
      21.15% { opacity: 0.90; }
      21.65%, 100% { opacity: 0; }
    }
    @keyframes fwEmbers2 {
      0%, 21.35% { transform: translateY(0px); opacity: 0; }
      21.70% { transform: translateY(3px); opacity: 0.92; }
      22.70% { transform: translateY(15px); opacity: 0.45; }
      23.45%, 100% { transform: translateY(25px); opacity: 0; }
    }
    .fw-rise-1 { animation: fwRise1 168s linear infinite -10.0s; }
    .fw-burst-1 { animation: fwBurst1 168s linear infinite -10.0s; }
    .fw-arc-1 { animation: fwArc1 168s linear infinite -10.0s; }
    .fw-flash-1 { animation: fwFlash1 168s linear infinite -10.0s; }
    .fw-embers-1 { animation: fwEmbers1 168s linear infinite -10.0s; }
    .fw-rise-2 { animation: fwRise2 168s linear infinite -10.0s; }
    .fw-burst-2 { animation: fwBurst2 168s linear infinite -10.0s; }
    .fw-arc-2 { animation: fwArc2 168s linear infinite -10.0s; }
    .fw-flash-2 { animation: fwFlash2 168s linear infinite -10.0s; }
    .fw-embers-2 { animation: fwEmbers2 168s linear infinite -10.0s; }"""
    )
    reduced_parts.extend([
        "      .gandalf-ride { opacity: 0; display: none; }",
        "      .fw-rise-1, .fw-burst-1, .fw-embers-1, .fw-rise-2, .fw-burst-2, .fw-embers-2 { opacity: 0; display: none; }",
    ])

    style_xml = "\n\n".join(style_parts) + "\n\n    @media (prefers-reduced-motion: reduce) {\n" + "\n".join(reduced_parts) + "\n    }"

    # Surface-specific fade / readability glaze
    if is_home:
        extra_fade = (
            f'<rect x="0" y="500" width="1344" height="208" fill="url(#homeBottomFade)"/>\n'
            f'  <rect x="0" y="707" width="1344" height="49" fill="{base_bg}"/>'
        )
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    # Day clouds vs Night moon halo + stars + cool moonlight terrain glaze
    if is_dark:
        hearth_op = "1" if is_home else "0.78"
        sky_fx = f"""
    <!-- 2. Cool Moonlit Terrain Glaze (pulls foreground into serene midnight tones before hearth glows) -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightTerrainGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Cloudless Starlit Sky: Moon Halo & Twinkling Stars -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      <circle cx="932" cy="154" r="105" fill="url(#moonHaloGrad)" class="moon-halo"/>
      {stars_xml}
    </g>"""
        fireflies_layer = f"""
    <!-- 6b. Faint Warm Meadow Fireflies (Dark mode) -->
    <g id="meadow-fireflies"{calm_cls} style="mix-blend-mode:screen">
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
    <!-- 2. Sparse Soft Floating Clouds across the Clear Blue Sky (asymmetric multi-puff cumulus, zero feTurbulence) -->
    <g id="day-clouds-fx" opacity="0.82">
      <g class="cloud-1">
        <ellipse cx="165" cy="102" rx="140" ry="20" fill="url(#dayCloudShade)"/>
        <ellipse cx="110" cy="90" rx="88" ry="24" fill="url(#dayCloudGrad)" opacity="0.82"/>
        <ellipse cx="176" cy="76" rx="74" ry="36" fill="url(#dayCloudGrad)" opacity="0.92"/>
        <ellipse cx="232" cy="84" rx="68" ry="28" fill="url(#dayCloudGrad)" opacity="0.86"/>
        <ellipse cx="62" cy="94" rx="64" ry="18" fill="url(#dayCloudGrad)" opacity="0.68"/>
        <ellipse cx="290" cy="96" rx="58" ry="16" fill="url(#dayCloudGrad)" opacity="0.62"/>
        <ellipse cx="142" cy="70" rx="52" ry="26" fill="url(#dayCloudGrad)" opacity="0.78"/>
      </g>
      <g class="cloud-2">
        <ellipse cx="152" cy="154" rx="124" ry="16" fill="url(#dayCloudShade)"/>
        <ellipse cx="96" cy="148" rx="72" ry="18" fill="url(#dayCloudGrad)" opacity="0.74"/>
        <ellipse cx="156" cy="136" rx="68" ry="30" fill="url(#dayCloudGrad)" opacity="0.88"/>
        <ellipse cx="208" cy="142" rx="58" ry="22" fill="url(#dayCloudGrad)" opacity="0.82"/>
        <ellipse cx="256" cy="150" rx="52" ry="14" fill="url(#dayCloudGrad)" opacity="0.58"/>
        <ellipse cx="128" cy="132" rx="44" ry="20" fill="url(#dayCloudGrad)" opacity="0.72"/>
      </g>
      <g class="cloud-3">
        <ellipse cx="148" cy="72" rx="108" ry="14" fill="url(#dayCloudShade)"/>
        <ellipse cx="104" cy="66" rx="66" ry="18" fill="url(#dayCloudGrad)" opacity="0.72"/>
        <ellipse cx="164" cy="56" rx="60" ry="24" fill="url(#dayCloudGrad)" opacity="0.84"/>
        <ellipse cx="212" cy="64" rx="52" ry="16" fill="url(#dayCloudGrad)" opacity="0.68"/>
      </g>
    </g>{birds_layer}"""
        terrain_fx = f"""
    <!-- 6. Very Tiny Muted Butterflies Flitting Between Garden Flower Patches (Light mode) -->
    <g id="garden-butterflies"{calm_cls}>
      {butterflies_xml}
    </g>"""

    # Gandalf & synced stray fireworks (tagged calm-hide in Chat so Calm Chat can hide them dynamically)
    fw1 = build_firework(491, 309, 140, "1", is_dark, 1)
    fw2 = build_firework(759, 337, 162, "2", is_dark, 2)
    gandalf_fx = f"""
    <!-- 4. Rare Easter Egg: Gandalf's Distant Cart & Hat Peeking Behind the Hill Crest + Synced Willow Fireworks -->
    <g id="gandalf-and-fireworks"{calm_cls} mask="url(#behindHillMask)">
      <g class="gandalf-ride">
        <g transform="scale(0.5)">
          <!-- Subtle distant cart bundle & pony silhouette along the ridge -->
          <path d="M -22 4 L -19 -5 L -7 -6 L -4 4 Z" fill="{hat_shadow}" opacity="0.82"/>
          <path d="M 14 4 L 17 -6 L 20 -9 L 21 -6 L 24 -3 L 22 4 Z" fill="{hat_shadow}" opacity="0.78"/>
          <g class="hat-bob">
            <!-- Realistic-scale distant pointed wizard hat (~11px tall at 0.5x) -->
            <path d="M -8 4 L -3.0 -13.5 L 3.4 -13.5 L 7.5 4 Z" fill="{hat_body}"/>
            <path d="M -8 4 L -3.0 -13.5 L -0.4 -13.5 L -3.8 4 Z" fill="{hat_shadow}" opacity="0.70"/>
            <path d="M 3.4 -13.5 L 7.5 4" fill="none" stroke="{hat_rim}" stroke-width="0.9" stroke-linecap="round" opacity="{0.28 if is_dark else 0.18}"/>
            <!-- Subtle flex on bent hat tip -->
            <g class="hat-flop">
              <path d="M -3.0 -13.2 Q -1.2 -18.8 4.8 -22.0 Q 5.2 -17.8 3.4 -13.2 Z" fill="{hat_body}"/>
              <path d="M -3.0 -13.2 Q -1.2 -18.8 4.8 -22.0 Q 0.8 -17.8 -0.4 -13.2 Z" fill="{hat_shadow}" opacity="0.60"/>
              <path d="M 4.7 -21.8 Q 5.1 -17.6 3.4 -13.4" fill="none" stroke="{hat_rim}" stroke-width="0.9" stroke-linecap="round" opacity="{0.30 if is_dark else 0.20}"/>
            </g>
            <ellipse cx="0" cy="4" rx="13" ry="2.4" fill="{hat_shadow}"/>
          </g>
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
