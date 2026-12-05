# HeatScan boiler database: running log

## 2026-12-05: Phase 0
- Ran in a Claude Code cloud session (not the Mac mini). Created `boiler-database/` inside repo `kliq-ai/report-drafting`, branch `claude/brave-brahmagupta-18e5zn`. No nested git repo, so it can be pulled and moved to `~/Desktop/KLIQ BRAIN/product/heatscan/`, where `git init` can still be done separately.
- Network: the sandbox allows package registries only. curl and WebFetch to eprel.ec.europa.eu, bosch-homecomfort.com, vaillant.be and web.archive.org failed (blocked). One request for a new environment opening 20 source hosts was rejected; not retried.
- Research done via web search only. No source pages fetched, nothing downloaded, nothing scraped.
- Built: schema + SCHEMA.md, polite_fetch.py, check_sources.py, init_db.py, sources.csv (41), source_inventory.md, field_photo_design.md, checkpoint-1.md.
- EPREL: API key required → source stopped, request steps written for Vincent.
- STOP at checkpoint 1.

## 2026-12-05: build run (Vincent: "just start building the database")
- The web-fetch agent can reach the sites (curl/WebFetch from the main session still can't). Used it for one-page-at-a-time reads, robots.txt first, terms read before loading. No PDFs bulk-downloaded; manual links stored.
- Schema: added `series` and fuel `gas_unspecified`. New scripts: load_extract.py, load_doclabels.py, set_source_status.py, export.py.
- Loaded: Bosch/Junkers (BE archive + doc library energy labels: 103 article codes), ACV, ATAG, Weishaupt burners. 208 models, 14 burners, 1,603 provenance rows.
- Not loaded because of terms: Vaillant, Viessmann, Remeha, Baxi. robots Disallow: Ferroli. Blocked/errors: Wolf (403), Bulex (header overflow), Saunier Duval/De Dietrich/Hoval/Bentone/Ecoflam (503), Wayback (fetch tool block).
- EPB databank: workbook cached in raw/; has no boilers. VEKA guide host disallows bots → manual download.
- Fixed: duplicate Suprapur KBR 16/30 rows merged; removed an inferred fuel on KBR 42.
- Checkpoint 2 written. STOP.
