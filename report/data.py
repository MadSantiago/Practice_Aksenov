"""Данные для отчёта: числа берутся из сохранённых результатов запусков, а не вводятся вручную."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
NB = "\u00a0"


def ru(x, nd=1):
    """Число в русском формате: пробел-разделитель тысяч и запятая."""
    s = f"{x:,.{nd}f}".replace(",", NB).replace(".", ",")
    return s


def ev(name):
    return (EV / name).read_text(encoding="utf-8").rstrip("\n")


def home(s):
    return s.replace("/home/claude/proj", "~/practice").replace("/tmp/out_final", "out")


CALC = json.loads((ROOT / "calc/delivery_result.json").read_text(encoding="utf-8"))
SC = {r["tag"]: r for r in CALC["scenarios"]}
LIM = {r["tag"]: r for r in CALC["limits"]}
CHECK = json.loads((ROOT / "evidence/http_check.json").read_text(encoding="utf-8"))
GIT_LOG = subprocess.run(["git", "log", "--reverse", "--format=%h %s"], cwd=ROOT, capture_output=True,
                         text=True).stdout.strip().split("\n")
FIRST_COMMIT = GIT_LOG[1].split()[0]


def src(path):
    return (ROOT / path).read_text(encoding="utf-8")


SOURCES = {
 "okved": "ОК 029-2014 (КДЕС Ред. 2). Общероссийский классификатор видов экономической деятельности (утв. приказом Росстандарта от 31.01.2014 № 14-ст) (в действующей редакции). – Текст: электронный // КонсультантПлюс. – URL: https://www.consultant.ru/document/cons_doc_LAW_163320/ (дата обращения: [[12.12.2026]]).",
 "okpd": "ОК 034-2014 (КПЕС 2008). Общероссийский классификатор продукции по видам экономической деятельности (ОКПД 2). Группировки 58.29.3 и 58.29.5. – Текст: электронный // ppt.ru. – URL: https://ppt.ru/classifier/okpd/58-29-3 (дата обращения: 12.12.2026).",
 "gk": "Гражданский кодекс Российской Федерации (часть четвёртая) от 18.12.2006 № 230-ФЗ (в действующей редакции). Статьи 1261, 1270, 1280, 1286, 1286.1. – Текст: электронный // КонсультантПлюс. – URL: https://www.consultant.ru/document/cons_doc_LAW_64629/ (дата обращения: [[12.12.2026]]).",
 "f149": "Федеральный закон от 27.07.2006 № 149-ФЗ «Об информации, информационных технологиях и о защите информации» (в действующей редакции). – Текст: электронный // КонсультантПлюс. – URL: https://www.consultant.ru/document/cons_doc_LAW_61798/ (дата обращения: [[12.12.2026]]).",
 "f152": "Федеральный закон от 27.07.2006 № 152-ФЗ «О персональных данных» (в действующей редакции). – Текст: электронный // КонсультантПлюс. – URL: https://www.consultant.ru/document/cons_doc_LAW_61801/ (дата обращения: [[12.12.2026]]).",
 "f63": "Федеральный закон от 06.04.2011 № 63-ФЗ «Об электронной подписи» (в действующей редакции). – Текст: электронный // КонсультантПлюс. – URL: https://www.consultant.ru/document/cons_doc_LAW_112701/ (дата обращения: [[12.12.2026]]).",
 "gost": "ГОСТ Р 56939-2024. Защита информации. Разработка безопасного программного обеспечения. Общие требования (утв. приказом Росстандарта от 24.10.2024 № 1504-ст, введён в действие с 20.12.2024 взамен ГОСТ Р 56939-2016). – Текст: электронный // Меганорм. – URL: https://meganorm.ru/Index/83/83777.htm (дата обращения: 12.12.2026).",
 "iso27001": "ISO/IEC 27001:2022. Information security, cybersecurity and privacy protection – Information security management systems – Requirements. – Geneva: ISO, 2022. – URL: https://www.iso.org/standard/27001 (дата обращения: [[12.12.2026]]).",
 "iso12207": "ISO/IEC/IEEE 12207:2017. Systems and software engineering – Software life cycle processes. – Geneva: ISO, 2017. – URL: https://www.iso.org/standard/63712.html (дата обращения: [[12.12.2026]]).",
 "nist": "NIST SP 800-218. Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities. – Gaithersburg: NIST, 2022. – URL: https://csrc.nist.gov/pubs/sp/800/218/final (дата обращения: [[12.12.2026]]).",
 "slsa": "SLSA: Supply-chain Levels for Software Artifacts. Specification / OpenSSF. – URL: https://slsa.dev/spec/ (дата обращения: [[12.12.2026]]).",
 "tuf": "The Update Framework (TUF) Specification. – URL: https://theupdateframework.github.io/specification/latest/ (дата обращения: [[12.12.2026]]).",
 "cisa": "CISA. Alert AA20-352A: Advanced Persistent Threat Compromise of Government Agencies, Critical Infrastructure, and Private Sector Organizations. – 17.12.2020. – URL: https://www.cisa.gov/news-events/cybersecurity-advisories/aa20-352a (дата обращения: [[12.12.2026]]).",
 "semver": "Семантическое версионирование 2.0.0. – URL: https://semver.org/lang/ru/ (дата обращения: [[12.12.2026]]).",
 "spdx": "ISO/IEC 5962:2021. Information technology – SPDX® Specification V2.2.1. – Geneva: ISO, 2021. – URL: https://spdx.dev/ (дата обращения: [[12.12.2026]]).",
 "cvss": "Common Vulnerability Scoring System v3.1: Specification Document / FIRST. – URL: https://www.first.org/cvss/v3-1/specification-document (дата обращения: [[12.12.2026]]).",
 "bpmn": "Object Management Group. Business Process Model and Notation (BPMN). Version 2.0.2. – OMG, 2014. – URL: https://www.omg.org/spec/BPMN/2.0.2/ (дата обращения: [[12.12.2026]]).",
 "devops": "Kim G., Humble J., Debois P., Willis J., Forsgren N. The DevOps Handbook: How to Create World-Class Agility, Reliability, & Security in Technology Organizations. 2nd ed. – Portland: IT Revolution Press, 2021.",
 "git": "Git Documentation. – URL: https://git-scm.com/doc (дата обращения: [[12.12.2026]]).",
 "pg": "PostgreSQL 17 Documentation / The PostgreSQL Global Development Group. – 2024. – URL: https://www.postgresql.org/docs/17/ (дата обращения: [[12.12.2026]]).",
 "kurose": "Kurose J.F., Ross K.W. Computer Networking: A Top-Down Approach. 8th ed. – Harlow: Pearson, 2021. – 800 p.",
 "mathis": "Mathis M., Semke J., Mahdavi J., Ott T. The macroscopic behavior of the TCP congestion avoidance algorithm // ACM SIGCOMM Computer Communication Review. – 1997. – Vol. 27, No. 3. – P. 67–82.",
 "rfc8446": "RFC 8446. The Transport Layer Security (TLS) Protocol Version 1.3 / E. Rescorla. – IETF, 2018. – URL: https://www.rfc-editor.org/rfc/rfc8446 (дата обращения: [[12.12.2026]]).",
 "rfc9293": "RFC 9293. Transmission Control Protocol (TCP) / W. Eddy (ed.). – IETF, 2022. – URL: https://www.rfc-editor.org/rfc/rfc9293 (дата обращения: [[12.12.2026]]).",
 "rfc8032": "RFC 8032. Edwards-Curve Digital Signature Algorithm (EdDSA) / S. Josefsson, I. Liusvaara. – IETF, 2017. – URL: https://www.rfc-editor.org/rfc/rfc8032 (дата обращения: [[12.12.2026]]).",
 "silber": "Silberschatz A., Galvin P.B., Gagne G. Operating System Concepts. 10th ed. – Hoboken: Wiley, 2018. – 1278 p.",
 "docker": "Docker Docs / Docker Inc. – URL: https://docs.docker.com/ (дата обращения: [[12.12.2026]]).",
 "ansible": "Ansible Documentation / Red Hat. – URL: https://docs.ansible.com/ (дата обращения: [[12.12.2026]]).",
 "python": "Python 3.12 Documentation / Python Software Foundation. – URL: https://docs.python.org/3.12/ (дата обращения: [[12.12.2026]]).",
 "prom": "Prometheus Documentation. – URL: https://prometheus.io/docs/ (дата обращения: [[12.12.2026]]).",
 "k8s": "Kubernetes Documentation / The Kubernetes Authors. – URL: https://kubernetes.io/docs/ (дата обращения: [[12.12.2026]]).",
 "patroni": "Patroni Documentation. – URL: https://patroni.readthedocs.io/ (дата обращения: [[12.12.2026]]).",
 "nginx": "Using nginx as HTTP load balancer / nginx documentation. – URL: https://nginx.org/en/docs/http/load_balancing.html (дата обращения: [[12.12.2026]]).",
}
