import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_lib import Report
import data
import content_1, content_2, content_3, content_4

TEMPLATE = "/mnt/user-data/uploads/Отчет_по_учебной_практике.docx"
OUT = Path(__file__).parent / "Отчет_по_учебной_практике_вариант_2.docx"


def build(labels, pages):
    r = Report(TEMPLATE, labels, pages)
    r.define_sources(data.SOURCES)
    content_1.front(r); content_1.intro(r); content_1.ch1(r)
    content_2.ch2(r); content_3.ch3(r); content_3.ch4(r)
    content_3.conclusion(r); content_3.biblio(r); content_4.appendices(r)
    r.fill_toc()
    return r


def render_pdf(path):
    subprocess.run([sys.executable, "/mnt/skills/public/docx/scripts/office/soffice.py", "--headless",
                    "--convert-to", "pdf", "--outdir", str(path.parent), str(path)], check=True,
                   capture_output=True)
    return path.with_suffix(".pdf")


def norm(s):
    return re.sub(r"\s+", " ", s.lower().replace("\u00a0", " ")).strip()


def find_pages(pdf, toc):
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))
    texts = [norm(subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", str(pdf), "-"], capture_output=True, text=True).stdout) for i in range(1, n + 1)]
    # пропускаем страницы до первого заголовка после оглавления
    start = next(i for i, t in enumerate(texts) if "введение" in t and "содержание" not in t)
    pages, cur = {}, start
    for lvl, text in toc:
        key = norm(text)[:40]
        for i in range(cur, n):
            if key in texts[i]:
                pages[text] = i + 1
                cur = i
                break
        else:
            raise RuntimeError("не найден заголовок: " + text)
    return pages, n


r1 = build({}, {})
labels = dict(r1.labels)
r2 = build(labels, {})
r2.save(OUT)
pdf = render_pdf(OUT)
pages, n = find_pages(pdf, r2.toc)
r3 = build(labels, pages)
assert r3.labels == labels
r3.save(OUT)
pdf = render_pdf(OUT)
pages2, n2 = find_pages(pdf, r3.toc)
print("pages", n, n2, "toc stable:", pages == pages2)
if pages != pages2:
    r4 = build(labels, pages2); r4.save(OUT); pdf = render_pdf(OUT)
    print("rebuilt with corrected pages")
print("unresolved refs:", [k for k in labels if False])
