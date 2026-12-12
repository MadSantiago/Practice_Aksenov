"""Приоритет заявки и планирование очереди выпуска."""
from __future__ import annotations

from datetime import date, timedelta


def priority_score(req, today: date, cfg: dict) -> float:
    """Оценка приоритета: тип + уязвимость + старение + близость срока."""
    p = cfg["priority"]
    score = p["type_weight"].get(req.req_type, 0)
    if req.cvss is not None:
        score += p["cvss_factor"] * req.cvss
    if req.created is not None:
        waited = max((today - req.created).days, 0)
        score += min(p["aging_cap"], p["aging_per_day"] * waited)
    if req.due is not None and (req.due - today).days <= p["sla_days"]:
        score += p["sla_bonus"]
    return round(score, 2)


def next_workday(day: date) -> date:
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def planned_date(position: int, today: date, capacity: int) -> date:
    """Плановая дата выпуска: `capacity` выпусков в рабочий день, нумерация с нуля."""
    day = next_workday(today)
    for _ in range(position // capacity):
        day = next_workday(day + timedelta(days=1))
    return day
