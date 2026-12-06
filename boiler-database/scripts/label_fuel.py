"""Label every boiler model: energy carrier, derived fuel, display label and Flanders maintenance duty.

Keeps `fuel` (stated by a source or in the model name) untouched. Adds, per model:
  energy_carrier       combustion | electric | NULL
  energy_carrier_rule  why
  fuel_derived         natural_gas | lpg | gas_unspecified | heating_oil | electric | NULL  (only where `fuel` is empty)
  fuel_derived_rule    which rule (series rule id + URL, or the efficiency rule)
  fuel_label           human label, e.g. 'gas (series source)', 'gas or oil (fuel not yet known)'
  maintenance_flanders mandatory_2y | mandatory_1y | mandatory_1y_if_20kw | not_mandatory_oil_below_20kw |
                       mandatory_interval_by_fuel | not_mandatory_electric | unknown

Rules
1. Efficiency (EU 811/2013): electric boilers are rated with primary energy factor 2.5, so seasonal efficiency
   <= 50 % means electric; >= 70 % means fuel-fired (combustion). In EPREL boiler data nothing falls between 42 and 69.
2. Series rules: data/rules/series_fuel_rules.csv, each with its own URL, quote, date and method. First match wins.
   A rule never overrides a stated fuel and never contradicts the efficiency rule (conflicts are reported, not applied).
3. Maintenance (vlaanderen.be): gas every 2 years; liquid fuel >= 20 kW every year; electric not mandatory.
    scripts/.venv/bin/python -I scripts/label_fuel.py
"""
import collections
import csv
import re
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAS = {"natural_gas", "lpg", "gas_unspecified"}
COLS = {"energy_carrier": "TEXT", "energy_carrier_rule": "TEXT", "fuel_derived": "TEXT",
        "fuel_derived_rule": "TEXT", "fuel_label": "TEXT", "maintenance_flanders": "TEXT"}
EFF_URL = "https://eur-lex.europa.eu/eli/reg_del/2013/811/oj"
MAINT_URL = "https://www.vlaanderen.be/verplicht-onderhoud-van-uw-cv-installatie-centrale-verwarming"
ELEC_MAINT_URL = "https://www.vlaanderen.be/onderhoud-van-kachels-haarden-geisers-doorstromers-elektrische-verwarmingstoestellen"
TODAY = date.today().isoformat()


def family(f):
    return "gas" if f in GAS else "oil" if f == "heating_oil" else "electric" if f == "electric" else None


def main():
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    have = {r[1] for r in db.execute("pragma table_info(boiler_models)")}
    for c, t in COLS.items():
        if c not in have:
            db.execute(f"alter table boiler_models add column {c} {t}")
    rules = []
    for i, r in enumerate(csv.DictReader(open(ROOT / "data" / "rules" / "series_fuel_rules.csv", encoding="utf-8")), 1):
        rules.append((i, re.compile(r["brand_regex"], re.I), re.compile(r["model_regex"] or ".", re.I), r))
    named = {mid for (mid,) in db.execute(
        "select entity_id from provenance where entity='boiler_models' and field='fuel' and note like 'fuel stated in model name%'")}
    db.execute("delete from provenance where entity='boiler_models' and field in (%s)" % ",".join("?" * len(COLS)), list(COLS))
    stats, conflicts = collections.Counter(), []

    def prov(mid, field, value, src, url, note):
        db.execute("""insert into provenance(entity,entity_id,field,value,source_id,url,retrieved_at,note)
                      values('boiler_models',?,?,?,?,?,?,?)""", (mid, field, value, src, url, TODAY, note))

    for mid, brand, model, fuel, eta, out in db.execute(
            "select id, brand, model_name, fuel, seasonal_efficiency_pct, output_kw_max_8060 from boiler_models").fetchall():
        carrier = rule_c = None
        if family(fuel) in ("gas", "oil"):
            carrier, rule_c = "combustion", "stated fuel"
        elif eta is not None and eta <= 50:
            carrier, rule_c = "electric", f"seasonal efficiency {eta:g} % <= 50 % (EU 811/2013: electric rated with CC=2.5)"
        elif eta is not None and eta >= 70:
            carrier, rule_c = "combustion", f"seasonal efficiency {eta:g} % >= 70 % (fuel-fired range under EU 811/2013)"
        derived = rule_d = d_url = None
        if not fuel:
            for i, rb, rm, r in rules:
                if rb.search(brand) and rm.search(model):
                    fam = family(r["fuel"])
                    if (fam == "electric" and carrier == "combustion") or (fam in ("gas", "oil") and carrier == "electric"):
                        conflicts.append((brand, model, r["fuel"], carrier, i))
                        break
                    derived, d_url = r["fuel"], r["url"]
                    rule_d = f"series rule {i} ({r['method']}): {r['evidence'][:120]}"
                    if fam == "electric":
                        carrier, rule_c = "electric", f"series rule {i}"
                    elif carrier is None:
                        carrier, rule_c = "combustion", f"series rule {i}"
                    break
            if derived is None and carrier == "electric":
                derived, rule_d, d_url = "electric", rule_c, EFF_URL
        final = fuel or derived
        fam = family(final)
        if fuel:
            basis = "model name" if mid in named else "source"
        elif derived and rule_d.startswith("series"):
            basis = "series source"
        elif derived:
            basis = "efficiency rule"
        if fam:
            label = f"{fam} ({basis})"
        elif carrier == "combustion":
            label = "gas or oil (fuel not yet known)"
        else:
            label = "unknown"
        if fam == "gas":
            maint = "mandatory_2y"
        elif fam == "oil":
            maint = "mandatory_1y_if_20kw" if out is None else "mandatory_1y" if out >= 20 else "not_mandatory_oil_below_20kw"
        elif fam == "electric":
            maint = "not_mandatory_electric"
        elif carrier == "combustion":
            maint = "mandatory_interval_by_fuel"
        else:
            maint = "unknown"
        db.execute("""update boiler_models set energy_carrier=?, energy_carrier_rule=?, fuel_derived=?, fuel_derived_rule=?,
                      fuel_label=?, maintenance_flanders=? where id=?""", (carrier, rule_c, derived, rule_d, label, maint, mid))
        if carrier:
            if rule_c == "stated fuel":
                src = db.execute("select source_id, url from provenance where entity='boiler_models' and entity_id=? and field='fuel' order by id limit 1", (mid,)).fetchone()
                prov(mid, "energy_carrier", carrier, src[0], src[1], "follows stated fuel")
            elif rule_c.startswith("series"):
                prov(mid, "energy_carrier", carrier, "series_fuel_rules", d_url, rule_c)
            else:
                prov(mid, "energy_carrier", carrier, "eu_reg_811_2013", EFF_URL, rule_c)
        if derived:
            prov(mid, "fuel_derived", derived, "series_fuel_rules" if rule_d.startswith("series") else "eu_reg_811_2013", d_url, rule_d)
        if maint != "unknown":
            prov(mid, "maintenance_flanders", maint, "flanders_maintenance", ELEC_MAINT_URL if fam == "electric" else MAINT_URL,
                 "derived from fuel family and output")
        stats[label] += 1
    db.commit()
    for k, v in stats.most_common():
        print(f"{v:6d}  {k}")
    print("maintenance:", dict(db.execute("select maintenance_flanders, count(*) from boiler_models group by 1").fetchall()))
    if conflicts:
        print(f"{len(conflicts)} rule conflicts not applied, e.g.", conflicts[:5])


if __name__ == "__main__":
    main()
