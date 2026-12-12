"""Формирует sql/02_seed.sql из результатов компонента relqueue (заявки R-12xx)
и небольшой истории предыдущих публикаций R-11xx."""
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "component"))
from datetime import date  # noqa: E402
from relqueue.delivery import estimate  # noqa: E402
from relqueue.engine import build_queue, check_requests, load_config  # noqa: E402
from relqueue.loader import load_requests  # noqa: E402

cfg = load_config()
today = date(2026, 12, 7)
reqs = load_requests(ROOT / "component/data/sample_requests.csv")
res = check_requests(reqs, cfg, today)
queue = build_queue(reqs, res, cfg, today)
q = lambda s: "'" + s.replace("'", "''") + "'"
PID = {"docflow": 1, "archiplan": 2, "scandesk": 3}
EMP = {"Разработчик А.": 1, "Разработчик Б.": 2, "Разработчик В.": 3, "Разработчик Г.": 4}
out = ["-- Учебные обезличенные данные; заявки R-12xx получены запуском компонента relqueue",
       "INSERT INTO product (code, name, current_version, product_license) VALUES",
       "  ('docflow', 'ДокФлоу (система электронного документооборота)', '4.2.2', 'EULA-Enterprise'),",
       "  ('archiplan', 'АрхиПлан (проектирование зданий)', '2.8.4', 'EULA-Standard'),",
       "  ('scandesk', 'СканДеск (приём и оцифровка документов)', '1.9.0', 'EULA-Standard');",
       "INSERT INTO employee (full_name, role) VALUES",
       "  ('Разработчик А.', 'разработчик'), ('Разработчик Б.', 'разработчик'),",
       "  ('Разработчик В.', 'разработчик'), ('Разработчик Г.', 'разработчик'),",
       "  ('Релиз-менеджер Д.', 'релиз-менеджер'), ('Специалист ИБ Е.', 'специалист ИБ');",
       "INSERT INTO signing_key VALUES",
       "  ('K-2024-07', 5, 'revoked', '2024-07-01', '2026-07-01'),",
       "  ('K-2026-01', 5, 'active', '2026-01-10', '2028-01-10'),",
       "  ('K-2026-02', 6, 'active', '2026-02-01', '2028-02-01');",
       "INSERT INTO customer (inn, name) VALUES",
       "  ('7700000001', 'ООО «Заказчик-1»'), ('7700000002', 'ООО «Заказчик-2»'),",
       "  ('7700000003', 'ООО «Заказчик-3»'), ('7700000004', 'ООО «Заказчик-4»');",
       "INSERT INTO license (customer_id, product_id, kind, valid_from, support_until, seats) VALUES",
       "  (1, 1, 'EULA-Enterprise', '2025-07-01', '2027-06-30', 300),",
       "  (2, 1, 'EULA-Enterprise', '2025-09-01', '2027-08-31', 120),",
       "  (3, 2, 'EULA-Standard', '2024-11-01', '2026-10-31', 25),",
       "  (4, 2, 'EULA-Standard', '2025-04-01', '2027-03-31', 40),",
       "  (1, 3, 'EULA-Standard', '2025-04-01', '2027-03-31', 50);"]
hist = [("R-1101", 1, 1, "4.2.2", "release", "cdn", 1840, 1100, "2026-10-26", "2026-11-09"),
        ("R-1102", 2, 2, "2.8.4", "security", "cdn", 115, 800, "2026-11-12", "2026-11-16"),
        ("R-1103", 3, 3, "1.9.0", "release", "portal", 80, 280, "2026-11-16", "2026-11-23")]
out.append("INSERT INTO request (request_id, product_id, requested_by, depends_on, version, req_type, "
           "channel, size_mb, audience, tests_status, cvss, created, due, decision) VALUES")
vals = []
for h in hist:
    rid, p, e, ver, typ, ch, size, aud, cr, due = h
    vals.append(f"  ('{rid}', {p}, {e}, NULL, '{ver}', '{typ}', '{ch}', {size}, {aud}, 'passed', "
                f"{'7.5' if typ == 'security' else 'NULL'}, '{cr}', '{due}', 'ВЫПУСТИТЬ')")
