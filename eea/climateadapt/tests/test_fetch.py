import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from eea.climateadapt.fetch import clear_cache, fetch_json


class _Handler(BaseHTTPRequestHandler):
    """One handler class, reconfigured per test through class attributes."""

    behaviour = "ok"
    calls = 0

    def do_GET(self):  # noqa: N802
        _Handler.calls += 1
        if _Handler.behaviour == "slow":
            time.sleep(5)
        elif _Handler.behaviour == "boom":
            self.send_error(500)
            return
        body = b'{"results": [{"Id": 1}]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """Silence the test server."""


class TestFetch(unittest.TestCase):
    def setUp(self):
        _Handler.behaviour = "ok"
        _Handler.calls = 0
        clear_cache()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.port}/sql"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        clear_cache()

    def test_parses_json(self):
        self.assertEqual(fetch_json(self.url), {"results": [{"Id": 1}]})

    def test_timeout_bounds_a_hanging_upstream(self):
        """The bug that took the site down: no timeout, parked worker threads."""

        _Handler.behaviour = "slow"
        started = time.time()
        self.assertIsNone(fetch_json(self.url, timeout=1, stale_ttl=0))
        self.assertLess(time.time() - started, 3)

    def test_repeated_calls_hit_the_upstream_once(self):
        """@missionsignatoryprofile fetches 17 reports per page view."""

        for _ in range(17):
            fetch_json(self.url)
        self.assertEqual(_Handler.calls, 1)

    def test_cache_ttl_zero_always_revalidates(self):
        for _ in range(3):
            fetch_json(self.url, cache_ttl=0)
        self.assertEqual(_Handler.calls, 3)

    def test_stale_body_is_served_when_upstream_breaks(self):
        fetch_json(self.url)
        _Handler.behaviour = "boom"
        self.assertEqual(fetch_json(self.url), {"results": [{"Id": 1}]})

    def test_no_cache_and_broken_upstream_returns_none(self):
        _Handler.behaviour = "boom"
        self.assertIsNone(fetch_json(self.url, stale_ttl=0))
