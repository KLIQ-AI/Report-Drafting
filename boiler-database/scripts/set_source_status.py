"""Update robots/terms status of a source in sources/sources.csv. Usage: set_source_status.py <id> <robots> <terms> <url_verified> [note to append] [new_url]"""
import csv, sys
from pathlib import Path
p = Path(__file__).resolve().parent.parent / "sources" / "sources.csv"
rows = list(csv.DictReader(open(p, encoding="utf-8")))
sid, robots, terms, ver = sys.argv[1:5]
note = sys.argv[5] if len(sys.argv) > 5 else ""
for r in rows:
    if r["id"] == sid:
        r["robots_status"], r["terms_status"], r["url_verified"] = robots, terms, ver
        if note: r["notes"] = (r["notes"] + " | " if r["notes"] else "") + "[2026-12-05] " + note
        if len(sys.argv) > 6: r["url"] = sys.argv[6]
        break
else:
    sys.exit(f"no source {sid}")
w = csv.DictWriter(open(p, "w", newline="", encoding="utf-8"), fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
