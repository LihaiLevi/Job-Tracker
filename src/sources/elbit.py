"""Elbit Systems Israel public career feed (`https://elbitsystemscareer.com/cron/jobs.json`).

This endpoint is a static public JSON feed served with ETag/Last-Modified headers
by Elbit Systems' Next.js careers portal (no anti-bot challenge, no scraping needed).
"""
from __future__ import annotations

import html

from .. import net
from ..models import Job
from ..normalize import clean_html, normalize_location

API = "https://elbitsystemscareer.com/cron/jobs.json"
JOB_URL = "https://elbitsystemscareer.com/jobs/?jobId={job_id}"

AREA_MAP = {
    "north": "North, Israel",
    "haifa": "Haifa, Israel",
    "sharon": "Sharon, Center, Israel",
    "center": "Center, Israel",
    "shfela": "Shfela, Center, Israel",
    "jerusalem area": "Jerusalem, Israel",
    "south": "South, Israel",
}


def _build_location(item: dict) -> str:
    area_raw = (item.get("area") or "").strip()
    if area_raw.lower() == "relocation":
        return "Relocation"
    loc = AREA_MAP.get(area_raw.lower())
    if not loc:
        addr = (item.get("locationAddress") or "").strip()
        loc = f"{addr}, Israel" if addr else "Israel"
    return normalize_location(loc)


def _clean_field(raw: str | None) -> str:
    if not raw:
        return ""
    return clean_html(html.unescape(raw))


def fetch(entry: dict) -> list[Job]:
    url = entry.get("url") or API
    data = net.get_json(url)
    if not isinstance(data, list):
        return []
    company = entry.get("name", "Elbit Systems")
    jobs: list[Job] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        status = item.get("status")
        if status is not None and status != 1:
            continue
        job_id = item.get("jobId")
        title = (item.get("jobTitle") or "").strip()
        if not job_id or not title:
            continue
        parts = [
            _clean_field(item.get("description")),
            _clean_field(item.get("requirements")),
            _clean_field(item.get("skills")),
        ]
        description = "\n".join(p for p in parts if p)
        jobs.append(Job(
            id=f"elbit:jobs:{job_id}",
            source="elbit",
            company=company,
            title=title,
            location=_build_location(item),
            url=JOB_URL.format(job_id=job_id),
            description=description,
            posted_at=item.get("updateDate") or item.get("openDate"),
        ))
    return jobs
