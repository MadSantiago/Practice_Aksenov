"""HTTP-сервис проверки заявок без хранения состояния.

POST /check  — тело запроса: CSV-реестр (UTF-8), параметр ?today=ГГГГ-ММ-ДД;
GET  /health — состояние экземпляра (для балансировщика и Docker healthcheck).
"""
from __future__ import annotations

import json
import os
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .engine import build_queue, check_requests, load_config, summarize
from .loader import load_text

MAX_BODY = 5 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "relqueue/0.1"

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if urlparse(self.path).path == "/health":
            self._send(200, {"status": "ok", "instance": os.environ.get("RELQUEUE_INSTANCE", "local")})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if url.path != "/check":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > MAX_BODY:
            return self._send(400, {"error": "пустое или слишком большое тело запроса"})
        try:
            raw = parse_qs(url.query).get("today", [date.today().isoformat()])[0]
            today = date.fromisoformat(raw)
            requests = load_text(self.rfile.read(length).decode("utf-8-sig"))
            config = load_config()
            results = check_requests(requests, config, today)
            queue = build_queue(requests, results, config, today)
        except (ValueError, KeyError) as exc:
            return self._send(400, {"error": str(exc)})
        self._send(200, {
            "summary": summarize(requests, results, queue),
            "requests": [{"req_id": r.req_id, "decision": r.decision.value, "risk": r.risk_score,
                          "rules": sorted({f.rule for f in r.findings})} for r in results],
            "queue": [{"position": q.position, "req_id": q.req_id,
                       "planned": q.planned.isoformat(), "hold": q.hold} for q in queue],
        })

    def log_message(self, fmt: str, *args) -> None:  # тише в консоли
        pass


def serve(host: str = "0.0.0.0", port: int = 8081) -> None:
    ThreadingHTTPServer((host, port), Handler).serve_forever()
