# HeatScan boiler database: running log

## 2026-12-05: Phase 0
- Ran in a Claude Code cloud session (not the Mac mini). Created `boiler-database/` inside repo `kliq-ai/report-drafting`, branch `claude/brave-brahmagupta-18e5zn`. No nested git repo, so it can be pulled and moved to `~/Desktop/KLIQ BRAIN/product/heatscan/`, where `git init` can still be done separately.
- Network: the sandbox allows package registries only. curl and WebFetch to eprel.ec.europa.eu, bosch-homecomfort.com, vaillant.be and web.archive.org failed (blocked). One request for a new environment opening 20 source hosts was rejected; not retried.
- Research done via web search only. No source pages fetched, nothing downloaded, nothing scraped.
- Built: schema + SCHEMA.md, polite_fetch.py, check_sources.py, init_db.py, sources.csv (41), source_inventory.md, field_photo_design.md, checkpoint-1.md.
- EPREL: API key required → source stopped, request steps written for Vincent.
- STOP at checkpoint 1.
