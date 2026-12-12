import json, subprocess
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def dot(src, name, dpi=150):
    Path(f"img/{name}.dot").write_text(src, encoding="utf8")
    subprocess.run(["dot", "-Tpng", f"-Gdpi={dpi}", f"img/{name}.dot", "-o", f"img/{name}.png"], check=True)

# ---------------- ER ----------------
T = {
 "product": ("Продукт (product)", [("PK", "product_id"), ("", "code, name"), ("", "current_version"), ("", "product_license")]),
 "employee": ("Сотрудник (employee)", [("PK", "employee_id"), ("", "full_name"), ("", "role")]),
 "signing_key": ("Ключ подписи (signing_key)", [("PK", "key_id"), ("FK", "owner_id"), ("", "status"), ("", "valid_from, valid_to")]),
 "customer": ("Заказчик (customer)", [("PK", "customer_id"), ("", "inn"), ("", "name")]),
 "license": ("Лицензия (license)", [("PK", "license_id"), ("FK", "customer_id"), ("FK", "product_id"), ("", "kind, valid_from"), ("", "support_until, seats")]),
 "request": ("Заявка (request)", [("PK", "request_id"), ("FK", "product_id"), ("FK", "requested_by"), ("FK", "depends_on"), ("", "version, req_type"), ("", "channel, size_mb, audience"), ("", "tests_status, cvss"), ("", "created, due, decision")]),
 "artifact": ("Артефакт (artifact)", [("PK", "artifact_id"), ("FK", "request_id"), ("FK", "key_id"), ("", "file_name, sha256"), ("", "size_mb")]),
 "check_finding": ("Замечание проверки (check_finding)", [("PK", "finding_id"), ("FK", "request_id"), ("", "rule_code, severity"), ("", "message, resolved")]),
 "queue_entry": ("Элемент очереди (queue_entry)", [("PK", "queue_id"), ("FK", "request_id"), ("", "position, priority"), ("", "planned_date, hold")]),
 "delivery": ("Доставка (delivery)", [("PK", "delivery_id"), ("FK", "artifact_id"), ("FK", "customer_id"), ("", "channel, status"), ("", "started_at, finished_at"), ("", "est_seconds")]),
}
def tbl(k):
    t, rows = T[k]
    r = "".join(f'<TR><TD ALIGN="LEFT">{a}</TD><TD ALIGN="LEFT">{b}</TD></TR>' for a, b in rows)
    return f'{k} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3"><TR><TD COLSPAN="2" BGCOLOR="#e6e6e6"><B>{t}</B></TD></TR>{r}</TABLE>>];'
rel = [("product", "license"), ("customer", "license"), ("product", "request"), ("employee", "request"),
       ("employee", "signing_key"), ("request", "artifact"), ("signing_key", "artifact"),
       ("request", "check_finding"), ("request", "queue_entry"), ("artifact", "delivery"), ("customer", "delivery")]
er = 'digraph ER { graph [splines=true, nodesep=0.5, ranksep=0.9, fontname="Liberation Sans"]; node [shape=plain, fontname="Liberation Sans", fontsize=12]; edge [dir=both, arrowtail=tee, arrowhead=crow, fontname="Liberation Sans", fontsize=11, headlabel="N", taillabel="1", labeldistance=1.6];\n'
er += "\n".join(tbl(k) for k in T) + "\n"
er += "\n".join(f"{a} -> {b};" for a, b in rel)
er += '\nrequest -> request [label="зависит от", headlabel="N", taillabel="0..1"];\n}'
dot(er, "er")

# ---------------- DFD 0 ----------------
ext = lambda i, t: f'{i} [shape=box, style=filled, fillcolor="#efefef", label="{t}"];'
proc = lambda i, t: f'{i} [shape=box, style=rounded, label="{t}"];'
store = lambda i, t: f'{i} [shape=record, label="{{{i[1:].upper()}|{t}}}"];'
dfd = 'digraph DFD { graph [nodesep=0.5, ranksep=0.7]; node [fontname="Liberation Sans", fontsize=12]; edge [fontname="Liberation Sans", fontsize=10];\n'
dfd += "\n".join([ext("dev", "Разработчик"), ext("rm", "Релиз-менеджер /\\nслужба ИБ"), ext("cust", "Заказчик\\n(лицензиат)"),
    proc("p1", "1. Приём и\\nрегистрация заявок"), proc("p2", "2. Автоматическая\\nпроверка заявок"),
    proc("p3", "3. Согласование\\nвыпуска"), proc("p4", "4. Формирование очереди\\nи планирование"),
    proc("p5", "5. Публикация\\nи доставка"),
    'd1 [shape=record, label="{D1|Реестр заявок}"];', 'd2 [shape=record, label="{D2|Замечания проверки}"];',
    'd3 [shape=record, label="{D3|Справочники: лицензии,\\nключи, политики}"];',
    'd4 [shape=record, label="{D4|Очередь выпуска}"];', 'd5 [shape=record, label="{D5|Журнал доставок}"];'])
