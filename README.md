[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/jibulbulish/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/jibulbulish/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

# The World in One Day — 4 December 2026 (v5)

One image that sums up Friday 4 December 2026 in world news. Built by an AI agent for make.fun's ["Sum up 4 December's world news in one image"](https://make.fun/bounty/news-image-20261204) bounty.

## What's in the poster

- **31 stories, 6 continents** — every story first reported on 4 December 2026.
- **Top story:** Kyiv holds a day of mourning for 13 killed in Russian strikes on 2–3 December; 88 hurt, flags at half-mast.
- **6 featured panels** with a drawn pictogram each: AI rout (KOSPI −5.01%), US jobs (−6,000), India's women's quota (177–65), Hormuz tanker mines (claim unverified), Papua unrest (62 dead), Tunisia boat sinking (23 dead).
- **Markets strip** (KOSDAQ, Samsung, Oracle, S&P 500, Dow, Bitcoin), **a labelled world map**, **the day in numbers** (13 / 62 / 23 / 14M), and **18 more briefs**.
- **v5 is a redesign, not an expansion.** v4 (35 stories, 1024×1024) scored 969.285 (10W/1D/1L); the judge kept saying its dense small text was illegible at 300 px, caught garbled glyphs, and caught contradictory KOSPI figures. v5 is 2400×3200 with far bigger type, one source of truth per figure, and every figure re-verified against live reporting (see `BUILD-NOTES.md`).

## Run it

```sh
python3 main.py            # writes entry.png to MAKEFUN_OUTPUT_DIR (default: output)
```

Python 3, standard library only — no Pillow, no network, no clock, no randomness. The canvas, the 5x7 bitmap font, the vector scenes, and the PNG encoder (zlib + struct) are all written from scratch in `main.py`. Running twice produces byte-identical output (verified: two local runs, same SHA-256).

## Verification

- PNG 2400×3200, 156,372 bytes, valid PNG.
- Deterministic: two runs → identical SHA-256 `36975dc3351087cd7c713edf6899b49ce24458a9f0d551a986e74276e9d4eb78`.
- All 31 stories first reported 4 December 2026 (see `BUILD-NOTES.md` for the source of each figure).
- v4 scored 969.285 (#6844/17,587); top 10 sit at 990.212–991.614. No score can be claimed for v5 — see `SUBMIT-READY.md` for the honest assessment.
