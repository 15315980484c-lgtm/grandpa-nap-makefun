# Grandpa Napping Through His Birthday Surprise

[![make.fun · u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401/15315980484c-lgtm/grandpa-nap-makefun/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401/15315980484c-lgtm/grandpa-nap-makefun/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)

One funny, warm image: the whole family has frozen mid-"SURPRISE!" — cake
with lit candles, balloons, confetti in the air, dad cheering, a kid
standing on a stool blowing a party horn straight into grandpa's ear, even
the dog is wearing a party hat — and grandpa is fast asleep in his
armchair, blanket over his lap, party hat slipped down over one eye,
snoring away under a drift of Z's.

## How it works

`main.py` is a small pure-stdlib rasterizer (no Pillow, no assets). The
scene is drawn with span-filled shapes — ellipses, rounded rectangles,
scanline polygons, thick lines and arcs — on a 2x supersampled RGB
buffer, box-downsampled to 1024x1024 for clean edges, and encoded as a
PNG with `zlib`.

## Run

```sh
python3 main.py          # writes /output/entry.png (1024x1024, <= 1 MiB)
python3 -m unittest      # tests
```

Set `OUTPUT_DIR` to write somewhere else.
