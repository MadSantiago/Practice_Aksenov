"""Генерация учебного реестра заявок и демонстрационных артефактов.

Контрольные суммы считаются по содержимому файлов data/artifacts/<продукт>-<версия>.bin,
поэтому команда `relqueue verify` даёт на них OK, а на изменённой копии — FAIL.
"""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "component" / "data"
ART = ROOT / "artifacts"
ART.mkdir(parents=True, exist_ok=True)

COLS = ["req_id", "product", "version", "current_version", "type", "requester", "created", "due",
        "channel", "size_mb", "audience", "sha256", "signer_key", "tests", "license", "sbom",
        "depends_on", "cvss", "support_until"]
S = "MIT|Apache-2.0|BSD-3-Clause"
# req_id, product, version, current, type, requester, created, due, channel, size, audience,
# key, tests, license, sbom, depends, cvss, support_until
ROWS = [
    ("R-1201", "docflow", "4.3.0", "4.2.2", "release", "Разработчик А.", "2026-11-27", "2026-12-14", "cdn", 1850, 1200, "K-2026-01", "passed", "EULA-Enterprise", S, "", "", "2027-06-30"),
    ("R-1202", "archiplan", "2.8.5", "2.8.4", "security", "Разработчик Б.", "2026-12-03", "2026-12-08", "cdn", 120, 900, "K-2026-01", "passed", "EULA-Standard", "MIT|Zlib", "", "8.1", "2026-12-31"),
    ("R-1203", "scandesk", "1.9.1", "1.9.0", "hotfix", "Разработчик В.", "2026-12-04", "2026-12-11", "portal", 85, 300, "K-2026-02", "passed", "EULA-Standard", "MIT|Zlib", "", "", "2027-03-31"),
    ("R-1204", "docflow", "4.2.3", "4.2.2", "hotfix", "Разработчик А.", "2026-12-01", "2026-12-09", "cdn", 1840, 600, "K-2026-01", "failed", "EULA-Enterprise", S, "", "", "2027-06-30"),
    ("R-1205", "archiplan", "3.0.0", "2.8.4", "release", "Разработчик Б.", "2026-11-30", "2026-12-18", "cdn", 2400, 700, "K-2024-07", "passed", "EULA-Standard", "MIT|Zlib", "", "", "2027-03-31"),
    ("R-1206", "scandesk", "1.10.0", "1.9.0", "update", "Разработчик В.", "2026-12-02", "2026-12-15", "portal", 210, 300, "K-2026-02", "passed", "EULA-Standard", "MIT|AGPL-3.0-only|Zlib", "", "", "2027-03-31"),
    ("R-1207", "docflow", "4.2.1", "4.2.2", "update", "Разработчик А.", "2026-12-03", "2026-12-10", "cdn", 1830, 500, "K-2026-01", "passed", "EULA-Enterprise", S, "", "", "2027-06-30"),
    ("R-1208", "archiplan", "2.9.0", "2.8.4", "update", "Разработчик Б.", "2026-12-01", "2026-12-12", "cdn", 2300, 400, "K-2026-02", "passed", "EULA-Standard", "MIT|Zlib", "", "", "2026-11-15"),
    ("R-1209", "docflow", "4.3.0", "4.2.2", "release", "Разработчик Г.", "2026-12-05", "2026-12-14", "cdn", 1850, 1200, "K-2026-01", "passed", "EULA-Enterprise", S, "", "", "2027-06-30"),
    ("R-1210", "docflow", "4.3.1", "4.2.2", "update", "Разработчик А.", "2026-12-04", "2026-12-16", "cdn", 640, 400, "K-2026-01", "passed", "EULA-Enterprise", S, "R-1204", "", "2027-06-30"),
    ("R-1211", "archiplan", "2.8.6", "2.8.4", "security", "Разработчик Б.", "2026-12-05", "2026-12-08", "cdn", 118, 500, "K-2026-02", "passed", "EULA-Standard", "MIT|Zlib", "", "9.4", "2026-10-31"),
    ("R-1212", "archiplan", "2.10.0", "2.8.4", "update", "Разработчик Б.", "2026-12-02", "2026-12-20", "portal", 7400, 1500, "K-2026-02", "passed", "EULA-Standard", "MIT|Zlib", "", "", "2027-03-31"),
    ("R-1213", "scandesk", "1.9", "1.9.0", "hotfix", "", "2026-12-06", "2026-12-12", "portal", 84, 200, "K-2026-02", "passed", "EULA-Standard", "MIT|Zlib", "", "", "2027-03-31"),
]

with open(ROOT / "sample_requests.csv", "w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, delimiter=";")
    writer.writerow(COLS)
    for row in ROWS:
        (rid, prod, ver, cur, typ, who, cr, due, ch, size, aud, key, tests, lic, sbom, dep, cvss, sup) = row
        name = ART / f"{prod}-{ver}.bin"
        if not name.exists():
            name.write_bytes(f"{prod} {ver} учебный артефакт\n".encode("utf-8"))
        sha = hashlib.sha256(name.read_bytes()).hexdigest()
        writer.writerow([rid, prod, ver, cur, typ, who, cr, due, ch, size, aud, sha, key, tests, lic, sbom, dep, cvss, sup])
print("Записано заявок:", len(ROWS))
