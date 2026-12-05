# Checkpoint 2: first database build (manufacturer sources, no EPREL yet)

Date: 2026-12-05 · Built in the cloud session using a page fetcher that one-by-one read public pages. Every value has a provenance row (source, URL, date).

## Result
| | count |
|---|---|
| Boiler models | **208** (all `sold_in_belgium = confirmed`: listed on a Belgian manufacturer page or Belgian document library) |
| Article codes (from energy-label documents) | 103 |
| Aliases (energy-label titles, gas-group variants) | 95 |
| Burners | 14 (Weishaupt) |
| Provenance rows | 1,603 |
| Images | 0 (not started) |

| Brand | Models | Condensing stated | Oil | Source |
|---|---|---|---|---|
| Junkers | 83 | 3 | 10 | Bosch BE "documentatie oude toestellen" + Junkers BE document library |
| Bosch | 46 | 44 | 11 | same |
| ACV | 46 | 39 | 3 | acv.com/belgie documentation (model names from document titles) |
| ATAG | 33 | 0 | 0 | atagverwarming.be documentation (energy-label list) |

Fill rates: brand/model/series/manual link 85–100%, fuel 70%, condensing 41%, combi/heat-only 5%. **Outputs, gas category, appliance type (B/C), CE/PIN, ηs, energy class, years and serial rules: still 0%.** These come from EPREL plus reading the manuals (the next step).

Exports: `data/export/*.csv|json`. Raw extracts with page URLs: `data/extracts/`.

## Sources: what was allowed, what was not
| Source | robots | terms | loaded? |
|---|---|---|---|
| Bosch/Junkers BE + doc library | allowed | no reuse/access clause (© only) | **yes** |
| ACV | allowed | no clause (© only) | **yes** |
| ATAG BE | allowed | only drawings/schemas reserved | **yes** |
| Weishaupt (burners) | allowed | no clause | **yes** |
| **Vaillant BE** | allowed | **no copying/use without written permission** | no |
| **Viessmann BE** | allowed | **automated access and copying prohibited (§5.1)** | no |
| **Remeha BE** | allowed | **no reuse without written permission, €10k penalty/breach** | no |
| Baxi | allowed | research use only, no republishing | no (also no BE site) |
| Ferroli BE | **Disallow: /** | – | no |
| Wolf | 403 | – | stopped |
| Bulex, support.vaillant.be | site error (header overflow) | – | retry from Mac mini |
| Saunier Duval, De Dietrich, Hoval, Bentone, Ecoflam | 503 | – | retry |
| Elco, Intergas | .be domain does not resolve | – | find real domain |
| Ariston, Chaffoteaux, Daikin, Atlantic | ok | – | no gas/oil boilers on BE site |
| Nefit | ok | no commercial copying | excluded (no BE sale stated) |
| EPB-productgegevensdatabank | allowed | no terms | **contains no boilers** (only insulation, glazing, ventilation) |
| VEKA serial-year guide | **host disallows bots** | vlaanderen.be: free reuse | Vincent downloads by hand (link in sources.csv) |
| Wayback Machine | blocked for our fetch tool | – | run from Mac mini |
| EPREL | page is a JS app; no docs readable | key required | **waiting for API key** |

## What this means (product + strategy)
1. **The biggest brands in Flanders are missing.** That's the Vaillant Group (Vaillant, Bulex, Saunier Duval), Viessmann and Remeha. Their terms forbid what we need, or their sites wouldn't load. Coverage is strong only for Bosch/Junkers, ACV and ATAG. I'm not estimating a market-share-weighted coverage figure, because no reliable share data was found.
2. **EPREL is now the critical path.** It's the one legitimate bulk source for those brands from about 2017 on, with outputs, ηs and energy class. → Vincent: request the API key (steps in `sources/source_inventory.md`).
3. **A manufacturer data deal is worth more than scraping.** Vaillant, Viessmann and Remeha all have a written-permission route. Asking "can HeatScan use your model list and typeplate layouts so technicians identify your boilers correctly" is also a partnership and distribution conversation. I recommend Vincent sends three short requests.
4. **2006–2015** (the old non-condensing installed base) still needs the Wayback Machine from the Mac mini, plus field photos.

## Data quality notes
- Model names are copied as written. Split cells and odd source text are flagged in `notes`, e.g. `EHLE 27?`.
- 9 Junkers/Bosch rows exist only as energy-label titles (gas-group suffix `23`/`31` kept in the name, confidence low). They may be variants of existing models. Not merged without evidence.
- Conflict flagged: the Bosch doc library classifies CTL 25/30 as *Warmwaterboiler*, while the BE archive page lists CTL as an oil boiler.
- Series-level rows (no individual type known yet) are marked `SERIES-LEVEL` in notes: ACV HeatMaster Evo 2, Kompakt and ILEA; ATAG Q-Solo and Q-CC; Weishaupt purflam, WL5-40 and WGL30-40.
- ACV ranges whose document titles don't say whether they are a boiler or a water heater are **not loaded**; list in `data/extracts/acv_be_ranges_todo.txt`.

## Coverage test
`input/` is empty, so there's no technician export yet and no coverage percentage.

## Next steps
1. EPREL key → Phase 1 load (all brands, 2017+).
2. Vincent: download the VEKA serial-year guide by hand → `input/`. I'll then turn it into `serial_year_rule`.
3. From the Mac mini: retry Bulex, Saunier Duval, De Dietrich and Hoval, and run the Wayback CDX for 2006–2015.
4. Read installation manuals (Bosch doc library, ACV, ATAG) for outputs, gas category, B/C type, CE/PIN and the typeplate figure. That's about 200 PDFs; we parse values and keep only links.
5. Buderus BE model list (allowed; Bosch document system).
6. Permission requests to Vaillant Group Belgium, Viessmann Belgium and Remeha.
