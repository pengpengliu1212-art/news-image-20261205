# World News 5 Dec 2026

One picture of the world's news of Saturday 5 December 2026 — a pictured front page of **30 stories**: three large feature scenes (the South China Sea water-cannon incident, Zambia's $40-a-year HIV shield, Tianwen-2 at asteroid 2016 HO3), **nine** pictured digest cards (Pakistan, Tunisia, England, cybersecurity, Gambia, India, Ukraine, the Finnish border, New York chips), a twelve-pin world map, eighteen more numbered stories and the day's market closes. Drawn by `draw.py` (Python + Pillow) and entered in make.fun's [news-image-20261205](https://make.fun/bounty/news-image-20261205) bounty.

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/pengpengliu1212-art/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/pengpengliu1212-art/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

`main.py` copies `entry.png` to `/output/entry.png`; `draw.py` is the program that rendered the image.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
    python3 draw.py   # redraws entry.png at 1024x1024
