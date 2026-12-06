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

## 2026-12-05: EPREL key received
- Vincent shared the EPREL key in chat; it was not written to any file. Request to store it as a network secret for this cloud session was declined → EPREL is not called from the cloud session.
- Wrote scripts/eprel_load.py (list endpoint only, X-API-KEY header, cached pages, --probe / --max-pages / --from-cache, stops on 401/403 and on runs > 2 h). Endpoint paths and field names unverified until --probe runs.
- Recommended: rotate the key, since it appeared in a chat transcript.

## 2026-12-05: Phase 1 EPREL
- Key saved by Vincent as a network secret for eprel.ec.europa.eu (proxy-injected; never in repo). Probe OK: 59,920 spaceheaters records.
- eprel_load.py --download-only: 600 pages cached (~35 min, 2-5 s/request). eprel_boilers.py: BOILER only, BE-available only → 7,203 new + 40 merged. brands.py canonicalised 1,126 brand strings.
- Fuel not derivable from EPREL; options presented to Vincent. Checkpoint 3 written.

## 2026-12-05: fuel = gas only (Vincent: "only gas for the moment", option "Mark gas only")
- New scripts/mark_gas.py fills empty `fuel` only where the model name states gas: LPG/propane/propaan/Flüssiggas → `lpg`; aardgas/Erdgas/E-Gas/LL-Gas/G20 → `natural_gas`; a word that is or ends in gas (Gas 120, ecoGAS, TopGas, TERMGAS) → `gas_unspecified`. Whole-word tests ('PEGASUS' excluded). Provenance points to the model name's own source with note "fuel stated in model name".
- +115 models (37 natural_gas, 14 lpg, 64 gas_unspecified). Totals: 237 gas-marked, 24 heating_oil (kept: stated on BE manufacturer pages; no new oil/electric added), 7,150 unknown.
- Most EPREL boilers stay without fuel: EPREL does not publish it. Next gas evidence: typeplate gas category (I2E+, II2E+3P) from field photos and manuals.

## 2026-12-06: every model labelled (Vincent: "put everything in the list, but label them correctly")
- Flanders check (vlaanderen.be): maintenance is mandatory for gas (every 2 years) and oil from 20 kW (yearly); electric heaters have no maintenance duty. Heat pumps: only an F-gas leak check above 5 t CO2-eq.
- New columns: energy_carrier, fuel_derived (+rule), fuel_label, maintenance_flanders. Script scripts/label_fuel.py; rules in data/rules/series_fuel_rules.csv (26 rules, each with URL, quote, date and method fetched / web_search).
- Efficiency rule (EU 811/2013): seasonal efficiency <= 50 % = electric, >= 70 % = fuel-fired. Clean gap 42-69 % in the data.
- mark_gas.py extended: GPL, metano, NG, G27, G30/G31 in model names (+75).
- Result: 1,365 gas, 164 oil, 550 electric, 5,324 fuel-fired but gas/oil not yet known, 8 unknown. About 3,100 of the 5,324 are EPREL entries named only by an article number (Bosch, Buderus, Junkers, Worcester, Riello, Beretta, Atlantic...).
- Research agents: web-fetch agents cannot search, so URLs were found by web search first. Not used (terms): viessmann.*, vaillant.be, remeha.be.
