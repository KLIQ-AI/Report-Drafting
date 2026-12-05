"""Create data/boilers.sqlite from schema.sql and load the source register from sources/sources.csv."""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    db.executescript((ROOT / "scripts" / "schema.sql").read_text())
    for r in csv.DictReader(open(ROOT / "sources" / "sources.csv", encoding="utf-8")):
        db.execute(
            """INSERT INTO sources (id,name,url,layer,coverage,access_method,robots_status,terms_status,notes)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name, url=excluded.url, layer=excluded.layer,
                 coverage=excluded.coverage, access_method=excluded.access_method,
                 robots_status=excluded.robots_status, terms_status=excluded.terms_status, notes=excluded.notes""",
            (r["id"], r["name"], r["url"], r["layer"], f'{r["brands"]} | {r["years"]}', r["access_method"],
             r["robots_status"], r["terms_status"], r["notes"]))
    db.commit()
    n = db.execute("select count(*) from sources").fetchone()[0]
    print(f"boilers.sqlite ready, {n} sources registered")


if __name__ == "__main__":
    main()
