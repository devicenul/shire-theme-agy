# The Shire

A paired **Light & Dark** Antigravity UI theme set in the rolling green hills of Hobbiton — warm parchment & Bag End green by day, twilight pine & flickering hearth-amber by night, backed by photorealistic matte-painting SVG wallpapers that come quietly to life.

*(Unlike [Plains of Mordor](https://github.com/devicenul/mordor-agy-theme), the Shire actually gets sunshine — so this one ships with both Light and Dark modes under the same **The Shire** preset and switches automatically with your appearance mode.)*

| Light Mode | Dark Mode |
| :---: | :---: |
| ![The Shire — Light](docs/preview-light.jpg) | ![The Shire — Dark](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, chimney smoke curls into the air, hearthlight flickers behind the round windows, and Gandalf's cart quietly ambles along the sunken lane behind the hills.*

## What's Inside

- **Light Mode (`shire-light`)** — Warm Shire parchment (`#efeae0`), oak-bark ink (`#1c261b`), Bag End door green accents (`#296339`), honey-oak inline code (`#6e4209`), and sky-blue links (`#165482`).
  - Clear blue morning sky with sparse, soft-drifting cumulus clouds.
  - Occasional puffs of woodsmoke curling up from the Hobbit-hole chimneys.
  - Very, very tiny butterflies flitting between the garden flowerbeds.
- **Dark Mode (`shire-dark`)** — Deep twilight pine (`#0d1514`), starlight text (`#e5ece8`), warm hearth-amber accents (`#e89b3c`), lantern-gold inline code (`#f2cf7e`), and moonlit-blue links (`#86c1eb`).
  - Cloudless midnight-indigo sky with a glowing moon and gently twinkling stars.
  - Warm fireplace light flickering inside all nine round Hobbit windows and faint warm fireflies drifting over the lower meadow on Home.
  - Occasional chimney smoke rising into the cool night air.
- **Bonus (Home, Both Modes):** Somewhere along the sunken lane behind the rolling hills, Gandalf's cart is winding its way toward Bag End — you'll only ever catch the pointed tip of his grey hat bobbing from *behind* the hilltops, and once in a long while a stray firework pops off from the cart and bursts into the sky. Chat surfaces use a calmer profile with reduced particle density for distraction-free reading.

All color pairs pass WCAG 2.1 contrast checks automatically, all four SVGs stay well under the `400 KiB` budget (`~250–266 KiB`, zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `shire-theme.zip` from the [Releases](https://github.com/devicenul/shire-theme-agy/releases) page — or if you want the whole fellowship of themes in one go, grab the all-in-one [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/the-shire/
     plugin.json
     README.md
     themes/
       shire-light.json
       shire-dark.json
     assets/
       shire-light-home.svg
       shire-light-chat.svg
       shire-dark-home.svg
       shire-dark-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/shire-theme-agy.git
mkdir -p ~/.gemini/config/plugins/the-shire
cp -r shire-theme-agy/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/the-shire/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **The Shire**, and click **Apply** on the theme card (or select **The Shire** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to see both the Light and Dark backdrops.
- **Revert:** Switch back to `Default` (or any other theme) under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/the-shire/`.

## Tweaking & Rebuilding

Everything builds deterministically with stdlib Python 3 — no external packages needed:

```bash
python3 -B tools/generate.py
```

This regenerates both theme JSONs and all four animated SVGs, and runs WCAG contrast, XML well-formedness, and `<= 400 KiB` SVG budget checks (the same checks enforced in [CI](.github/workflows/build.yml)).
