"""Load boilers (not heat pumps etc.) from the cached EPREL pages in raw/eprel_api/ into boilers.sqlite.

No network: run eprel_load.py --download-only first. Only records whose `type` is in BOILER_TYPES are loaded,
and only if EPREL declares them available in Belgium (BE listed, or availability = ALL EU/EEA).
    scripts/.venv/bin/python -I scripts/eprel_boilers.py [--types]   # --types: just count record types
"""
import collections
import glob
import json
import re
import sqlite3
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = "eprel_api"
BOILER_TYPES = {"BOILER", "FUEL_BOILER", "GAS_BOILER", "OIL_BOILER", "BOILER_SPACE_HEATER", "BOILER_COMBINATION_HEATER", "COGENERATION"}  # adjusted after --types
TODAY = date.today()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())


def ymd(v):
    # EPREL contains typos such as year 215; accept only plausible years, else unknown
    if isinstance(v, list) and len(v) >= 1 and 1980 <= v[0] <= TODAY.year + 30:
        try:
            return date(v[0], v[1] if len(v) > 1 else 1, v[2] if len(v) > 2 else 1)
        except ValueError:
            return None
    return None


def pages():
    for f in sorted(glob.glob(str(ROOT / "raw" / "eprel_api" / "*" / "page_*.json"))):
        d = json.load(open(f))
        yield f, d["retrieved_at"][:10], d["body"].get("hits", [])


def main():
    if "--types" in sys.argv:
        c = collections.Counter()
        for _, _, hits in pages():
            for x in hits:
                c[(x.get("type"), x.get("category"))] += 1
        for k, v in c.most_common():
            print(v, k)
        return
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    db.execute("PRAGMA foreign_keys=ON")
    stats = collections.Counter()
    for f, retrieved, hits in pages():
        for x in hits:
            if x.get("type") not in BOILER_TYPES:
                stats["skip_type"] += 1
                continue
            if x.get("status") != "PUBLISHED":
                stats["skip_status"] += 1
                continue
            countries = x.get("modelAvailabilityInEUEEACountries") or x.get("modelAvailabilityInCountries") or []
            avail = x.get("availabilityInEUEEACountries")
            if "BE" in countries:
                be, be_ev = "confirmed", "EPREL supplier declaration: model available in BE"
            elif avail == "ALL":
                be, be_ev = "likely", "EPREL supplier declaration: available in all EU/EEA countries"
            else:
                stats["skip_not_be"] += 1
                continue
            brand = (x.get("supplierOrTrademark") or "").strip()
            model = (x.get("modelIdentifier") or "").strip()
            if not brand or not model:
                continue
            reg = str(x.get("eprelRegistrationNumber") or "")
            url = f"https://eprel.ec.europa.eu/screen/product/spaceheaters/{reg}"
            out = x.get("ratedHeatOutput")
            out = float(out) if isinstance(out, (int, float)) else None
            cat = {"COMBINATION_HEATER": "combi", "SPACE_HEATER": "space_heating_only"}.get(x.get("category"))
            start = ymd(x.get("onMarketFirstStartDate")) or ymd(x.get("onMarketStartDate"))
            end = ymd(x.get("onMarketEndDate"))
            vals = {
                "category": cat,
                "output_kw_max_8060": out,
                "seasonal_efficiency_pct": x.get("seasonalSpaceHeatingEnergyEfficiency"),
                "energy_class": x.get("energyClass"),
                "eprel_registration": reg or None,
                "market_from": start.year if start else None,
                "market_to": end.year if end and end <= TODAY else None,
                "sold_in_belgium": be,
            }
            mnorm = norm(model)
            row = db.execute("""select id, sold_in_belgium from boiler_models where lower(brand)=lower(?) and model_name_norm=?
                                and (output_kw_max_8060 is null or output_kw_max_8060=?) order by output_kw_max_8060 is null limit 1""",
                             (brand, mnorm, out)).fetchone()
            if not row:
                row = db.execute("select id, sold_in_belgium from boiler_models where eprel_registration=?", (reg,)).fetchone() if reg else None
            if row:
                mid = row[0]
                stats["merged"] += 1
                for c, v in vals.items():
                    if v is None:
                        continue
                    if c == "sold_in_belgium":  # never downgrade 'confirmed' from a BE manufacturer page
                        if row[1] != "confirmed":
                            db.execute("update boiler_models set sold_in_belgium=?, sold_in_belgium_evidence=? where id=?", (v, be_ev, mid))
                        continue
                    db.execute(f"update boiler_models set {c}=COALESCE({c},?), updated_at=datetime('now') where id=?", (v, mid))
            else:
                mid = db.execute("""insert into boiler_models(brand, model_name, model_name_norm, category, output_kw_max_8060,
                        seasonal_efficiency_pct, energy_class, eprel_registration, market_from, market_to, market_years_evidence,
                        sold_in_belgium, sold_in_belgium_evidence, confidence, notes)
                        values (?,?,?,?,?,?,?,?,?,?,?,?,?,'high',?)""",
                                 (brand, model, mnorm, cat, out, vals["seasonal_efficiency_pct"], vals["energy_class"], reg or None,
                                  vals["market_from"], vals["market_to"],
                                  "EPREL on-market start/end dates" if start else None, be, be_ev,
                                  f"EPREL type {x.get('type')}; trademark owner {x.get('trademarkOwner') or ''}".strip())).lastrowid
                stats["new"] += 1
            for c, v in [("brand", brand), ("model_name", model)] + list(vals.items()):
                if v not in (None, ""):
                    db.execute("insert into provenance(entity,entity_id,field,value,source_id,url,retrieved_at,raw_path) values('boiler_models',?,?,?,?,?,?,?)",
                               (mid, c, str(v), SRC, url, retrieved, f))
            if not db.execute("select 1 from model_aliases where model_id=? and alias_norm=?", (mid, mnorm)).fetchone():
                db.execute("insert into model_aliases(model_id,alias,alias_norm,kind,source_id) values(?,?,?,?,?)", (mid, model, mnorm, "eprel_identifier", SRC))
    db.execute("update sources set last_run=? where id=?", (TODAY.isoformat(), SRC))
    db.commit()
    print(dict(stats))


if __name__ == "__main__":
    main()
