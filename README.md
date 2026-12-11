# omarchy-bitcoin-theme

A dark Bitcoin theme for [Omarchy](https://learn.omacom.io): near-black surfaces, warm off-white
text, and one accent, Bitcoin orange `#f7931a`.

![preview](preview.png)

The preview shows the wall with the optional live renderer on it, because that is how it looks in
daily use. The shipped `backgrounds/01-bitcoin-blocks.png` is the same wall without the numbers.

## Install

One command, which clones the theme and applies it straight away:

```bash
omarchy theme install https://github.com/RuneStone0/omarchy-bitcoin-theme
```

It lands in `~/.config/omarchy/themes/bitcoin` and runs `omarchy-theme-set bitcoin` for you, so there
is nothing to pick afterwards.

The same thing from the Omarchy menu: **Install > Theme**, then paste the repository URL:

```
https://github.com/RuneStone0/omarchy-bitcoin-theme
```

Or by hand, if you want to place it yourself:

```bash
git clone https://github.com/RuneStone0/omarchy-bitcoin-theme \
  ~/.config/omarchy/themes/bitcoin
omarchy theme set bitcoin
```

To pick up later commits:

```bash
omarchy theme update
```

That is `git pull` in every theme you installed from a clone. On a machine where you have edited the
theme locally, pull in place rather than running `install` again: install deletes the existing
`bitcoin` folder before cloning.

## What is in here

| file | what it does |
|---|---|
| `colors.toml` | the palette: background, foreground, accent, selection, muted, the 16 ANSI colours and the semantic aliases |
| `backgrounds/01-bitcoin-blocks.png` | 3840x2160 wallpaper: graphite black, faint block grid, tracked mono wordmark, large orange mark |
| `preview.png` | 2560x1440 preview card, the wall with the live numbers on it |
| `live/render.py` | optional: draws the same wall with today's price, block height and epoch progress |

No `unlock.png`, so the theme does not appear under *Style > Unlock*. No `icons.theme`, so your
current icon set is left alone.

## Palette

| role | colour | |
|---|---|---|
| background | `#090a0c` | graphite black, a cool cast so the orange stays the only warm note |
| foreground | `#f0f2f5` | cool off-white, easier on the eyes than pure white |
| accent | `#f7931a` | Bitcoin orange, used for the active border, cursor and highlights |
| selection | `#241a10` | ember-tinted selection so it reads as the accent, not as grey |
| muted | `#8c929b` | comments and inactive text |
| red / green / yellow | `#dd4c3c` / `#89ad3c` / `#c99a2e` | desaturated so they sit under the accent |

## Live numbers (optional)

`live/render.py` paints the wall with live data: the price, the block height as blocks across the
current halving epoch, the difficulty retarget nobody looks at, and the 21M motto.

```bash
python3 live/render.py                    # bitcoin-live.png at 3840x2160
python3 live/render.py --size 16:10       # 2560x1600, padded rather than cropped
python3 live/render.py --apply            # ... and set it as the background
```

The price is written as a magnitude, `$0.05M` rather than `$47,381`. That is deliberate: at a
glance the wall should say *a fraction of a million*, not quote a ticker, and the size of the
number relative to 21M is the argument the wallpaper is making. Heights, retarget and halving all
come from the chain itself.

Data is fetched, never invented, and nothing needs a key:

| number | source |
|---|---|
| price | Kraken, last trade on `XBTUSD` |
| block height | mempool.space tip |
| retarget height, time, percent | mempool.space difficulty adjustment |

Needs Pillow and the DejaVu fonts. Neither is on Omarchy by default, so:

```bash
sudo pacman -S python-pillow ttf-dejavu
```

Without DejaVu the script falls back to your system monospace (Omarchy's JetBrains Mono) and says
so; the layout holds, the glyph metrics differ slightly. `--offline --price N --height N` draws
without touching the network, which is how the preview image here was made.

To keep it current, run it from a timer. A five minute tick is plenty and costs nothing:

```bash
# ~/.config/systemd/user/bitcoin-wall.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 %h/.config/omarchy/themes/bitcoin/live/render.py \
  --out %h/.local/share/bitcoin-wall/bitcoin-live.png --apply
```

The marketplace install only checks out the theme files, so `live/` stays in the repository and
never lands on someone's machine unless they clone it themselves.

## Also on OmarchyTV

The same `colors.toml` drives the android TV launcher through
[omarchy-tv](https://github.com/omacom-io/omarchy-tv) (`omarchy-tv themes push bitcoin`), which is
why the file carries the `color0`-`color15` keys as well as the semantic ones.

## License

MIT
