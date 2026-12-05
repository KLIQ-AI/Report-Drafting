# HeatScan source inventory (Phase 0)

Status date: 2026-12-05. Machine-readable version: `sources/sources.csv` (41 sources, also loaded into the `sources` table).

> **Important: robots.txt and terms are NOT checked yet.** This Phase 0 ran in a Claude Code cloud session whose network allows only package registries. Every request to EPREL, the manufacturer sites, vlaanderen.be and the Wayback Machine was refused by the sandbox proxy. I made one request to open these hosts, and it was rejected. What follows comes from web-search results (titles, snippets, URLs indexed by a search engine), not from fetching the sites. Each source therefore shows `robots_status=unchecked`, `terms_status=unchecked`, and `url_verified` tells you whether the URL itself turned up in search results. **First action on the Mac mini:** run `scripts/check_sources.py` (about 5 min), then read each terms page and fill in the two status columns. No source may be bulk-fetched before that.

## Layer 1: EPREL (EU energy label database)

| | |
|---|---|
| What | Product register for energy-labelled products. Space heaters **and** combination heaters (combis) share the product group code **`spaceheaters`**. Within it, "Boiler" / "Space heater" / "Combination heater" is a category field. Packages = `spaceheaterpackages` (not needed). |
| Coverage | Registration is mandatory for models placed on the EU market from 1 Aug 2017 (Reg. (EU) 2017/1369). Earlier registration was voluntary. The space heater label itself dates from 26 Sep 2015 (Reg. (EU) 811/2013), so models sold from 2015 to 2017 that were still being placed on the market after Aug 2017 are in EPREL. Models withdrawn before Aug 2017 are not. |
| Fields expected | Per the product information sheet of Reg. 811/2013: supplier/trademark, model identifier, category, energy class, rated heat output (Prated), seasonal space heating efficiency ηs, water heating efficiency and load profile for combis, sound power, NOx (from Reg. 813/2013). **Not in EPREL:** gas category, appliance type B/C, burner type, CE/PIN, serial format, typeplate layout. Those must come from manuals. To verify against the API docs once we have access. |
| Belgium | EPREL is EU-wide and doesn't record the country of sale. Belgian relevance has to come from other evidence: BE site, EPB databank, BE gas category. |
| Access | **Public API needs an API key.** Request form: https://eprel.ec.europa.eu/screen/requestpublicapikey . Terms: https://ec.europa.eu/assets/move-ener/eprel/EPREL%20Public/Public%20API%20Term%20and%20Conditions/API_TERMS_AND_CONDITIONS_EN.pdf . A Commission guideline says only whitelisted parties may use the Public API for **mass downloads**, so ask explicitly for bulk/export access for the `spaceheaters` group. The key is sent separately after the request. |
| Do not | Scrape the EPREL website (JS app). Use the API only. |
| Status | **STOPPED: key required.** Steps for Vincent are below. |
| Estimate | Several thousand space-heater models EU-wide. After filtering on gas/oil boilers from brands active in BE, likely 600 to 1,500 models (my estimate, to verify). Data well under 1 GB including product information sheet PDFs. |

### EPREL API key: steps for Vincent (≈10 minutes, then wait for the e-mail)
1. Open https://eprel.ec.europa.eu/screen/requestpublicapikey .
2. Log in or create an **EU Login** account. Use a KLIQ AI BV address, not a personal one. This is the only step that needs a login, and only you can do it. I won't log in anywhere.
3. Fill in the form: organisation **KLIQ AI BV**, VAT/KBO number, contact. Purpose, for example: *"Reference database of space heaters and combination heaters (product group spaceheaters) for HeatScan, a tool that helps Belgian heating technicians identify installed boilers. We need read access to all models in the spaceheaters group, including bulk export, refreshed weekly."*
4. Read the API terms PDF before you accept. Check in particular whether redistributing the data inside an app is allowed, and under which attribution.
5. When the key arrives, save it on the Mac mini at `~/.config/heatscan/eprel_api_key` (chmod 600), **never** in git. Then tell me "go Phase 1".

## Layer 2: Manufacturer archives (roughly 2006 to 2017)

Priority based on Belgian market weight (Bulex is called the gas market leader in BE by a consumer guide, without figures; no reliable market-share data found) and on how much archive the site exposes.

