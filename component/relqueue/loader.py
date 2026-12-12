"""Загрузка реестра заявок из CSV (разделитель «;», кодировка UTF-8)."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from .models import Request

COLUMNS = [
    "req_id", "product", "version", "current_version", "type", "requester", "created", "due",
    "channel", "size_mb", "audience", "sha256", "signer_key", "tests", "license", "sbom",
    "depends_on", "cvss", "support_until",
]


def _date(value: str) -> date | None:
    try:
        return date.fromisoformat((value or "").strip())
    except ValueError:
        return None


def _float(value: str) -> float | None:
    try:
        return float((value or "").strip().replace(",", "."))
    except ValueError:
        return None


def parse_rows(rows) -> list:
    requests = []
    for row in rows:
        s = {k: (v or "").strip() for k, v in row.items()}
        requests.append(Request(
            req_id=s["req_id"], product=s["product"], version=s["version"],
            current_version=s["current_version"], req_type=s["type"], requester=s["requester"],
            created=_date(s["created"]), due=_date(s["due"]), channel=s["channel"],
            size_mb=_float(s["size_mb"]), audience=int(_float(s["audience"]) or 0),
            sha256=s["sha256"].lower(), signer_key=s["signer_key"], tests=s["tests"],
            license=s["license"], sbom=[x for x in s["sbom"].split("|") if x],
            depends_on=s["depends_on"], cvss=_float(s["cvss"]),
            support_until=_date(s["support_until"]),
        ))
    return requests


def load_text(text: str) -> list:
    reader = csv.DictReader(text.splitlines(), delimiter=";")
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError("Нет обязательных столбцов: " + ", ".join(missing))
    return parse_rows(reader)


def load_requests(path: str | Path) -> list:
    return load_text(Path(path).read_text(encoding="utf-8-sig"))
