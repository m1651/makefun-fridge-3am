# One Image: The Fridge at 3 A.M.

Inside a dark blue fridge at night, the leftovers are holding a secret
meeting around a tiny table under the warm fridge light: a pizza slice
reaches for the plans, a broccoli chairs the discussion, a cheese wedge
takes the minutes with a pencil, a carrot keeps lookout from the crisper
drawer, and a stern milk carton stands guard with a flashlight. In the
middle, the pink layer cake — halo on, hands up, eyes sliding sideways,
one bite suspiciously missing from its icing — pretends it has never
been touched. A wall clock reads three o'clock, so the joke needs no
words at all.

## How to run

Pure Python 3, standard library only (no Pillow). The PNG is rasterised
and encoded by hand with `zlib` and `struct`.

```sh
python3 main.py
```

This writes a single 1024x1024 PNG to `/output/entry.png` (creating the
directory if needed). For local testing, an optional output path can be
given as the first argument or via the `ENTRY_OUTPUT` environment
variable:

```sh
python3 main.py /tmp/entry.png
```

The image is deterministic: every run produces identical bytes.

## Badges

[![make.fun competition](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/m1651/makefun-fridge-3am/rank.svg)](https://make.fun/leaderboard)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/m1651/makefun-fridge-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
