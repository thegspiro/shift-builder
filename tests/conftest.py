import http.server
import threading
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MONDAY = datetime(2026, 12, 7, 9, 0)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def app_url():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _QuietHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/index.html"
    server.shutdown()


@pytest.fixture
def app(page, app_url):
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    page.clock.set_fixed_time(MONDAY)
    page.goto(app_url)
    yield page
    assert not errors, f"Uncaught page errors: {errors}"
