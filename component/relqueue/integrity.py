"""Проверка целостности дистрибутива по контрольной сумме SHA-256."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def is_sha256(value: str) -> bool:
    return bool(_SHA256.match((value or "").strip().lower()))


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path: str | Path, expected: str) -> bool:
    """Сравнивает фактическую сумму файла с ожидаемой в постоянное по времени способом."""
    import hmac
    return hmac.compare_digest(sha256_file(path), (expected or "").strip().lower())
