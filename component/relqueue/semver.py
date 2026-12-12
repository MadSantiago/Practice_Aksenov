"""Разбор и сравнение версий по правилам семантического версионирования 2.0.0."""
from __future__ import annotations

import re

_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)


def parse(value: str):
    """Возвращает (major, minor, patch, pre) или None, если строка не версия."""
    match = _RE.match((value or "").strip())
    if not match:
        return None
    major, minor, patch = (int(match.group(i)) for i in (1, 2, 3))
    return major, minor, patch, match.group(4)


def _key(parsed):
    major, minor, patch, pre = parsed
    if pre is None:
        pre_key = (1,)  # релиз выше любой предварительной версии
    else:
        parts = tuple((0, int(p)) if p.isdigit() else (1, p) for p in pre.split("."))
        pre_key = (0, parts)
    return major, minor, patch, pre_key


def compare(a: str, b: str) -> int:
    """-1, 0 или 1; метаданные сборки (+build) в сравнении не участвуют."""
    ka, kb = _key(parse(a)), _key(parse(b))
    return (ka > kb) - (ka < kb)


def bump_kind(old: str, new: str) -> str | None:
    """Какая часть версии изменилась: major, minor, patch, pre; None, если версия не выросла."""
    po, pn = parse(old), parse(new)
    if po is None or pn is None or compare(new, old) <= 0:
        return None
    if pn[0] != po[0]:
        return "major"
    if pn[1] != po[1]:
        return "minor"
    if pn[2] != po[2]:
        return "patch"
    return "pre"