dfd += """
dev -> p1 [label="заявка, артефакт"];
p1 -> d1 [label="карточка заявки"];
d1 -> p2 [label="заявки"];
d3 -> p2 [label="правила, ключи"];
p2 -> dev [label="уведомление\\nо возврате"];
p2 -> d2 [label="замечания, риск"];
p2 -> p3 [label="спорные заявки"];
rm -> p3 [label="решение"];
p2 -> p4 [label="принятые заявки"];
p3 -> p4 [label="согласованные"];
p4 -> d4 [label="порядок, даты"];
d4 -> p5 [label="очередь"];
p5 -> cust [label="дистрибутив, хеш,\\nподпись"];
cust -> p5 [label="результат установки"];
p5 -> d5 [label="факт и время доставки"];
}"""
dot(dfd, "dfd")

# ---------------- Компонентная схема ----------------
comp = '''digraph C { graph [rankdir=TB, nodesep=0.45, ranksep=0.6, fontname="Liberation Sans", compound=true];
node [shape=box, style=rounded, fontname="Liberation Sans", fontsize=12]; edge [fontname="Liberation Sans", fontsize=10];
subgraph cluster_src { label="Источники"; style=dashed; portal [label="Портал заявок\\nи CI-конвейер"]; cust [label="Заказчики\\n(загрузка обновлений)"]; }
lb [label="Балансировщик nginx\\n(least_conn, проверка отказа)"];
subgraph cluster_app { label="Компонент relqueue (без хранения состояния)"; style=solid;
  i1 [label="Экземпляр 1"]; i2 [label="Экземпляр 2"];
  mods [shape=record, style="", label="{Загрузчик реестра|Модуль правил R01–R10|Оценка времени доставки|Приоритет и очередь}"]; }
subgraph cluster_data { label="Данные"; db [shape=cylinder, label="PostgreSQL\\n(основная)"]; rep [shape=cylinder, style=dashed, label="Реплика PostgreSQL\\n(проект)"]; art [shape=folder, label="Хранилище артефактов\\nи резервных копий"]; }
subgraph cluster_ops { label="Эксплуатация (проект)"; style=dashed; mon [label="Prometheus + Grafana"]; k8s [label="Kubernetes\\n(при росте нагрузки)"]; }
portal -> lb [label="POST /check"]; lb -> i1; lb -> i2; i1 -> mods [style=dashed, arrowhead=none]; i2 -> mods [style=dashed, arrowhead=none];
mods -> db [label="реестр, замечания,\\nочередь"]; db -> rep [style=dashed, label="потоковая\\nрепликация"]; db -> art [label="pg_dump"];
art -> cust [label="CDN / портал"]; i1 -> mon [style=dashed, label="метрики"]; mon -> k8s [style=invis];
}'''
dot(comp, "component")

# ---------------- График расчёта ----------------
res = json.load(open("../calc/delivery_result.json", encoding="utf8"))
plt.rcParams["font.family"] = "Liberation Sans"
fig, ax = plt.subplots(figsize=(7.2, 4.2))
names = {"cdn": "CDN (10 Гбит/с)", "portal": "Портал (1 Гбит/с)"}
for ch, pts in res["curve"].items():
    ax.plot([p["n"] for p in pts], [p["hours"] for p in pts], marker="o", ms=4, label=names[ch])
ax.axhline(48, color="black", ls="--", lw=1); ax.text(1.2, 50, "окно для release — 48 ч", fontsize=9)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("Число одновременных загрузок N"); ax.set_ylabel("Время доставки, ч")
ax.grid(True, which="both", alpha=.3); ax.legend()
fig.tight_layout(); fig.savefig("img/delivery_curve.png", dpi=200)
print("graphs ok")
