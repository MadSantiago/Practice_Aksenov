"""Модели данных компонента relqueue."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Decision(str, Enum):
    RELEASE = "ВЫПУСТИТЬ"
    RELEASE_WITH_NOTE = "ВЫПУСТИТЬ С ЗАМЕЧАНИЕМ"
    TO_APPROVAL = "НА СОГЛАСОВАНИЕ"
    RETURN = "ВЕРНУТЬ ЗАЯВИТЕЛЮ"


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Severity
    message: str


@dataclass
class Request:
    """Заявка на выпуск или обновление программного продукта."""
    req_id: str
    product: str
    version: str
    current_version: str
    req_type: str
    requester: str
    created: date | None
    due: date | None
    channel: str
    size_mb: float | None
    audience: int
    sha256: str
    signer_key: str
    tests: str
    license: str
    sbom: list[str] = field(default_factory=list)
    depends_on: str = ""
    cvss: float | None = None
    support_until: date | None = None


@dataclass
class CheckResult:
    req_id: str
    findings: list[Finding] = field(default_factory=list)
    risk_score: int = 0
    decision: Decision = Decision.RELEASE
    priority: float = 0.0
    est_delivery_s: float | None = None


@dataclass
class QueueItem:
    position: int
    req_id: str
    priority: float
    planned: date
    hold: bool
