"""Mark fuel = gas where the model name itself states gas (Vincent, 2026-12-05: "only gas for the moment").

Only fills empty `fuel`. Never sets oil or electric. Never infers from brand, series or efficiency.
Rules (whole-word tests, so 'PEGASUS' does not count):
  lpg      : LPG, GPL, propane/propaan, Flüssiggas/Fluessiggas, butane, G30/G31 (test gases)
  natural_gas : aardgas, Erdgas, metano, NG, E-Gas, LL-Gas, G20/G25/G27 written in the name
  (electric-range models, seasonal efficiency <= 50 %, are skipped)
  gas_unspecified : a word that is or ends in 'gas'/'gaz' (Gas 120 Ace, TopGas, ecoGAS, TERMGAS, Gas-Brennwert)
Provenance points at the source and URL the model name came from, with note 'fuel stated in model name'.
    scripts/.venv/bin/python -I scripts/mark_gas.py [--dry-run]
"""
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LPG = re.compile(r"(?<![a-z])(lpg|gpl|propane?|propaan|fl(ü|ue|u)ssiggas|butane?|g30|g31)(?![a-z0-9])", re.I)
NAT = re.compile(r"(?<![a-z])(aardgas|erdgas|e-gas|ll-gas|metano|ng|g20|g25|g27)(?![a-z0-9])", re.I)
GAS = re.compile(r"[a-zäöü]*ga[sz](?![a-z])", re.I)  # word ending in gas/gaz; 'pegasus' fails (letters follow)


def classify(name):
    if LPG.search(name):
        return "lpg", LPG.search(name).group(0)
    if NAT.search(name):
        return "natural_gas", NAT.search(name).group(0)
    m = GAS.search(name)
    if m:
        return "gas_unspecified", m.group(0)
    return None, None


def main():
    dry = "--dry-run" in sys.argv
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    n = {}
    for mid, name in db.execute("select id, model_name from boiler_models where fuel is null and (seasonal_efficiency_pct is null or seasonal_efficiency_pct > 50)").fetchall():
        fuel, word = classify(name)
        if not fuel:
            continue
        src = db.execute("""select source_id, url, retrieved_at, raw_path from provenance
                            where entity='boiler_models' and entity_id=? and field='model_name' order by id limit 1""", (mid,)).fetchone()
        if not src:
            continue  # no provenance for the name itself: leave empty
        n[fuel] = n.get(fuel, 0) + 1
        if dry:
            print(fuel, "|", word, "|", name)
            continue
        db.execute("update boiler_models set fuel=?, updated_at=datetime('now') where id=?", (fuel, mid))
        db.execute("""insert into provenance(entity,entity_id,field,value,source_id,url,retrieved_at,raw_path,note)
                      values('boiler_models',?,'fuel',?,?,?,?,?,?)""",
                   (mid, fuel, src[0], src[1], src[2], src[3], f"fuel stated in model name ('{word}'); marked {date.today().isoformat()}"))
    if not dry:
        db.commit()
    print(n)


if __name__ == "__main__":
    main()
