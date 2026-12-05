# HeatScan boiler reference database

Reference database of every central heating boiler sold in Belgium (Flanders) 2006 to today, for typeplate recognition and visual matching in HeatScan (KLIQ AI BV).

**Current status:** Phase 0 done, see `reports/checkpoint-1.md`. Waiting for Vincent's go.

## Setup on the Mac mini
Folder path contains a space: always quote it.
```bash
cd "$HOME/Desktop/KLIQ BRAIN/product/heatscan/boiler-database"
python3 -m venv scripts/.venv
scripts/.venv/bin/pip install -r scripts/requirements.txt
scripts/.venv/bin/python -I scripts/init_db.py
scripts/.venv/bin/python -I scripts/check_sources.py   # robots.txt + terms pages, ~5 min
```

## Layout
- `sources/`: inventory (`source_inventory.md`, `sources.csv`), field photo design, robots check results
- `raw/`: untouched downloads per source and date (git-ignored)
- `data/`: `boilers.sqlite`, exports, `SCHEMA.md`
- `images/`: cached manufacturer images, internal matching only (git-ignored, never redistribute)
- `scripts/`: one script per source + shared `polite_fetch.py`
- `input/`: customer exports dropped by Vincent (git-ignored)
- `reports/`: `LOG.md` + one report per checkpoint

## Rules (summary)
robots.txt + terms checked before fetching · one request at a time, 2 to 5 s apart · UA with contact · cache everything · no logins/paywalls/CAPTCHA bypass/proxies · no competitor catalogues · no bulk ManualsLib · copyrighted images/manuals: metadata + internal cache only · provenance for every value, never guess · ask before >1 GB or >2 h runs.
