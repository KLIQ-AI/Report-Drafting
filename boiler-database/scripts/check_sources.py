"""Phase 0 helper: check robots.txt and locate terms pages for every source in sources/sources.csv.

Run on the Mac mini (open network):
    cd "$HOME/Desktop/KLIQ BRAIN/product/heatscan/boiler-database"
    scripts/.venv/bin/python -I scripts/check_sources.py

Writes sources/robots_check_<date>.csv and copies robots.txt files to raw/robots/<date>/.
It does not judge the terms: it lists candidate terms/disclaimer links per site for a human
(or Claude) to read, and records the result in sources.csv by hand. ~45 hosts x 2-5 s = ~3-5 min.
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polite_fetch import ROOT, USER_AGENT, SourceBlocked, fetcher  # noqa: E402

TERMS_RE = re.compile(r'href="([^"]+)"[^>]*>([^<]*(?:voorwaarden|conditions|terms|disclaimer|juridisch|legal|mentions l[ée]gales|gebruiksvoorwaarden|copyright)[^<]*)<', re.I)


def main() -> None:
    rows = list(csv.DictReader(open(ROOT / "sources" / "sources.csv", encoding="utf-8")))
    out = ROOT / "sources" / f"robots_check_{date.today().isoformat()}.csv"
    seen: set[str] = set()
    results = []
    for row in rows:
        url = row["url"]
        if not url.startswith("http"):
            continue
        host = urlparse(url).netloc
        res = {"id": row["id"], "url": url, "host": host, "robots_txt": "", "url_allowed": "",
               "landing_status": "", "terms_candidates": "", "error": ""}
        try:
            rp = fetcher.robots(url)
            res["robots_txt"] = "missing_or_unreachable" if rp is None else "found_or_default"
            res["url_allowed"] = str(fetcher.allowed(url))
            crawl_delay = rp.crawl_delay(USER_AGENT) if rp else None
            if crawl_delay:
                res["robots_txt"] += f"; crawl-delay={crawl_delay}"
            if host not in seen and res["url_allowed"] == "True":
                seen.add(host)
                home = f"https://{host}/"
                page = fetcher.get(home, "robots_check", ext=".html")
                html = page.read_text("utf-8", "ignore")
                cands = {urljoin(home, h) for h, _ in TERMS_RE.findall(html)}
                res["terms_candidates"] = " | ".join(sorted(cands)[:6])
                res["landing_status"] = "ok"
        except SourceBlocked as e:
            res["error"] = f"BLOCKED: {e}"
        except Exception as e:  # report and continue with the next source
            res["error"] = f"{type(e).__name__}: {e}"
        results.append(res)
        print(f"{res['id']:<22} allowed={res['url_allowed']:<5} {res['error'] or res['robots_txt']}")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
