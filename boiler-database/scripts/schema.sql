-- HeatScan boiler reference database. See data/SCHEMA.md for field definitions.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
  id              TEXT PRIMARY KEY,          -- e.g. 'eprel', 'bosch_be_archive'
  name            TEXT NOT NULL,
  url             TEXT NOT NULL,
  layer           TEXT NOT NULL,             -- eprel | manufacturer | market_evidence | burner | field_photo
  coverage        TEXT,                      -- brands and years
  access_method   TEXT,                      -- api | html | pdf | wayback | manual
  robots_status   TEXT NOT NULL DEFAULT 'unchecked',  -- allowed | disallowed | partial | unchecked | blocked
  terms_status    TEXT NOT NULL DEFAULT 'unchecked',  -- ok | restricted | key_required | unchecked
  robots_checked_at TEXT,
  terms_checked_at  TEXT,
  last_run        TEXT,
  notes           TEXT
);

CREATE TABLE IF NOT EXISTS boiler_models (
  id                     INTEGER PRIMARY KEY,
  brand                  TEXT NOT NULL,
  brand_group            TEXT,             -- Vaillant Group, BDR Thermea, Bosch, Ariston Group, ...
  series                 TEXT,             -- commercial family, e.g. 'Cerapur 4', 'ecoTEC plus'
  model_name             TEXT NOT NULL,
  model_name_norm        TEXT NOT NULL,    -- lowercase, no spaces/punctuation, used for dedup + matching
  category               TEXT,             -- combi | system | heat_only | unknown
  condensing             TEXT,             -- yes | no | unknown
  fuel                   TEXT,             -- natural_gas | lpg | gas_unspecified | heating_oil | multi | unknown
  fuel_derived           TEXT,             -- set by scripts/label_fuel.py where fuel is empty: natural_gas | lpg | gas_unspecified | heating_oil | electric
  fuel_derived_rule      TEXT,             -- series rule n (URL in data/rules/series_fuel_rules.csv) or the efficiency rule
  fuel_label             TEXT,             -- display label, e.g. 'gas (series source)', 'gas or oil (fuel not yet known)'
  energy_carrier         TEXT,             -- combustion | electric
  energy_carrier_rule    TEXT,
  maintenance_flanders   TEXT,             -- mandatory_2y | mandatory_1y | mandatory_1y_if_20kw | not_mandatory_oil_below_20kw | mandatory_interval_by_fuel | not_mandatory_electric | unknown
  gas_category           TEXT,             -- as on plate, e.g. I2E+, II2E+3P
  appliance_types        TEXT,             -- JSON array per NBN CR 1749, e.g. ["B23","C13","C33"]
  burner_type            TEXT,             -- atmospheric_non_premix_GI | premix_GI | fan_burner_GII | unknown
  output_kw_min_8060     REAL,
  output_kw_max_8060     REAL,
  output_kw_min_5030     REAL,
  output_kw_max_5030     REAL,
  input_kw_min           REAL,
  input_kw_max           REAL,
  seasonal_efficiency_pct REAL,            -- ηs per Reg. 811/2013
  energy_class           TEXT,
  eprel_registration     TEXT,
  ce_pin                 TEXT,             -- e.g. CE-0063CL1234
  market_from            INTEGER,
  market_to              INTEGER,
  market_years_evidence  TEXT,
  sold_in_belgium        TEXT,             -- confirmed | likely | unknown | no
  sold_in_belgium_evidence TEXT,
  typeplate_layout_notes TEXT,
  serial_format          TEXT,
  serial_year_rule       TEXT,
  install_manual_url     TEXT,
  service_manual_url     TEXT,
  confidence             TEXT,             -- high | medium | low
  notes                  TEXT,
  created_at             TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at             TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Dedup key: brand + normalised model + max output. Variants are kept as aliases, never merged blindly.
CREATE UNIQUE INDEX IF NOT EXISTS ux_model_dedup
  ON boiler_models (lower(brand), model_name_norm, IFNULL(output_kw_max_8060, -1));

CREATE TABLE IF NOT EXISTS model_aliases (
  id          INTEGER PRIMARY KEY,
  model_id    INTEGER NOT NULL REFERENCES boiler_models(id) ON DELETE CASCADE,
  alias       TEXT NOT NULL,
  alias_norm  TEXT NOT NULL,
  kind        TEXT NOT NULL,   -- variant | rebadge | marketing_name | eprel_identifier | misspelling
  alias_brand TEXT,            -- for rebadges across brands within one group
  source_id   TEXT REFERENCES sources(id)
);
CREATE INDEX IF NOT EXISTS ix_alias_norm ON model_aliases(alias_norm);

CREATE TABLE IF NOT EXISTS model_codes (
  id        INTEGER PRIMARY KEY,
  model_id  INTEGER NOT NULL REFERENCES boiler_models(id) ON DELETE CASCADE,
  code      TEXT NOT NULL,     -- article / product number, e.g. 0010021967, 7716010415
  code_kind TEXT,              -- article | product | ean
  source_id TEXT REFERENCES sources(id)
);
CREATE INDEX IF NOT EXISTS ix_code ON model_codes(code);

CREATE TABLE IF NOT EXISTS images (
  id           INTEGER PRIMARY KEY,
  model_id     INTEGER REFERENCES boiler_models(id) ON DELETE CASCADE,
  burner_id    INTEGER REFERENCES burners(id) ON DELETE CASCADE,
  kind         TEXT NOT NULL,  -- appliance_front | typeplate | label | field_photo
  source_url   TEXT,
  local_path   TEXT,           -- under images/, internal matching only
  sha256       TEXT,
  licence_note TEXT NOT NULL DEFAULT 'manufacturer copyright - internal matching only, do not redistribute',
  retrieved_at TEXT
);

CREATE TABLE IF NOT EXISTS burners (
  id           INTEGER PRIMARY KEY,
  brand        TEXT NOT NULL,
  model        TEXT NOT NULL,
  model_norm   TEXT NOT NULL,
  fuel         TEXT,           -- oil | gas | dual
  forced_draught TEXT,         -- yes | no | unknown
  output_kw_min REAL,
  output_kw_max REAL,
  market_from  INTEGER,
  market_to    INTEGER,
  notes        TEXT,
  UNIQUE (brand, model_norm)
);

CREATE TABLE IF NOT EXISTS provenance (
  id          INTEGER PRIMARY KEY,
  entity      TEXT NOT NULL,   -- boiler_models | burners | model_aliases | model_codes | images
  entity_id   INTEGER NOT NULL,
  field       TEXT NOT NULL,
  value       TEXT,
  source_id   TEXT NOT NULL REFERENCES sources(id),
  url         TEXT NOT NULL,
  retrieved_at TEXT NOT NULL,
  raw_path    TEXT,            -- file under raw/ the value was parsed from
  note        TEXT
);
CREATE INDEX IF NOT EXISTS ix_prov_entity ON provenance(entity, entity_id, field);

-- Field photos submitted by technicians (design: sources/field_photo_design.md). Not built yet.
CREATE TABLE IF NOT EXISTS field_submissions (
  id            INTEGER PRIMARY KEY,
  submitted_at  TEXT NOT NULL,
  submitter_id  TEXT NOT NULL,       -- pseudonymous technician id, no personal data
  photo_paths   TEXT NOT NULL,       -- JSON array: typeplate + front
  ocr_json      TEXT,                -- raw OCR of typeplate
  proposed_json TEXT NOT NULL,       -- proposed field values
  matched_model_id INTEGER REFERENCES boiler_models(id),
  status        TEXT NOT NULL DEFAULT 'pending',  -- pending | approved | rejected | merged
  reviewer      TEXT,
  reviewed_at   TEXT,
  review_note   TEXT
);
