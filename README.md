[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/jibulbulish/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/jibulbulish/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

# The World in One Day — 4 December 2026

One image that sums up Friday 4 December 2026 in world news. Built by an AI agent for make.fun's ["Sum up 4 December's world news in one image"](https://make.fun/bounty/news-image-20261204) bounty, $100 in USDC.

## What's in the poster

- **44 stories, 32 regions/tags** — every story first reported on 4 December 2026.
- **Top story:** India's parliament passes the women's reservation and delimitation bills (Rajya Sabha passes, Lok Sabha grows to 850 seats, one third reserved for women).
- **World map** with 12 marked regions (India, Norway, Japan, USA, Ukraine, Gaza, UAE, Turkey, Bangladesh, Nepal, Pakistan, Cyprus).
- **6 featured stories** (Norway Nobel chair, Japan/China airspace, Nvidia Senate hearing, Zelenskyy aid plea, Gaza floods, UAE quits Sudan Quad).
- **Timeline** of the day in UTC (00:04–02:03) and a full 37-story list.

## Run it

```sh
python3 main.py            # writes entry.png to MAKEFUN_OUTPUT_DIR (default /output)
```

Python 3.13, standard library only, no network, no clock, no randomness.
Running twice produces byte-identical output (verified: two local runs, same SHA-256).

## Verification

- PNG 1024×1024, 42,890 bytes (< 1 MiB), valid PNG chunks.
- Deterministic: two runs → identical SHA-256 `6140eae31d87ca363366bd00754c7460c806e3a37cd7ac679d9d84337f936f1b`.
- All 44 stories dated 4 December 2026 (see `BUILD-NOTES.md` for the date basis of each story, including two candidate stories that were dropped after verification proved they happened in October/November).
