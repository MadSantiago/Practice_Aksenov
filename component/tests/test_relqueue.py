"""Автоматические тесты компонента relqueue."""
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from relqueue import semver
from relqueue.delivery import estimate, max_clients, tcp_stream_mbps
from relqueue.engine import build_queue, check_requests, load_config
from relqueue.integrity import sha256_file, verify_file
from relqueue.loader import load_requests, load_text
from relqueue.models import Decision, Request
from relqueue.scoring import planned_date

TODAY = date(2026, 12, 7)
DATA = Path(__file__).resolve().parents[1] / "data"
CONFIG = load_config()
GOOD_SHA = "a" * 64


def make(**kw) -> Request:
    base = Request(
        req_id="R-1", product="docflow", version="4.3.0", current_version="4.2.2",
        req_type="release", requester="Разработчик А.", created=date(2026, 12, 1),
        due=date(2026, 12, 20), channel="cdn", size_mb=500.0, audience=100, sha256=GOOD_SHA,
        signer_key="K-2026-01", tests="passed", license="EULA-Enterprise",
        sbom=["MIT", "Apache-2.0"], depends_on="", cvss=None, support_until=date(2027, 6, 30),
    )
    return replace(base, **kw)


def run_one(**kw):
    return check_requests([make(**kw)], CONFIG, TODAY)[0]


def rules_of(result):
    return {f.rule for f in result.findings}


@pytest.mark.parametrize("a,b,expected", [
    ("1.10.0", "1.9.0", 1),
    ("1.9.0", "1.10.0", -1),
    ("2.0.0-rc.1", "2.0.0", -1),
    ("2.0.0", "2.0.0", 0),
    ("1.0.0-alpha", "1.0.0-alpha.1", -1),
    ("1.0.0-alpha.2", "1.0.0-alpha.10", -1),
    ("1.0.0+build5", "1.0.0", 0),
])
def test_semver_compare(a, b, expected):
    assert semver.compare(a, b) == expected


def test_semver_rejects_incomplete_version():
    assert semver.parse("1.9") is None and semver.parse("01.2.3") is None


def test_correct_request_is_released():
    result = run_one()
    assert result.decision is Decision.RELEASE and result.risk_score == 0


def test_failed_tests_return_to_requester():
    result = run_one(tests="failed")
    assert result.decision is Decision.RETURN and rules_of(result) == {"R06"}


def test_unsigned_distribution_is_critical():
    result = run_one(signer_key="")
    assert result.decision is Decision.RETURN and rules_of(result) == {"R02"}


def test_revoked_key_is_rejected():
    result = run_one(signer_key="K-2024-07")
    assert result.decision is Decision.RETURN and "отозван" in result.findings[0].message


def test_bad_checksum_format_is_rejected():
    assert "R02" in rules_of(run_one(sha256="12345"))


def test_copyleft_component_blocks_release():
    result = run_one(sbom=["MIT", "AGPL-3.0-only"])
    assert result.decision is Decision.RETURN and rules_of(result) == {"R03"}


def test_missing_sbom_is_only_a_remark():
    assert run_one(sbom=[]).decision is Decision.RELEASE_WITH_NOTE


def test_downgrade_is_forbidden():
    result = run_one(version="4.2.1")
    assert result.decision is Decision.RETURN and rules_of(result) == {"R05"}


def test_hotfix_must_change_only_patch():
    result = run_one(req_type="hotfix", version="4.3.0")
    assert result.decision is Decision.RELEASE_WITH_NOTE and rules_of(result) == {"R05"}


def test_expired_support_blocks_update():
    result = run_one(req_type="update", support_until=date(2026, 11, 15))
    assert result.decision is Decision.RETURN and rules_of(result) == {"R04"}


def test_expired_support_security_goes_to_approval():
    result = run_one(req_type="security", version="4.2.3", support_until=date(2026, 10, 31))
    assert result.decision is Decision.TO_APPROVAL


def test_duplicate_detected_on_second_occurrence():
    first, second = make(req_id="R-1"), make(req_id="R-2")
    results = check_requests([first, second], CONFIG, TODAY)
    assert results[0].decision is Decision.RELEASE and rules_of(results[1]) == {"R07"}


def test_dependency_on_returned_request_gives_remark():
    bad = make(req_id="R-1", tests="failed", version="4.2.3", req_type="hotfix")
    dep = make(req_id="R-2", version="4.3.1", req_type="update", depends_on="R-1")
    results = check_requests([bad, dep], CONFIG, TODAY)
    assert results[1].decision is Decision.RELEASE_WITH_NOTE and rules_of(results[1]) == {"R08"}


def test_long_delivery_exceeds_window():
    result = run_one(req_type="update", channel="portal", size_mb=7400.0, audience=1500)
    assert result.decision is Decision.RELEASE_WITH_NOTE and rules_of(result) == {"R09"}


def test_critical_cvss_escalates_to_approval():
    result = run_one(req_type="security", version="4.2.3", cvss=9.4)
    assert result.decision is Decision.TO_APPROVAL and rules_of(result) == {"R10"}


def test_missing_columns_rejected():
    with pytest.raises(ValueError):
        load_text("req_id;product\nR-1;docflow\n")


def test_sample_register_decisions():
    requests = load_requests(DATA / "sample_requests.csv")
    results = check_requests(requests, CONFIG, TODAY)
    got = {r.req_id: r.decision.value for r in results}
    assert got["R-1201"] == "ВЫПУСТИТЬ" and got["R-1211"] == "НА СОГЛАСОВАНИЕ"
    assert sum(d == "ВЕРНУТЬ ЗАЯВИТЕЛЮ" for d in got.values()) == 7
    assert len(got) == 13


def test_queue_puts_security_first_and_plans_two_per_day():
    requests = load_requests(DATA / "sample_requests.csv")
    results = check_requests(requests, CONFIG, TODAY)
    queue = build_queue(requests, results, CONFIG, TODAY)
    assert [q.req_id for q in queue][:2] == ["R-1202", "R-1211"]
    assert queue[0].planned == queue[1].planned == TODAY and queue[2].planned == date(2026, 12, 8)


def test_planned_date_skips_weekend():
    assert planned_date(2, date(2026, 12, 11), 2) == date(2026, 12, 14)  # пятница -> понедельник


def test_delivery_estimate_matches_hand_calculation():
    est = estimate(1800, CONFIG["channels"]["cdn"], 1, CONFIG["delivery_model"])
    assert est["limit"] == "канал клиента" and est["total"] == pytest.approx(157.9, abs=0.5)
    assert tcp_stream_mbps(CONFIG["delivery_model"], 0.06, 0.001) == pytest.approx(7.45, abs=0.05)


def test_max_clients_is_consistent_with_estimate():
    ch, model = CONFIG["channels"]["cdn"], CONFIG["delivery_model"]
    n = max_clients(1800, ch, 4 * 3600, model)
    assert estimate(1800, ch, n, model)["total"] <= 4 * 3600 < estimate(1800, ch, n + 1, model)["total"]


def test_integrity_check_detects_tampering(tmp_path):
    src = DATA / "artifacts" / "docflow-4.3.0.bin"
    row = next(r for r in load_requests(DATA / "sample_requests.csv") if r.req_id == "R-1201")
    assert verify_file(src, row.sha256)
    copy = tmp_path / "docflow-4.3.0.bin"
    copy.write_bytes(src.read_bytes() + b"x")
    assert not verify_file(copy, row.sha256) and sha256_file(copy) != row.sha256
