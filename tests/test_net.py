"""Unit tests for src/net.py retry/backoff and Workday rate-limit spacing."""
from __future__ import annotations

import email.message
import io
import json
import unittest
import urllib.error
from unittest import mock

from src import net


def _http_error(code: int, url: str = "https://example.com/api", retry_after: str | None = None):
    hdrs = email.message.Message()
    if retry_after is not None:
        hdrs["Retry-After"] = retry_after
    return urllib.error.HTTPError(url, code, "err", hdrs, io.BytesIO(b""))


class _FakeResp:
    def __init__(self, body: dict):
        self._raw = json.dumps(body).encode("utf-8")
        self.headers = {}

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class NetRetryTests(unittest.TestCase):
    def setUp(self):
        net._last_request = 0.0
        net._last_host_request.clear()

    def test_retries_429_with_backoff_then_succeeds(self):
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(req.full_url)
            if len(calls) < 3:
                raise _http_error(429, req.full_url)
            return _FakeResp({"ok": True})

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                mock.patch("src.net.time.sleep") as mock_sleep, \
                mock.patch("src.net.random.uniform", return_value=0.5):
            data = net.post_json("https://example.com/api", {"a": 1})

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(calls), 3)
        sleeps = [c.args[0] for c in mock_sleep.call_args_list]
        self.assertIn(2.5, sleeps)
        self.assertIn(5.5, sleeps)

    def test_honors_retry_after_header(self):
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(1)
            if len(calls) == 1:
                raise _http_error(429, req.full_url, retry_after="4")
            return _FakeResp({"ok": True})

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                mock.patch("src.net.time.sleep") as mock_sleep:
            data = net.post_json("https://example.com/api", {"a": 1})

        self.assertEqual(data, {"ok": True})
        self.assertEqual(mock_sleep.call_args_list[-1].args[0], 4.0)

    def test_raises_after_max_retries(self):
        def fake_urlopen(req, timeout=None):
            raise _http_error(429, req.full_url)

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                mock.patch("src.net.time.sleep"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                net.post_json("https://example.com/api", {"a": 1})
        self.assertEqual(ctx.exception.code, 429)

    def test_workday_host_spacing_adds_jitter(self):
        host = "nvidia.wd5.myworkdayjobs.com"
        url = f"https://{host}/wday/cxs/nvidia/External/jobs"
        net._last_request = 100.0
        net._last_host_request[host] = 100.0
        with mock.patch("src.net.time.monotonic", return_value=100.2), \
                mock.patch("src.net.time.sleep") as mock_sleep, \
                mock.patch("src.net.random.uniform", return_value=0.7):
            net._wait(url)

        # target_gap = 2.0 + 0.7 = 2.7; elapsed host_gap = 0.2 -> sleeps ~2.5s
        self.assertTrue(any(abs(s.args[0] - 2.5) < 0.01 for s in mock_sleep.call_args_list))


if __name__ == "__main__":
    unittest.main()
