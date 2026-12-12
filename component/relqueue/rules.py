"""Правила проверки заявок на выпуск и обновление.

Каждое правило принимает заявку и контекст проверки и возвращает список замечаний.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from . import semver
from .delivery import estimate
from .integrity import is_sha256
from .models import Finding, Request, Severity


@dataclass
class Context:
    config: dict
    today: date
    seen_keys: set = field(default_factory=set)
    all_ids: set = field(default_factory=set)
    returned_ids: set = field(default_factory=set)
    estimates: dict = field(default_factory=dict)


Rule = Callable[[Request, Context], list]


def r01_required_fields(req: Request, ctx: Context) -> list:
    cfg = ctx.config
    missing = []
    if not req.product:
        missing.append("продукт")
    if semver.parse(req.version) is None:
        missing.append("версия в формате MAJOR.MINOR.PATCH")
    if semver.parse(req.current_version) is None:
        missing.append("опубликованная версия")
    if req.req_type not in cfg["request_types"]:
        missing.append("тип заявки")
    if not req.requester:
        missing.append("заявитель")
    if req.channel not in cfg["channels"]:
        missing.append("канал публикации")
    if req.size_mb is None or req.size_mb <= 0:
        missing.append("размер дистрибутива")
    if req.created is None:
        missing.append("дата создания")
    if not missing:
        return []
    return [Finding("R01", Severity.CRITICAL, "Не заполнены или неверны поля: " + ", ".join(missing))]


def r02_integrity_and_signature(req: Request, ctx: Context) -> list:
    cfg, out = ctx.config, []
    if not is_sha256(req.sha256):
        out.append(Finding("R02", Severity.CRITICAL,
                           "Контрольная сумма SHA-256 отсутствует или имеет неверный формат"))
    if not req.signer_key:
        out.append(Finding("R02", Severity.CRITICAL, "Дистрибутив не подписан"))
    elif req.signer_key in cfg["revoked_keys"]:
        out.append(Finding("R02", Severity.CRITICAL, f"Ключ подписи {req.signer_key} отозван"))
    elif req.signer_key not in cfg["trusted_keys"]:
        out.append(Finding("R02", Severity.CRITICAL,
                           f"Ключ подписи {req.signer_key} не входит в список доверенных"))
    return out


def r03_licenses(req: Request, ctx: Context) -> list:
    cfg, out = ctx.config, []
    bad = [lic for lic in req.sbom if lic in cfg["forbidden_sbom_licenses"]]
    if bad:
        out.append(Finding("R03", Severity.CRITICAL,
                           "Лицензия компонента несовместима с распространением: " + ", ".join(bad)))
    if req.license not in cfg["allowed_product_licenses"]:
        out.append(Finding("R03", Severity.CRITICAL,
                           f"Лицензия продукта «{req.license or '--'}» не входит в перечень разрешённых"))
    if not req.sbom:
        out.append(Finding("R03", Severity.WARNING, "Состав компонентов (SBOM) не приложен"))
    return out


def r04_support_entitlement(req: Request, ctx: Context) -> list:
    if req.support_until is None:
        return [Finding("R04", Severity.WARNING, "Нет данных о сроке действия поддержки у получателей")]
    if req.support_until >= ctx.today:
        return []
    when = f"{req.support_until:%d.%m.%Y}"
    if req.req_type in ("release", "update"):
        return [Finding("R04", Severity.CRITICAL,
                        f"Поддержка у получателей истекла {when}: право на обновление отсутствует")]
    return [Finding("R04", Severity.WARNING,
                    f"Поддержка у получателей истекла {when}: исправление уязвимости "
                    "поставляется по решению ответственного")]


def r05_version(req: Request, ctx: Context) -> list:
    if semver.parse(req.version) is None or semver.parse(req.current_version) is None:
        return []
    if semver.compare(req.version, req.current_version) <= 0:
        return [Finding("R05", Severity.CRITICAL,
                        f"Версия {req.version} не выше опубликованной {req.current_version}: "
                        "понижение и повтор версии запрещены")]
    kind = semver.bump_kind(req.current_version, req.version)
    if req.req_type in ("hotfix", "security") and kind != "patch":
        return [Finding("R05", Severity.WARNING,
                        f"Для {req.req_type} ожидается изменение только PATCH, изменено: {kind}")]
    if req.req_type == "release" and kind == "patch":
        return [Finding("R05", Severity.WARNING, "Для release ожидается изменение MAJOR или MINOR")]
    return []


def r06_tests(req: Request, ctx: Context) -> list:
    if req.tests == "passed":
        return []
    state = req.tests or "нет данных"
    return [Finding("R06", Severity.CRITICAL, f"Тесты сборки не пройдены (статус: {state})")]


def r07_duplicate(req: Request, ctx: Context) -> list:
    key = (req.product, req.version, req.channel)
    if key in ctx.seen_keys:
        return [Finding("R07", Severity.CRITICAL,
                        "Повторная заявка на ту же версию и канал (дубликат)")]
    ctx.seen_keys.add(key)
    return []


def r08_dependency(req: Request, ctx: Context) -> list:
    dep = req.depends_on
    if not dep:
        return []
    if dep not in ctx.all_ids:
        return [Finding("R08", Severity.WARNING, f"Зависимость {dep} не найдена в реестре")]
    if dep in ctx.returned_ids:
        return [Finding("R08", Severity.WARNING,
                        f"Зависимость {dep} возвращена заявителю: выпуск возможен только после неё")]
    return []


def r09_delivery_window(req: Request, ctx: Context) -> list:
    cfg = ctx.config
    if req.channel not in cfg["channels"] or not req.size_mb or req.size_mb <= 0:
        return []
    est = estimate(req.size_mb, cfg["channels"][req.channel], req.audience, cfg["delivery_model"])
    ctx.estimates[req.req_id] = est["total"]
    window_h = cfg["delivery_window_hours"].get(req.req_type)
    if window_h is not None and est["total"] > window_h * 3600:
        return [Finding("R09", Severity.WARNING,
                        f"Оценка доставки {est['total'] / 3600:.1f} ч при {req.audience} одновременных "
                        f"загрузках превышает окно {window_h} ч (ограничение: {est['limit']})")]
    return []


def r10_critical_vulnerability(req: Request, ctx: Context) -> list:
    if req.cvss is not None and req.cvss >= ctx.config["cvss_escalation"]:
        return [Finding("R10", Severity.INFO,
                        f"Критическая уязвимость (CVSS {req.cvss}): аварийный выпуск "
                        "требует подтверждения службы информационной безопасности")]
    return []


# R08 выполняется отдельным проходом: ему нужны решения по всем заявкам реестра.
RULES: list = [
    r01_required_fields, r02_integrity_and_signature, r03_licenses, r04_support_entitlement,
    r05_version, r06_tests, r07_duplicate, r09_delivery_window, r10_critical_vulnerability,
]
DEPENDENCY_RULE = r08_dependency
