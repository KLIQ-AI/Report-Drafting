# HeatScan boiler database: schema

Database: `data/boilers.sqlite`. DDL: `scripts/schema.sql`. Build with `scripts/.venv/bin/python -I scripts/init_db.py`.
Exports (CSV/JSON per table) will be written to `data/export/` from Phase 1 on.

## Principles
- **Provenance per value.** Every non-empty field in `boiler_models`, `burners`, `model_aliases`, `model_codes` has at least one row in `provenance` (source, URL, retrieval date, raw file it was parsed from).
- **No guessing.** Unknown = `NULL` (or the literal `unknown` in enumerated text fields). Never infer a value that no source states.
- **Dedup key** = `lower(brand)` + `model_name_norm` + `output_kw_max_8060`. Different outputs are different rows. Variants, rebadges and alternative spellings go to `model_aliases`; models are never merged without evidence.
- **Normalisation** (`*_norm`): lowercase, strip accents, drop spaces / `-` / `/` / `.`, unify `kw`; e.g. `ecoTEC plus VCW 296/5-5` → `ecotecplusvcw29655`.

## boiler_models
| column | meaning |
|---|---|
| brand, brand_group | brand on the plate; group (Vaillant Group, BDR Thermea, Bosch, Ariston Group, Viessmann, ...) |
| series | commercial family as the source groups it (e.g. `Cerapur 4`) |
| model_name / model_name_norm | model as printed on the plate / normalised form |
| category | `combi` \| `system` \| `heat_only` \| `unknown` |
| condensing | `yes` \| `no` \| `unknown` |
| fuel | `natural_gas` \| `lpg` \| `gas_unspecified` (source or model name says gas, not which; see scripts/mark_gas.py) \| `heating_oil` \| `multi` \| `unknown` |
| fuel_derived | Only where `fuel` is empty. Same values plus `electric`. Set by `scripts/label_fuel.py` from a sourced series rule (`data/rules/series_fuel_rules.csv`, each rule with URL, quote, date, method fetched/web_search) or the efficiency rule. Never overrides `fuel`. |
| fuel_derived_rule | Which rule produced `fuel_derived`. |
| energy_carrier | `combustion` \| `electric`. Efficiency rule (EU 811/2013): seasonal efficiency ≤ 50 % = electric (rated with primary energy factor 2.5), ≥ 70 % = fuel-fired. Nothing in EPREL boiler data falls between 42 and 69 %. |
| fuel_label | Display label: `gas (source)`, `gas (model name)`, `gas (series source)`, `oil (source)`, `oil (series source)`, `electric (efficiency rule)`, `electric (series source)`, `gas or oil (fuel not yet known)`, `unknown`. |
| maintenance_flanders | Legal maintenance duty in Flanders from fuel family (vlaanderen.be): gas `mandatory_2y`; oil `mandatory_1y` (≥ 20 kW), `not_mandatory_oil_below_20kw`, `mandatory_1y_if_20kw` (output unknown); electric `not_mandatory_electric`; combustion with unknown fuel `mandatory_interval_by_fuel`; else `unknown`. |
| gas_category | as printed, e.g. `I2E+`, `II2E+3P` (BE: 2E+ = G20 20 mbar / G25 25 mbar; 3P = propane 37 mbar) |
| appliance_types | JSON array per NBN CR 1749 / CEN/TR 1749: `B11`, `B11BS`, `B23`, `B23P`, `C13`, `C33`, `C43`, `C53`, `C63`, `C83`, `C93`... all that apply |
| burner_type | `atmospheric_non_premix_GI` \| `premix_GI` \| `fan_burner_GII` \| `unknown` |
| output_kw_min/max_8060, _5030 | nominal heat output at 80/60 °C and 50/30 °C |
| input_kw_min/max | nominal heat input (Hi) |
| seasonal_efficiency_pct, energy_class | ηs and label class per Reg. (EU) 811/2013 |
| eprel_registration | EPREL registration number |
| ce_pin | CE / PIN, e.g. `CE-0063CL3305` |
| market_from / market_to / market_years_evidence | years on the market + text pointing to evidence (also in provenance) |
| sold_in_belgium / _evidence | `confirmed` (BE source: BE site, EPB databank, BE gas category) \| `likely` \| `unknown` \| `no` |
| typeplate_layout_notes | which fields appear on the plate, where, label colours |
| serial_format, serial_year_rule | serial number structure; rule to derive production year (VEKA guide or manufacturer), with source |
| install_manual_url, service_manual_url | links (PDF cached only where terms allow) |
| confidence | `high` (≥2 independent sources or official register) \| `medium` (1 official source) \| `low` |

## model_aliases
`model_id`, `alias`, `alias_norm`, `kind` (`variant` \| `rebadge` \| `marketing_name` \| `eprel_identifier` \| `misspelling`), `alias_brand` (for rebadges across brands of one group, e.g. Bulex ↔ Saunier Duval), `source_id`.

## model_codes
Article / product / EAN codes per model (`code_kind`). Used as an exact-match key when a code is on the plate.

## images
`model_id` or `burner_id`, `kind` (`appliance_front` \| `typeplate` \| `label` \| `field_photo`), `source_url`, `local_path` (under `images/`, git-ignored), `sha256`, `licence_note` (default: manufacturer copyright, internal matching only, never redistributed), `retrieved_at`.

## burners
Separate entity because burner brand + type go on the attest: `brand`, `model`, `fuel` (`oil` \| `gas` \| `dual`), `forced_draught`, `output_kw_min/max`, `market_from/to`, notes. Sources via `provenance` (`entity='burners'`).

## sources
`id`, `name`, `url`, `layer`, `coverage`, `access_method`, `robots_status` (`allowed` \| `partial` \| `disallowed` \| `blocked` \| `unchecked`), `terms_status` (`ok` \| `restricted` \| `key_required` \| `unchecked`), check dates, `last_run`, notes. Master list: `sources/sources.csv`.

## provenance
One row per field value: `entity`, `entity_id`, `field`, `value`, `source_id`, `url`, `retrieved_at`, `raw_path`, `note`. Conflicting values from different sources are all kept; the value in the main table is the one from the highest-ranked source (EPREL > manufacturer doc > EPB databank > Wayback page > field photo), and the conflict is flagged in `notes`.

## field_submissions
Technician photo submissions for missing models: see `sources/field_photo_design.md`. Table exists, flow not built.
