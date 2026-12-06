# omarchy-bitcoin-theme

A dark Bitcoin theme for [Omarchy](https://learn.omacom.io): near-black surfaces, warm off-white
text, and one accent, Bitcoin orange `#f7931a`.

![preview](preview.png)

## Install

From the Omarchy menu: **Install > Theme**, then paste the repository URL:

```
https://github.com/RuneStone0/omarchy-bitcoin-theme
```

Or by hand:

```bash
git clone https://github.com/RuneStone0/omarchy-bitcoin-theme \
  ~/.config/omarchy/themes/bitcoin
```

Then pick **bitcoin** in the theme menu (`Super + Space` > Style > Theme, or `omarchy-theme-set
bitcoin`).

## What is in here

| file | what it does |
|---|---|
| `colors.toml` | the palette: background, foreground, accent, selection, muted, the 16 ANSI colours and the semantic aliases |
| `backgrounds/01-bitcoin-blocks.png` | 3840x2160 wallpaper: faint block grid, big orange mark, `21,000,000 · NOT ONE MORE` |
| `preview.png` | 2560x1440 preview card, generated from the wallpaper |

No `unlock.png`, so the theme does not appear under *Style > Unlock*. No `icons.theme`, so your
current icon set is left alone.

## Palette

| role | colour | |
|---|---|---|
| background | `#0b0b0d` | near black, no blue cast |
| foreground | `#f2efe9` | warm off-white, easier on the eyes than pure white |
| accent | `#f7931a` | Bitcoin orange, used for the active border, cursor and highlights |
| selection | `#3a2a15` | amber-tinted selection so it reads as the accent, not as grey |
| muted | `#8a8073` | comments and inactive text |
| red / green / yellow | `#e04b3a` / `#8fb339` / `#e3a72f` | warm, desaturated so they sit next to the accent |

## Also on OmarchyTV

The same `colors.toml` drives the android TV launcher through
[omarchy-tv](https://github.com/omacom-io/omarchy-tv) (`omarchy-tv themes push bitcoin`), which is
why the file carries the `color0`-`color15` keys as well as the semantic ones.

## License

MIT
