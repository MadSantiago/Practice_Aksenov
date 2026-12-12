"""Формирование отчётов: таблица в консоли, JSON-отчёт и CSV-реестр очереди."""
from __future__ import annotations

import csv
import json
from pathlib import Path


def console_table(results: list) -> str:
    lines = ["Заявка   Риск Правила           Решение"]
    for r in results:
        rules = ",".join(sorted({f.rule for f in r.findings})) or "--"
        lines.append(f"{r.req_id:<8} {r.risk_score:<4} {rules:<16} {r.decision.value}")
    return "\n".join(lines)


def queue_table(requests: list, queue: list) -> str:
    by_id = {r.req_id: r for r in requests}
    lines = ["Поз  Заявка   Продукт    Версия  Тип       Приор.  Дата        Примечание"]
    for q in queue:
        r = by_id[q.req_id]
        note = "после согласования" if q.hold else ""
        lines.append(f"{q.position:<4} {q.req_id:<8} {r.product:<10} {r.version:<7} "
                     f"{r.req_type:<9} {q.priority:<7} {q.planned:%d.%m.%Y}  {note}")
    return "\n".join(lines)


def write_reports(out_dir: str | Path, requests: list, results: list, queue: list,
                  summary: dict) -> tuple:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    report = {
        "summary": summary,
        "requests": [
            {"req_id": r.req_id, "decision": r.decision.value, "risk": r.risk_score,
             "priority": r.priority, "est_delivery_s": r.est_delivery_s,
             "findings": [{"rule": f.rule, "severity": f.severity.value, "message": f.message}
                          for f in r.findings]}
            for r in results
        ],
    }
    json_path = out / "check_report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    by_id = {r.req_id: r for r in requests}
    res_by_id = {r.req_id: r for r in results}
    csv_path = out / "release_queue.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["position", "req_id", "product", "version", "type", "priority",
                         "planned_date", "hold", "est_delivery_h"])
        for q in queue:
            r, res = by_id[q.req_id], res_by_id[q.req_id]
            est = round(res.est_delivery_s / 3600, 2) if res.est_delivery_s else ""
            writer.writerow([q.position, q.req_id, r.product, r.version, r.req_type,
                             q.priority, q.planned.isoformat(), int(q.hold), est])
    return json_path, csv_path
