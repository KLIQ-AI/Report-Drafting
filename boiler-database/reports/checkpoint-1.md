# Checkpoint 1: source inventory (Phase 0)

Date: 2026-12-05 · Status: **STOPPED, waiting for Vincent's go**

## What was done
- `boiler-database/` layout created (`sources/ raw/ data/ images/ scripts/ input/ reports/`). `raw/`, `images/` and `input/` are git-ignored: copyrighted material and customer data never go into git.
- SQLite schema built and documented (`scripts/schema.sql`, `data/SCHEMA.md`): boiler_models, model_aliases, model_codes, images, burners, sources, provenance, field_submissions. `data/boilers.sqlite` created with the 41 sources registered. No boiler data loaded yet.
- Shared polite fetcher (`scripts/polite_fetch.py`): checks robots.txt, waits 2 to 5 s per request, sends a User-Agent with vincent@kliq.photo, retries with backoff, caches under `raw/<source>/<date>/`, stops hard on 401/403/CAPTCHA, and refuses files over 1 GB.
- Source inventory: `sources/source_inventory.md` + `sources/sources.csv` (41 sources across 5 layers).
- Field photo flow designed: `sources/field_photo_design.md`.
- `scripts/check_sources.py` written: checks robots.txt for every source and lists terms pages. Ready to run.

## Blocker: robots.txt and terms are not verified
This ran in a Claude Code **cloud** session, not on the Mac mini. Its sandbox allows only package registries: EPREL, every manufacturer site, vlaanderen.be and archive.org were refused at the network level. I asked once to open those hosts, and the request was rejected. The inventory is therefore built from web-search results. URLs flagged `url_verified=yes` showed up in search results; robots/terms status is `unchecked` for **every** source. I didn't fetch anything, and I filled in no robots or terms status from memory.

## Key findings
1. **EPREL needs an API key**, and bulk download is for whitelisted parties only. That source is stopped per the brief; request steps are in `source_inventory.md`. Product group `spaceheaters` covers both boilers and combination heaters.
2. **EPREL only covers from about 2015/2017.** Everything withdrawn before Aug 2017, i.e. most of the 2006 to 2015 installed base (including the non-condensing atmospheric boilers that ecodesign Reg. 813/2013 largely ended in Sep 2015), must come from manufacturer archives and the Wayback Machine.
3. **EPREL has none of the typeplate-specific fields** (gas category, B/C type, CE/PIN, serial format). Manuals are needed for those **for every period**, not only the old one.
4. **Best archive found:** Bosch BE "documentatie oude toestellen" (Bosch + Junkers, structured tables with doc links).
5. **VEKA serial-to-year guide** is official and covers the main BE brands. High value, small effort.
6. **EPB-productgegevensdatabank** (Buildwise, 3 regions) is the strongest proof of sale in Belgium.
7. Cerga is an installer label, not an appliance list, so its value is low.

## Expected coverage (estimate, to be replaced by measured numbers)

| Brand (group) | 2006–2011 | 2012–2016 | 2017–today |
|---|---|---|---|
| Bulex, Vaillant, Saunier Duval (Vaillant Group) | medium (Wayback + BE downloads) | medium-high | high (EPREL) |
| Junkers, Bosch, Buderus (Bosch) | **high** (BE archive page) | high | high |
| Viessmann | medium | medium-high | high |
| Remeha, De Dietrich, Baxi, Brötje (BDR Thermea) | medium | medium | high |
| ACV | medium | medium-high | high |
| ATAG, Intergas, Elco, Riello, Chaffoteaux, Ariston | low | medium | high |
| Wolf, Hoval, Ferroli, Nefit, Daikin | low | low-medium | high (if sold in BE) |
| Oil boilers (all brands) | low-medium (Optimaz via Wayback) | medium | high |
| Burners | low until Phase 4 | | |

## Expected gaps
- **2006 to 2011 atmospheric/non-condensing wall boilers** of smaller brands: often no manuals online anymore. Field photos will be needed.
- **Exact years on the market:** Wayback gives intervals only (first/last snapshot). Exact launch and end dates are rarely published.
- **Typeplate layouts and serial formats** for brands not in the VEKA guide.
- **Rebadges** (Bulex ↔ Saunier Duval, ACV ↔ Intergas history, Elco ↔ Ariston group): detectable only by comparing specs. Stored as aliases, never merged blindly.
- Oil boilers sold through installers with third-party burners (boiler and burner identified separately).

## Proposed order of work
1. **On the Mac mini, about 30 min:** run `check_sources.py`, read the terms pages, update `sources.csv`. Commit.
2. **Vincent:** request the EPREL API key (10 min plus waiting time).
3. While waiting for the key, start with the high-value sources that need no key:
   a. VEKA serial-year guide (small, official) →
   b. Bosch BE archive (Bosch/Junkers) →
   c. Bulex + Vaillant BE downloads →
   d. Wayback CDX on BE range pages (bulex.be, vaillant.be, junkers.be, viessmann.be, remeha.be, acv.com…) to build the 2006 to 2016 model list with year intervals →
   e. EPB-productgegevensdatabank (BE sale evidence).
4. Phase 1 EPREL as soon as the key is in.
5. Then Viessmann, Remeha, ACV, the rest of layer 2 by priority, burners, images.

Note: this switches Phase 1 (EPREL) and part of Phase 2 because of the key wait. **Your call.** If you'd rather keep the original order, I'll wait for the key.

## Decisions needed from Vincent
1. **Go** for the order above (or keep EPREL first).
2. **Where to run:** the long phases (hours of polite fetching) and the weekly launchd job need the Mac mini. This cloud session can't reach the sources. Pull this branch there and copy `boiler-database/` to `~/Desktop/KLIQ BRAIN/product/heatscan/`. Or give this cloud environment network access to the source hosts in claude.ai settings.
3. Request the EPREL key (steps in `source_inventory.md`).
4. If available: drop a technician export in `input/` for the first coverage test.