dec = {r.req_id: r.decision.value for r in res}
for r in reqs:
    dep = q(r.depends_on) if r.depends_on else "NULL"
    emp = EMP.get(r.requester, 4)
    version = r.version
    vals.append(f"  ('{r.req_id}', {PID[r.product]}, {emp}, {dep}, '{version}', '{r.req_type}', "
                f"'{r.channel}', {r.size_mb}, {r.audience}, '{r.tests}', "
                f"{r.cvss if r.cvss is not None else 'NULL'}, '{r.created}', '{r.due}', {q(dec[r.req_id])})")
out.append(",\n".join(vals) + ";")
out.append("INSERT INTO artifact (request_id, key_id, file_name, sha256, size_mb) VALUES")
import hashlib  # noqa: E402
art = []
for h in hist:
    name = f"{ {1: 'docflow', 2: 'archiplan', 3: 'scandesk'}[h[1]] }-{h[3]}.bin"
    sha = hashlib.sha256(name.encode()).hexdigest()
    art.append(f"  ('{h[0]}', 'K-2026-01', '{name}', '{sha}', {h[6]})")
for r in reqs:
    name = f"{r.product}-{r.version}.bin"
    art.append(f"  ('{r.req_id}', {q(r.signer_key)}, '{name}', '{r.sha256}', {r.size_mb})")
out.append(",\n".join(art) + ";")
out.append("INSERT INTO check_finding (request_id, rule_code, severity, message) VALUES")
fnd = [f"  ('{r.req_id}', '{f.rule}', '{f.severity.value}', {q(f.message)})"
       for r in res for f in r.findings]
out.append(",\n".join(fnd) + ";")
out.append("INSERT INTO queue_entry (request_id, position, priority, planned_date, hold) VALUES")
out.append(",\n".join(f"  ('{x.req_id}', {x.position}, {x.priority}, '{x.planned}', {str(x.hold).lower()})"
                      for x in queue) + ";")
# История доставок: фактическое время (учебные данные) и оценка по модели при N=1
actual = [  # artifact_id, customer_id, channel, дата-время, фактическое время, с; статус
    (1, 1, "cdn", "2026-11-09 10:05", 176.0, "ok"), (1, 2, "cdn", "2026-11-09 10:40", 181.5, "ok"),
    (1, 1, "cdn", "2026-11-10 09:15", 168.2, "ok"), (1, 2, "cdn", "2026-11-10 14:30", 192.0, "ok"),
    (2, 3, "cdn", "2026-11-16 11:00", 14.1, "ok"), (2, 4, "cdn", "2026-11-16 11:20", 13.6, "ok"),
    (2, 3, "cdn", "2026-11-17 08:50", 15.0, "ok"),
    (3, 1, "portal", "2026-11-23 12:00", 58.4, "ok"), (3, 1, "portal", "2026-11-23 15:10", 64.9, "ok"),
    (3, 1, "portal", "2026-11-24 09:30", 61.0, "ok"),
    (3, 2, "portal", "2026-11-24 10:45", 17.0, "failed"),
    (1, 2, "cdn", "2026-11-11 16:05", 183.7, "hash_mismatch"),
]
size = {1: 1840, 2: 115, 3: 80}
ch = {"cdn": cfg["channels"]["cdn"], "portal": cfg["channels"]["portal"]}
out.append("INSERT INTO delivery (artifact_id, customer_id, channel, started_at, finished_at, status, est_seconds) VALUES")
dl = []
for a, c, chn, start, sec, st in actual:
    est = estimate(size[a], ch[chn], 1, cfg["delivery_model"])["total"]
    fin = (datetime.fromisoformat(start) + timedelta(seconds=sec)).isoformat(sep=" ", timespec="seconds")
    dl.append(f"  ({a}, {c}, '{chn}', '{start}', '{fin}', '{st}', {est:.1f})")
out.append(",\n".join(dl) + ";")
(ROOT / "sql/02_seed.sql").write_text("\n".join(out) + "\n", encoding="utf-8")
print("seed written:", len(out), "блоков")
