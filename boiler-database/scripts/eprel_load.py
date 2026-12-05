"""Phase 1: load space heaters / combination heaters from the EPREL public API into boilers.sqlite.

Run on the Mac mini (open network). The key is read from ~/.config/heatscan/eprel_api_key (chmod 600)
or the EPREL_API_KEY environment variable. It is never printed, logged or written to raw/.

    cd "$HOME/Desktop/KLIQ BRAIN/product/heatscan/boiler-database"
    scripts/.venv/bin/python -I scripts/eprel_load.py --probe        # 1 request: check key + response shape
    scripts/.venv/bin/python -I scripts/eprel_load.py --max-pages 3  # small test
    scripts/.venv/bin/python -I scripts/eprel_load.py                # full run (estimate printed first)

EPREL KEY TERMS (key letter, Dec 2026): use the key ONLY on endpoints that return more than one model
(this script calls only the paginated list endpoint, never a single-model endpoint); header X-API-KEY;
limit 5 requests/s (we do 1 per 2-5 s); cache everything (raw/eprel_api/); never disclose the key.

ENDPOINTS ARE UNVERIFIED: the EPREL docs page is a JS app our fetcher could not read. The paths below
follow the commonly documented public API form. --probe shows what the server actually answers; if
the paths or field names differ, adjust BASE/LIST_PATH/FIELD_MAP and re-run. Raw JSON is cached per page,
so a mapping fix needs no re-download (use --from-cache).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sqlite3
import sys
import time
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "eprel_api" / date.today().isoformat()
BASE = "https://eprel.ec.europa.eu/api"
GROUP = "spaceheaters"
LIST_PATH = f"/products/{GROUP}"
PAGE_SIZE = 100
UA = "HeatScanReferenceBot/0.1 (KLIQ AI BV; contact: vincent@kliq.photo)"
SOURCE_ID = "eprel_api"

# EPREL JSON key (case-insensitive, first match wins) -> boiler_models column
FIELD_MAP = {
    "brand": ["supplierOrTrademark", "supplierName", "trademark"],
    "model_name": ["modelIdentifier", "modelIdentifierOfSupplier"],
    "eprel_registration": ["eprelRegistrationNumber", "registrationNumber"],
    "energy_class": ["energyClass", "spaceHeatingEnergyClass", "energyClassSpaceHeating"],
    "seasonal_efficiency_pct": ["seasonalSpaceHeatingEnergyEfficiency", "seasonalEfficiency", "etaS"],
    "output_kw_max_8060": ["ratedHeatOutput", "prated", "ratedHeatOutputPrated"],
    "category_raw": ["category", "heaterType", "type"],
    "fuel_raw": ["fuel", "energySource", "fuelType"],
    "on_market_from": ["onMarketStartDate", "placementDate", "firstPublicationDate"],
    "on_market_to": ["onMarketEndDate"],
}


def key() -> str:
    k = os.environ.get("EPREL_API_KEY")
    p = Path.home() / ".config" / "heatscan" / "eprel_api_key"
    if not k and p.exists():
        k = p.read_text().strip()
    if not k:
        sys.exit(f"No EPREL key: put it in {p} (chmod 600) or set EPREL_API_KEY.")
    return k


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())


def pick(rec: dict, names: list[str]):
    low = {k.lower(): v for k, v in rec.items()}
    for n in names:
        v = low.get(n.lower())
        if v not in (None, "", []):
            return v
    return None


def get_page(s: requests.Session, page: int) -> dict:
    cache = RAW / f"page_{page:05d}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    url = f"{BASE}{LIST_PATH}?_page={page}&_limit={PAGE_SIZE}"
    for attempt in range(5):
        time.sleep(random.uniform(2, 5))
        r = s.get(url, timeout=60)
        if r.status_code in (401, 403):
            sys.exit(f"HTTP {r.status_code}: key rejected or not whitelisted for listing. Stop and report.")
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt * 10)
            continue
        r.raise_for_status()
        data = r.json()
        RAW.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(), "body": data}))
        return {"url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(), "body": data}
    sys.exit(f"gave up on {url}")


def records(body) -> list[dict]:
    if isinstance(body, list):
        return body
    for k in ("hits", "items", "data", "results", "content"):
        if isinstance(body.get(k), list):
            return body[k]
    return []


def total(body) -> int | None:
    for k in ("size", "total", "totalElements", "totalHits", "count"):
        if isinstance(body, dict) and isinstance(body.get(k), int):
            return body[k]
    return None


def load(db: sqlite3.Connection, page_doc: dict) -> int:
    n = 0
    for rec in records(page_doc["body"]):
        v = {f: pick(rec, names) for f, names in FIELD_MAP.items()}
        if not v["brand"] or not v["model_name"]:
            continue
        brand, model = str(v["brand"]).strip(), str(v["model_name"]).strip()
        out = float(v["output_kw_max_8060"]) if isinstance(v["output_kw_max_8060"], (int, float)) else None
        mnorm = norm(model)
        row = db.execute("select id from boiler_models where lower(brand)=lower(?) and model_name_norm=? and IFNULL(output_kw_max_8060,-1)=IFNULL(?,-1)",
                         (brand, mnorm, out)).fetchone()
        if row:
            mid = row[0]
        else:
            mid = db.execute("insert into boiler_models(brand,model_name,model_name_norm,output_kw_max_8060,sold_in_belgium,confidence,notes) values(?,?,?,?,'unknown','high',?)",
                             (brand, model, mnorm, out, "from EPREL (EU-wide register; Belgian sale not implied)")).lastrowid
        reg = v["eprel_registration"]
        url = f"https://eprel.ec.europa.eu/screen/product/{GROUP}/{reg}" if reg else page_doc["url"]
        for col in ("eprel_registration", "energy_class", "seasonal_efficiency_pct"):
            if v[col] not in (None, ""):
                db.execute(f"update boiler_models set {col}=COALESCE({col},?) where id=?", (v[col], mid))
        notes = {k: v[k] for k in ("category_raw", "fuel_raw", "on_market_from", "on_market_to") if v[k]}
        if notes:
            db.execute("update boiler_models set notes=COALESCE(notes||'; ','')||? where id=?", ("EPREL " + json.dumps(notes, ensure_ascii=False), mid))
        for f, val in v.items():
            if val not in (None, ""):
                db.execute("insert into provenance(entity,entity_id,field,value,source_id,url,retrieved_at,raw_path) values('boiler_models',?,?,?,?,?,?,?)",
                           (mid, f, str(val), SOURCE_ID, url, page_doc["retrieved_at"][:10], str(RAW)))
        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--max-pages", type=int)
    ap.add_argument("--from-cache", action="store_true")
    ap.add_argument("--download-only", action="store_true", help="fetch and cache all pages, load nothing")
    a = ap.parse_args()
    s = requests.Session()
    s.headers.update({"User-Agent": UA})
    if not a.from_cache:
        s.headers["X-API-KEY"] = key()  # EPREL key letter: header X-API-KEY, server-side only
    first = get_page(s, 1)
    body = first["body"]
    if a.probe:
        recs = records(body)
        print("top-level keys:", list(body.keys()) if isinstance(body, dict) else "list")
        print("total:", total(body), "| records on page 1:", len(recs))
        if recs:
            print("fields of first record:", sorted(recs[0].keys()))
        return
    t = total(body)
    pages = (t // PAGE_SIZE + 1) if t else None
    if a.max_pages:
        pages = min(pages or a.max_pages, a.max_pages)
    if pages and not a.max_pages:
        est_h = pages * 3.5 / 3600
        print(f"{t} records, {pages} pages, ~{est_h:.1f} h at 2-5 s/request")
        if est_h > 2:
            sys.exit("Over 2 hours: ask Vincent first (rule 8). Re-run with --max-pages N to stay under.")
    if a.download_only:
        p = 2
        while not pages or p <= pages:
            doc = get_page(s, p)
            n = len(records(doc["body"]))
            if p % 25 == 0 or n == 0:
                print(f"page {p}: {n} records", flush=True)
            if n == 0:
                break
            p += 1
        print("download complete", flush=True)
        return
    db = sqlite3.connect(ROOT / "data" / "boilers.sqlite")
    loaded, p = 0, 1
    while True:
        doc = first if p == 1 else get_page(s, p)
        got = load(db, doc)
        loaded += got
        db.commit()
        print(f"page {p}: {got}")
        if not records(doc["body"]) or (pages and p >= pages):
            break
        p += 1
    db.execute("update sources set last_run=? where id=?", (date.today().isoformat(), SOURCE_ID))
    db.commit()
    print(f"loaded/updated {loaded} EPREL records")


if __name__ == "__main__":
    main()
