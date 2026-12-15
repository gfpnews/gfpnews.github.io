# THE GLOBAL FRONT PAGE

Trending stories from every country, in your language.
Published at https://matumoto114514i-hash.github.io/moka-blog/

## How it updates (every 30 minutes, no manual approval)

1. Fetch trending news in local languages, rotating regions; two sources
   where possible; every story carries origin, date, sources and a
   confidence tag (CONFIRMED / OFFICIAL / REPORTED / CLAIM / ONGOING).
2. Update `data/articles.json` (stories, briefs, edition label).
3. Run `python3 build.py` — regenerates `index.html` deterministically.
4. Commit and push to `main`; GitHub Pages serves the new edition.

Editorial rules: date discipline (never present old news as new), breadth
across regions and fields, hard numbers, no hype, claims attributed not
stated as fact, no copied news text or photos.