| Prio | Source | Brands | Notes |
|---|---|---|---|
| 2 | **Bosch BE, "documentatie oude Bosch-toestellen"** (URL confirmed) | Bosch, Junkers (Cerapur, CerapurModul, CerapurAero, Euroline, Olio Condens, CTL, FCX...) | Tables per product category with links to the technical documentation per type. Documents served from `bosch-homecomfort.com/web-etk/documents/doc?id=…`. FR mirror exists. Best structured archive found. |
| 2 | Bosch BE document finder + spare parts catalogue (web-etk) | Bosch, Junkers, Buderus | Article numbers and exploded views. |
| 2 | Vaillant BE downloads | Vaillant | Technical sheets incl. ErP/EPB sheets confirmed under `vaillant.be/downloads/documenten/…`. |
| 2 | Bulex BE | Bulex | Highest market weight; Saunier Duval rebadges stored as aliases. |
| 2 | Viessmann BE + document portal | Viessmann | |
| 2 | Remeha BE | Remeha | Serial year rule documented by VEKA (first 2 digits = year). |
| 2 | ACV (Belgian manufacturer) | ACV | `downloads.acv.com` catalogue PDFs confirmed. |
| 2 | **Wayback Machine CDX** for retired/old BE range pages | all | Main tool for 2006 to 2015: snapshot dates give "on the market in year X" evidence. Retired domains (e.g. junkers.be) are key. |
| 3 | Saunier Duval, De Dietrich, Baxi, Buderus, ATAG, Intergas, Elco, Riello, Chaffoteaux | | |
| 4 | Wolf, Hoval, Ferroli, Ariston, Nefit | | Smaller BE presence or NL-focused; verify before investing. |
| 5 | Brötje, Daikin (gas) | | Small. |

Also check for Belgian presence (no source row yet): Atlantic, Unical, Geminox, Sime, Beretta, Immergas, Thermital. I'll add only those with real BE evidence.

Typical fields from manuals: gas category, appliance types (B/C), outputs at 80/60 and 50/30, input, CE/PIN, typeplate figure (layout + serial format), dimensions. Manual PDFs are downloaded only where the terms allow it; otherwise we store the link plus the parsed values with provenance.

## Layer 3: Belgian market evidence

| Prio | Source | Value |
|---|---|---|
| 1 | **VEKA guide: production year from serial number** (EPC-pedia, inspectieprotocol type A, opwekkers voor ruimteverwarming) | Official per-brand rules. VEKA restriction: only valid for the same boiler type and serial structure as shown in the guide. We store that restriction with each rule. |
| 2 | **EPB-productgegevensdatabank** (shared by the 3 regions, operated by Buildwise; epbd.be) | Recognised product data for boilers sold in BE. Strong `sold_in_belgium` evidence plus efficiency values. |
| 3 | Optimaz / Optimaz Elite (oil boiler label, Informazout) | Historic oil boiler lists, probably only via Wayback. |
| 3 | EPB-pedia "Ketel invoergegevens" | Field definitions (test efficiency at 30%, EU 813/2013 / 2015/1189 applicability). |
| 4 | Wholesaler public catalogues: Cebeo, Van Marcke, Facq | Article codes and current availability. Allowed (wholesalers are not maintenance software) **if** the terms permit and the pages are public; stop at any pro login. |
| 6 | Cerga (gas.be) | **Installer** label, not an appliance list. Little model value. |
| n/a | Gas categories | BE uses **I2E+** (natural gas G20 20 mbar / G25 25 mbar, pressure couple) and **II2E+3P** (plus propane 37 mbar), shared with FR. A plate showing 2E+ is strong evidence the unit was built for the BE/FR market. |

## Layer 4: Burners (oil and gas, forced draught)
Riello (RDB, 40 G/GS/FS), Weishaupt (WL5/WL10, WG, purflam), Elco (Vectron), Bentone, Oertli; added Cuenod, Ecoflam. ACV and Viessmann also made their own burners (BG2000, Vitoflame), which are covered via those brands. Planned for Phase 4. Domains still to verify.

## Layer 5: Field photos
Design: `sources/field_photo_design.md`. Not built.

## Excluded on purpose
- Competitor maintenance software catalogues (Plenion, 2FACT, Cafca, Climapulse, InstaMobile, Maintenanz, Zamia...): rule 4.
- ManualsLib, manuals.online and similar aggregators: rule 5. They showed up in searches; I didn't use them.
- Third-party EPREL resellers (Apify scrapers, device.report, Any Site API, datahub mirrors): unclear licence, so we take EPREL from the source.
