"""Модуль принятия решений: проверка реестра, расчёт риска и построение очереди."""
from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

from .models import CheckResult, Decision, QueueItem, Request, Severity
from .rules import DEPENDENCY_RULE, RULES, Context
from .scoring import planned_date, priority_score

DEFAULT_CONFIG = Path(__file__).with_name("config.json")
APPROVAL_RULES = {"R04", "R10"}


def load_config(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or DEFAULT_CONFIG).read_text(encoding="utf-8"))


def decide(result: CheckResult) -> Decision:
    severities = {f.severity for f in result.findings}
    rules = {f.rule for f in result.findings}
    if Severity.CRITICAL in severities:
        return Decision.RETURN
    if rules & APPROVAL_RULES:
        return Decision.TO_APPROVAL
    if Severity.WARNING in severities:
        return Decision.RELEASE_WITH_NOTE
    return Decision.RELEASE


def _finish(result: CheckResult, weights: dict) -> None:
    result.risk_score = sum(weights.get(r, 1) for r in {f.rule for f in result.findings})
    result.decision = decide(result)


def check_requests(requests: list, config: dict | None = None,
                   today: date | None = None) -> list:
    config = config or load_config()
    ctx = Context(config=config, today=today or date.today(),
                  all_ids={r.req_id for r in requests})
    weights = config["rule_weights"]
    results = []
    for req in requests:                       # проход 1: правила, не зависящие от решений
        result = CheckResult(req_id=req.req_id)
        for rule in RULES:
            result.findings.extend(rule(req, ctx))
        _finish(result, weights)
        results.append(result)
    ctx.returned_ids = {r.req_id for r in results if r.decision is Decision.RETURN}
    for req, result in zip(requests, results):  # проход 2: зависимости и приоритет
        result.findings.extend(DEPENDENCY_RULE(req, ctx))
        _finish(result, weights)
        result.priority = priority_score(req, ctx.today, config)
        result.est_delivery_s = ctx.estimates.get(req.req_id)
    return results


def build_queue(requests: list, results: list, config: dict | None = None,
                today: date | None = None) -> list:
    config = config or load_config()
    today = today or date.today()
    by_id = {r.req_id: r for r in requests}
    ready = [r for r in results if r.decision is not Decision.RETURN]
    far = date.max
    ready.sort(key=lambda r: (-r.priority, by_id[r.req_id].due or far, r.req_id))
    cap = config["daily_capacity"]
    return [QueueItem(pos, r.req_id, r.priority, planned_date(pos - 1, today, cap),
                      r.decision is Decision.TO_APPROVAL)
            for pos, r in enumerate(ready, start=1)]


def summarize(requests: list, results: list, queue: list) -> dict:
    by_id = {r.req_id: r for r in requests}
    decisions = Counter(r.decision.value for r in results)
    rules = Counter(f.rule for r in results for f in r.findings)
    queued_mb = sum(by_id[q.req_id].size_mb or 0 for q in queue)
    return {
        "requests_total": len(results),
        "decisions": dict(decisions),
        "findings_by_rule": dict(sorted(rules.items())),
        "queued": len(queue),
        "queued_size_mb": round(queued_mb, 1),
        "average_risk": round(sum(r.risk_score for r in results) / len(results), 2) if results else 0,
    }
