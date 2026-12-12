"""Offline unit tests for src/sources/elbit.py and Hebrew+English title scoring."""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

import yaml

from src.models import Job
from src.scoring import Scorer
from src.sources import elbit

PROFILE_PATH = Path(__file__).resolve().parent.parent / "config" / "profile.yaml"

FIXTURE_JOBS = [
    {
        "jobId": 21262,
        "jobTitle": "Embedded Software Engineer",
        "openDate": "2026-12-10T09:00:00",
        "updateDate": "2026-12-11T10:00:00",
        "area": "North",
        "status": 1,
        "description": "&lt;div&gt;3+ years experience in C++ and RTOS (VxWorks / FreeRTOS)&lt;/div&gt;",
        "requirements": "&lt;p&gt;ARM, SPI, I2C, UART&lt;/p&gt;",
        "skills": "",
    },
    {
        "jobId": 19703,
        "jobTitle": "מהנדס/ת תוכנה RT Embedded",
        "openDate": "2026-12-09T09:00:00",
        "updateDate": "2026-12-11T10:00:00",
        "area": "Jerusalem Area",
        "status": 1,
        "description": "&lt;div&gt;4 שנות ניסיון ב-C/C++, BSP ו-Real Time&lt;/div&gt;",
        "requirements": "",
        "skills": "",
    },
    {
        "jobId": 99999,
        "jobTitle": "Closed Position",
        "area": "Center",
        "status": 0,
        "description": "Should be skipped",
    },
]


class ElbitFetcherTests(unittest.TestCase):
    def test_parses_active_jobs_and_maps_locations(self):
        with mock.patch("src.sources.elbit.net.get_json", return_value=FIXTURE_JOBS):
            jobs = elbit.fetch({"name": "Elbit Systems", "ats": "elbit"})

        self.assertEqual(len(jobs), 2)
        j0, j1 = jobs
        self.assertEqual(j0.id, "elbit:jobs:21262")
        self.assertEqual(j0.source, "elbit")
        self.assertEqual(j0.company, "Elbit Systems")
        self.assertEqual(j0.location, "North, Israel")
        self.assertEqual(j0.url, "https://elbitsystemscareer.com/jobs/?jobId=21262")
        self.assertIn("VxWorks", j0.description)
        self.assertNotIn("&lt;", j0.description)
        self.assertEqual(j1.location, "Jerusalem, Israel")

    def test_hebrew_english_embedded_titles_match(self):
        profile = yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8"))
        scorer = Scorer(profile)
        for title in (
            "מהנדס/ת תוכנה RT Embedded",
            "מפתח/ת תשתיות Embedded Hard RT",
        ):
            job = Job(
                id="elbit:jobs:1",
                source="elbit",
                company="Elbit Systems",
                title=title,
                location="North, Israel",
                url="https://elbitsystemscareer.com/jobs/?jobId=1",
                description="4+ years experience in C++, RTOS, BSP, real-time systems.",
            )
            res = scorer.score(job)
            self.assertEqual(res.status, "match", f"{title} -> {res}")
            self.assertGreaterEqual(res.score, 50)


if __name__ == "__main__":
    unittest.main()
