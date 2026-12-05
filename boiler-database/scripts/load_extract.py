"""Load a pipe-separated extract (data/extracts/*.psv) into boilers.sqlite with provenance per value.

Extract columns (header line required):
brand|brand_group|series|model|category|fuel|condensing|output_kw_max|gas_category|article_code|doc_url|page_url|evidence_note

Only values the source states go into an extract; empty = unknown. The loader never fills gaps.
Usage: scripts/.venv/bin/python -I scripts/load_extract.py data/extracts/<file>.psv <source_id> <retrieved YYYY-MM-DD> [sold_in_belgium]
"""
import csv
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


FIELDS = ["brand_group", "series", "category", "fuel", "condensing", "output_kw_max_8060", "gas_category",
          "install_manual_url", "sold_in_belgium"]


def main(path: str, source_id: str, retrieved: str, sold_be: str = "") -> None:
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    db.execute("PRAGMA foreign_keys=ON")
    if not db.execute("select 1 from sources where id=?", (source_id,)).fetchone():
        sys.exit(f"unknown source {source_id}: add it to sources/sources.csv and run init_db.py")
    new = upd = 0
    for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="|"):
        r = {k.strip(): (v or "").strip() for k, v in r.items()}
        if not r["brand"] or not r["model"]:
            continue
        out = float(r["output_kw_max"].replace(",", ".")) if r.get("output_kw_max") else None
        mnorm = norm(r["model"])
        row = db.execute("""select id from boiler_models where lower(brand)=lower(?) and model_name_norm=?
                            and IFNULL(output_kw_max_8060,-1)=IFNULL(?,-1)""", (r["brand"], mnorm, out)).fetchone()
        vals = {"brand_group": r.get("brand_group"), "series": r.get("series"), "category": r.get("category"),
                "fuel": r.get("fuel"), "condensing": r.get("condensing"), "output_kw_max_8060": out,
                "gas_category": r.get("gas_category"), "install_manual_url": r.get("doc_url"),
                "sold_in_belgium": sold_be}
        if row:
            mid = row[0]
            upd += 1
            for f in FIELDS:  # fill only empty fields; conflicts are kept in provenance only
                if vals[f] not in (None, ""):
                    db.execute(f"update boiler_models set {f}=COALESCE(NULLIF({f},''),?), updated_at=datetime('now') where id=?", (vals[f], mid))
        else:
            cur = db.execute("""insert into boiler_models (brand, model_name, model_name_norm, confidence, notes,
                    brand_group, series, category, fuel, condensing, output_kw_max_8060, gas_category,
                    install_manual_url, sold_in_belgium, sold_in_belgium_evidence)
                    values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                             (r["brand"], r["model"], mnorm, "medium", r.get("evidence_note") or None,
                              *[vals[f] or None for f in FIELDS],
                              (f"listed on {r['page_url']}" if sold_be else None)))
            mid = cur.lastrowid
            new += 1
        prov = [("brand", r["brand"]), ("model_name", r["model"])] + [(f, vals[f]) for f in FIELDS if vals[f] not in (None, "")]
        for f, v in prov:
            if not db.execute("select 1 from provenance where entity='boiler_models' and entity_id=? and field=? and source_id=? and value=?",
                              (mid, f, source_id, str(v))).fetchone():
                db.execute("""insert into provenance (entity, entity_id, field, value, source_id, url, retrieved_at, raw_path, note)
                              values ('boiler_models',?,?,?,?,?,?,?,?)""",
                           (mid, f, str(v), source_id, r["page_url"], retrieved, path, r.get("evidence_note") or None))
        if r.get("article_code"):
            for code in re.split(r"[ ,;]+", r["article_code"]):
                if code and not db.execute("select 1 from model_codes where model_id=? and code=?", (mid, code)).fetchone():
                    db.execute("insert into model_codes (model_id, code, code_kind, source_id) values (?,?,?,?)", (mid, code, "article", source_id))
    db.execute("update sources set last_run=? where id=?", (retrieved, source_id))
    db.commit()
    print(f"{path}: {new} new, {upd} matched existing")


if __name__ == "__main__":
    main(*sys.argv[1:])
