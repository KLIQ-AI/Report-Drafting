"""Export every table of boilers.sqlite to data/export/<table>.csv and .json, and print coverage stats."""
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = ["boiler_models", "model_aliases", "model_codes", "burners", "images", "sources", "provenance"]


def main() -> None:
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    db.row_factory = sqlite3.Row
    out = ROOT / "data" / "export"
    out.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        rows = [dict(r) for r in db.execute(f"select * from {t} order by 1")]
        cols = [d[1] for d in db.execute(f"pragma table_info({t})")]
        with open(out / f"{t}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        (out / f"{t}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        print(f"{t}: {len(rows)} rows")
    print("\nModels per brand:")
    for r in db.execute("select brand, count(*) n, sum(condensing='yes') cond, sum(fuel='heating_oil') oil from boiler_models group by brand order by n desc"):
        print(f"  {r['brand']:<12} {r['n']:>4}  condensing={r['cond']}  oil={r['oil']}")
    cols = [d[1] for d in db.execute("pragma table_info(boiler_models)")]
    total = db.execute("select count(*) from boiler_models").fetchone()[0] or 1
    print("\nFill rate per column:")
    for c in cols:
        n = db.execute(f"select count(*) from boiler_models where {c} is not null and {c} != ''").fetchone()[0]
        print(f"  {c:<26} {n:>4} ({100*n//total}%)")


if __name__ == "__main__":
    main()
