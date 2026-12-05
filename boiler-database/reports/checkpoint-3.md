# Checkpoint 3: Phase 1 EPREL load

Date: 2026-12-05 · Source: EPREL public API, product group `spaceheaters`, list endpoint only (key letter terms: key only on multi-model endpoints, `X-API-KEY`, ≤5 req/s, cache everything). The key sits as a network secret on the cloud environment and was never written to the repo. 600 pages, 59,920 records, cached in `raw/eprel_api/` (309 MB, git-ignored).

## What EPREL contains
| type | category | records |
|---|---|---|
| HEAT_PUMP | combi / space | 48,567 |
| LOW_TEMPERATURE_HEAT_PUMP | space | 3,556 |
| **BOILER** | **combi 3,942 / space-heating-only 3,816** | **7,758** |
| COGENERATION (micro-CHP) | space | 39 (not loaded) |

Loaded: every BOILER that EPREL declares available in Belgium. That's **7,243 records: 7,203 new models plus 40 merged into existing manufacturer rows.** 515 boilers were skipped because the supplier did not declare them for BE.

## Database now
- **7,411 boiler models**, 140 brands, 8,430 aliases, 103 article codes, 14 burners, 66,749 provenance rows.
- Brand names canonicalised (`scripts/brands.py`): 1,126 EPREL supplier strings mapped, e.g. "Viessmann Werke GmbH & Co. KG" → Viessmann, group Viessmann (Carrier). The original spelling is kept as an alias.
- **Vaillant (447), Saunier Duval (120), Bulex (20), Viessmann (188), Remeha (114) are now in**, legally, through EPREL.
- Filled from EPREL: rated output (Prated), seasonal efficiency ηs (7,209 models), energy class, EPREL registration number, combi vs space-heating-only, on-market start year.

## Belgian relevance: be careful
- `confirmed` (395): listed on a Belgian manufacturer page/library, or EPREL lists **BE explicitly**.
- `likely` (7,016): the supplier declared "available in all EU/EEA countries". That's a formal declaration, but it includes brands with little or no Belgian presence: UK-only Worcester, Polish Termet/Kospel/Elterm (likely electric boilers), Spanish Domusa. **Before the app relies on it, add a "core BE market" filter**: confirmed models + brands with real BE distribution.

## Gaps
- **Fuel: not in EPREL** (no fuel field; the GJ/kWh consumption fields don't separate gas/oil/electric). Proposal with evidence layers sent to Vincent; waiting for his go.
- No gas category, B/C appliance type, CE/PIN, typeplate layout or serial rule from EPREL. Those still need manuals.
- `market_to` is empty: EPREL end dates are all planned dates in the future.
- 2006–2015 models withdrawn before Aug 2017 are not in EPREL (as expected).
- Market years by start year: 2005–09: 82, 2010–14: 451, 2015–19: 4,008, 2020–24: 1,884, 2025+: 729 (11 start dates before 2000; implausible years such as `215` were discarded).
