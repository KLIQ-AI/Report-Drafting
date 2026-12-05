"""Attach article codes + label titles (aliases) from a document-library extract to existing models.
Match = longest existing model_name_norm (same brand group) contained in the normalised title.
Unmatched titles become new models (confidence low) so nothing is lost; they are listed for review.
Usage: load_doclabels.py <extract.psv> <source_id> <retrieved> <brand_for_new> <brand_group>"""
import csv, re, sqlite3, sys, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode().lower())
path, src, date, brand_new, group = sys.argv[1:6]
db = sqlite3.connect(ROOT/"data"/"boilers.sqlite")
models = db.execute("select id, model_name_norm from boiler_models where brand_group=?", (group,)).fetchall()
matched = new = 0; review = []
def prov(mid, f, v, url):
    db.execute("insert into provenance(entity,entity_id,field,value,source_id,url,retrieved_at,raw_path) values('boiler_models',?,?,?,?,?,?,?)", (mid,f,v,src,url,date,path))
for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="|"):
    t = norm(r["title"])
    cands = [(len(n), i) for i, n in models if len(n) >= 6 and n in t]
    if cands:
        mid = max(cands)[1]; matched += 1
    else:
        name = r["title"]
        cur = db.execute("""insert or ignore into boiler_models(brand,brand_group,series,model_name,model_name_norm,sold_in_belgium,sold_in_belgium_evidence,confidence,notes)
              values(?,?,?,?,?,'confirmed',?,'low',?)""", (brand_new, group, r["series"], name, norm(name), f"Belgian doc library {r['url']}",
              "model name = energy-label document title; may be a gas-variant of an existing model"))
        mid = cur.lastrowid or db.execute("select id from boiler_models where model_name_norm=?", (norm(name),)).fetchone()[0]
        if cur.rowcount:
            new += 1; models.append((mid, norm(name))); review.append(name)
            for f, v in (("brand", brand_new), ("model_name", name), ("series", r["series"]), ("sold_in_belgium", "confirmed")): prov(mid, f, v, r["url"])
    if r.get("article") and not db.execute("select 1 from model_codes where model_id=? and code=?", (mid, r["article"])).fetchone():
        db.execute("insert into model_codes(model_id,code,code_kind,source_id) values(?,?,?,?)", (mid, r["article"], "article (energy-label doc nr)", src))
        prov(mid, "model_code", r["article"], r["url"])
    if not db.execute("select 1 from model_aliases where model_id=? and alias_norm=?", (mid, t)).fetchone():
        db.execute("insert into model_aliases(model_id,alias,alias_norm,kind,source_id) values(?,?,?,?,?)", (mid, r["title"], t, "label_title", src))
db.execute("update sources set last_run=? where id=?", (date, src)); db.commit()
print(f"matched {matched}, new {new}"); [print("  new:", x) for x in review]
