"""Canonical brand names + brand groups. EPREL supplier strings are mapped here; the original string stays as an alias."""
import re, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
# (regex on raw brand, canonical brand, group)
RULES = [
    (r"^vaillant", "Vaillant", "Vaillant Group"), (r"^bulex", "Bulex", "Vaillant Group"),
    (r"^saunier duval", "Saunier Duval", "Vaillant Group"), (r"^hermann saunier duval", "Hermann Saunier Duval", "Vaillant Group"),
    (r"^awb", "AWB", "Vaillant Group"), (r"^glow.?worm", "Glow-worm", "Vaillant Group"), (r"^protherm", "Protherm", "Vaillant Group"),
    (r"^bosch", "Bosch", "Bosch"), (r"^junkers", "Junkers", "Bosch"), (r"^buderus", "Buderus", "Bosch"), (r"^nefit", "Nefit", "Bosch"),
    (r"^worcester", "Worcester", "Bosch"), (r"^e\.?l\.?m\.? ?leblanc", "e.l.m. leblanc", "Bosch"),
    (r"^remeha", "Remeha", "BDR Thermea"), (r"^de dietrich", "De Dietrich", "BDR Thermea"), (r"^baxi", "Baxi", "BDR Thermea"),
    (r"^br(ö|oe)tje", "Brötje", "BDR Thermea"), (r"^chapp", "Chappée", "BDR Thermea"),
    (r"^viessmann", "Viessmann", "Viessmann (Carrier)"),
    (r"^ariston", "Ariston", "Ariston Group"), (r"^chaffoteaux", "Chaffoteaux", "Ariston Group"), (r"^elco", "Elco", "Ariston Group"),
    (r"^atag", "ATAG", "Ariston Group"),
    (r"^acv", "ACV", "Groupe Atlantic"), (r"^atlantic", "Atlantic", "Groupe Atlantic"), (r"^ygnis", "Ygnis", "Groupe Atlantic"),
    (r"^riello", "Riello", "Riello (Carrier)"), (r"^vok(è|e)ra", "Vokèra", "Riello (Carrier)"), (r"^beretta", "Beretta", "Riello (Carrier)"),
    (r"^wolf", "Wolf", "Wolf"), (r"^hoval", "Hoval", "Hoval"), (r"^ferroli", "Ferroli", "Ferroli"), (r"^intergas", "Intergas", "Intergas"),
    (r"^daikin", "Daikin", "Daikin"), (r"^weishaupt", "Weishaupt", "Weishaupt"),
]
def canon(raw):
    for rx, b, g in RULES:
        if re.search(rx, raw.strip(), re.I):
            return b, g
    return None, None
if __name__ == "__main__":
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    n = 0
    for mid, brand, group in db.execute("select id, brand, brand_group from boiler_models").fetchall():
        b, g = canon(brand)
        if not b:
            continue
        if b != brand:
            db.execute("insert into model_aliases(model_id,alias,alias_norm,kind,alias_brand,source_id) select ?,model_name,model_name_norm,'brand_spelling',?,'eprel_api' from boiler_models where id=?", (mid, brand, mid))
            db.execute("update boiler_models set brand=? where id=?", (b, mid)); n += 1
        db.execute("update boiler_models set brand_group=? where id=?", (g, mid))
    db.commit(); print(f"{n} brand names canonicalised")
