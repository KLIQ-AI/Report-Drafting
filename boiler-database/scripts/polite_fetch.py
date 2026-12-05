"""Polite, cached HTTP fetching shared by every source script.

Rules enforced here (see README):
- one request at a time, 2-5 s random delay between requests
- clear User-Agent with contact address
- robots.txt checked before every URL (cached per host)
- retries with exponential backoff on 429/5xx/network errors
- every response cached under raw/<source>/<YYYY-MM-DD>/ so nothing is fetched twice
- stops (raises SourceBlocked) on 403/CAPTCHA/bot-protection; never tries to bypass it
"""
from __future__ import annotations

import hashlib
import json
import random
import time
import urllib.robotparser
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
USER_AGENT = "HeatScanReferenceBot/0.1 (KLIQ AI BV; boiler reference research; contact: vincent@kliq.photo)"
MIN_DELAY, MAX_DELAY = 2.0, 5.0
MAX_RETRIES = 4
MAX_BYTES_WITHOUT_ASKING = 1_000_000_000  # 1 GB: ask Vincent first

BOT_WALL_MARKERS = ("captcha", "cf-challenge", "are you a robot", "access denied", "bot protection")


class SourceBlocked(Exception):
    """The source refused us. Stop the source and report; do not work around it."""


class _Fetcher:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._last = 0.0

    def _sleep(self) -> None:
        wait = random.uniform(MIN_DELAY, MAX_DELAY) - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def robots(self, url: str) -> urllib.robotparser.RobotFileParser | None:
        host = "{0.scheme}://{0.netloc}".format(urlparse(url))
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            self._sleep()
            try:
                r = self.session.get(host + "/robots.txt", timeout=30)
            except requests.RequestException:
                self._robots[host] = None
                return None
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                self._robots[host] = rp
            elif r.status_code in (401, 403):
                rp.disallow_all = True
                self._robots[host] = rp
            else:  # 404 etc: no robots.txt means allowed
                rp.allow_all = True
                self._robots[host] = rp
        return self._robots[host]

    def allowed(self, url: str) -> bool:
        rp = self.robots(url)
        return bool(rp and rp.can_fetch(USER_AGENT, url))

    def get(self, url: str, source: str, *, ext: str = "", force: bool = False,
            headers: dict | None = None) -> Path:
        cache_dir = RAW / source
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        existing = list(cache_dir.glob(f"*/{key}*")) if cache_dir.exists() else []
        existing = [p for p in existing if not p.name.endswith(".meta.json")]
        if existing and not force:
            return existing[0]
        if not self.allowed(url):
            raise SourceBlocked(f"robots.txt disallows {url}")
        out_dir = cache_dir / date.today().isoformat()
        out_dir.mkdir(parents=True, exist_ok=True)
        for attempt in range(MAX_RETRIES):
            self._sleep()
            try:
                r = self.session.get(url, timeout=60, headers=headers, stream=True)
            except requests.RequestException as e:
                if attempt == MAX_RETRIES - 1:
                    raise
                time.sleep(2 ** attempt * 5)
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt * 10)
                continue
            if r.status_code in (401, 403):
                raise SourceBlocked(f"HTTP {r.status_code} on {url}")
            size = int(r.headers.get("Content-Length") or 0)
            if size > MAX_BYTES_WITHOUT_ASKING:
                raise SourceBlocked(f"{url} is {size/1e9:.1f} GB: ask Vincent before downloading")
            body = r.content
            head = body[:4000].decode("utf-8", "ignore").lower()
            if "text/html" in r.headers.get("Content-Type", "") and any(m in head for m in BOT_WALL_MARKERS):
                raise SourceBlocked(f"bot protection on {url}")
            path = out_dir / (key + ext)
            path.write_bytes(body)
            (out_dir / (key + ".meta.json")).write_text(json.dumps({
                "url": url, "status": r.status_code, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "content_type": r.headers.get("Content-Type"), "bytes": len(body)}, indent=1))
            return path
        raise SourceBlocked(f"gave up after {MAX_RETRIES} retries: {url}")


fetcher = _Fetcher()
