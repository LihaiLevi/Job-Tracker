"""Polite HTTP: fixed User-Agent, delay between requests, ETag/Last-Modified cache, 429/5xx backoff."""
from __future__ import annotations

import gzip
import hashlib
import json
import logging
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)

USER_AGENT = "personal-job-tracker/0.1 (personal, non-commercial job alerts)"
DELAY_SECONDS = 0.7
WORKDAY_DELAY_SECONDS = 2.0
WORKDAY_JITTER_RANGE = (0.4, 1.2)
TIMEOUT = 20
MAX_RETRIES = 3
BACKOFF_STEPS = (2.0, 5.0, 10.0)
MAX_BACKOFF = 20.0
RETRYABLE_CODES = {429, 500, 502, 503, 504}
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "http_cache"

_last_request = 0.0
_last_host_request: dict[str, float] = {}


def _wait(url: str = "") -> None:
    global _last_request
    now = time.monotonic()
    gap = now - _last_request
    if gap < DELAY_SECONDS:
        time.sleep(DELAY_SECONDS - gap)
    if url:
        host = urllib.parse.urlsplit(url).hostname or ""
        if host.endswith("myworkdayjobs.com"):
            target_gap = WORKDAY_DELAY_SECONDS + random.uniform(*WORKDAY_JITTER_RANGE)
            host_gap = time.monotonic() - _last_host_request.get(host, 0.0)
            if host_gap < target_gap:
                time.sleep(target_gap - host_gap)
        _last_host_request[host] = time.monotonic()
    _last_request = time.monotonic()


def _retry_delay(err: Exception, attempt: int) -> float:
    if isinstance(err, urllib.error.HTTPError):
        ra = err.headers.get("Retry-After") if err.headers else None
        if ra:
            try:
                return min(max(float(ra), 0.5), MAX_BACKOFF)
            except ValueError:
                pass
    base = BACKOFF_STEPS[attempt] if attempt < len(BACKOFF_STEPS) else BACKOFF_STEPS[-1]
    return min(base + random.uniform(0.1, 0.8), MAX_BACKOFF)


def _open_with_retry(req: urllib.request.Request, *, timeout: float = TIMEOUT,
                     max_retries: int = MAX_RETRIES, allow_304: bool = False):
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw, resp.headers
        except urllib.error.HTTPError as e:
            if allow_304 and e.code == 304:
                raise
            if e.code in RETRYABLE_CODES and attempt < max_retries:
                delay = _retry_delay(e, attempt)
                log.warning("HTTP %s for %s; retrying in %.1fs (%d/%d)",
                            e.code, req.full_url, delay, attempt + 1, max_retries)
                time.sleep(delay)
                continue
            raise
        except (TimeoutError, urllib.error.URLError) as e:
            if attempt < 1:
                delay = _retry_delay(e, attempt)
                log.warning("Transient error for %s (%s); retrying in %.1fs",
                            req.full_url, e, delay)
                time.sleep(delay)
                continue
            raise


def _cache_path(url: str) -> Path:
    return CACHE_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".json")


def get_json(url: str, headers: dict | None = None):
    """GET url and parse JSON. Uses conditional requests when we have a cached copy."""
    cache_file = _cache_path(url)
    cached = None
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = None

    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json",
                   "Accept-Encoding": "gzip"}
    if headers:
        req_headers.update(headers)
    if cached:
        if cached.get("etag"):
            req_headers["If-None-Match"] = cached["etag"]
        if cached.get("last_modified"):
            req_headers["If-Modified-Since"] = cached["last_modified"]

    _wait(url)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        raw, resp_headers = _open_with_retry(req, allow_304=True)
        body = raw.decode("utf-8")
        etag, last_mod = resp_headers.get("ETag"), resp_headers.get("Last-Modified")
    except urllib.error.HTTPError as e:
        if e.code == 304 and cached:
            log.debug("304 Not Modified (cache hit): %s", url)
            return json.loads(cached["body"])
        raise

    data = json.loads(body)
    if etag or last_mod:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({"etag": etag, "last_modified": last_mod, "body": body}),
                              encoding="utf-8")
    return data


def get_text(url: str, headers: dict | None = None) -> str:
    """Polite GET returning decoded UTF-8 text with retry/backoff."""
    req_headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}
    if headers:
        req_headers.update(headers)
    _wait(url)
    req = urllib.request.Request(url, headers=req_headers)
    raw, _ = _open_with_retry(req)
    return raw.decode("utf-8", "ignore")


def post_json(url: str, payload: dict, headers: dict | None = None):
    """POST JSON, return parsed JSON response (with rate-limit retry/backoff)."""
    req_headers = {"User-Agent": USER_AGENT, "Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    _wait(url)
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers=req_headers, method="POST")
    raw, _ = _open_with_retry(req)
    return json.loads(raw.decode("utf-8"))
