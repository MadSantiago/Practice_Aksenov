import json
from data import *


def app_head(r, letter, title):
    r.chapter = letter
    r.happ(f"Приложение {letter}")
    r.emit(r.para(r.runs(title), '<w:keepNext/><w:spacing w:after="120"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>'))


def appendices(r):
    r.hstruct("ПРИЛОЖЕНИЯ")
    r.p("К отчёту прилагаются исходные тексты ключевых модулей, SQL-скрипты, файлы развёртывания, протоколы тестирования и сведения о репозитории. Полные материалы находятся в репозитории проекта.")
    r.bullets([
        "Приложение А – исходный код ключевых модулей компонента relqueue;",
        "Приложение Б – SQL-скрипты схемы базы данных и запросов;",
        "Приложение В – файлы развёртывания: docker compose, плейбук Ansible и протокол его запуска;",
        "Приложение Г – протокол тестирования и результаты проверки учебного реестра;",
        "Приложение Д – репозиторий проекта.",
    ])
    app_head(r, "А", "Исходный код ключевых модулей компонента relqueue")
    r.listing("a_rules", "Модуль rules.py: правила проверки заявок", src("component/relqueue/rules.py"), keep=False)
    r.listing("a_engine", "Модуль engine.py: модуль принятия решений и очередь", src("component/relqueue/engine.py"), keep=False)
    r.listing("a_delivery", "Модуль delivery.py: оценка времени доставки", src("component/relqueue/delivery.py"), keep=False)
    app_head(r, "Б", "SQL-скрипты схемы базы данных и запросов")
    r.listing("b_schema", "Скрипт 01_schema.sql: создание таблиц", src("sql/01_schema.sql"), keep=False)
    r.listing("b_queries", "Скрипт 03_queries.sql: аналитические запросы", src("sql/03_queries.sql"), keep=False)
    app_head(r, "В", "Файлы развёртывания и протокол запуска Ansible")
    r.listing("c_compose", "Файл docker-compose.yml", src("deploy/docker-compose.yml"), keep=False)
    r.listing("c_playbook", "Плейбук Ansible playbook.yml", src("deploy/ansible/playbook.yml"), keep=False)
    r.listing("c_run", "Вывод первого запуска плейбука Ansible", "$ ansible-playbook -i deploy/ansible/inventory.ini deploy/ansible/playbook.yml\n" + ev("ansible_run1.txt").strip("\n"), keep=False)
    app_head(r, "Г", "Протокол тестирования и результаты проверки учебного реестра")
    r.listing("d_pytest", "Протокол запуска автоматических тестов", home(ev("pytest.txt")), keep=False)
    rep = json.loads((Path("/tmp/out_final/check_report.json")).read_text(encoding="utf-8"))
    rows = []
    for q in rep["requests"]:
        codes = ", ".join(sorted({f["rule"] for f in q["findings"]})) or "–"
        rows.append([q["req_id"], q["decision"], str(q["risk"]), codes, ru(q["priority"], 1)])
    r.table("d_res", "Результаты проверки учебного реестра на 07.12.2026", ["Заявка", "Рекомендация", "Риск", "Правила", "Приоритет"], rows, [1300, 3338, 1000, 2400, 1600], center_cols=(0, 2, 3, 4))
    app_head(r, "Д", "Репозиторий проекта")
    r.p0("Исходный код проекта размещён в репозитории: [[https://github.com/<ваш-аккаунт>/<название-репозитория>]]. В репозитории находятся компонент, тесты, SQL-скрипты, файлы развёртывания, расчёт, результаты запусков и генератор отчёта.")
    r.p0("Для воспроизведения результатов выполняются команды из файла README.md: установка пакета, запуск тестов pytest, проверка учебного реестра командой relqueue check, расчёт delivery_calc.py и запуск окружения docker compose up -d --build.")
