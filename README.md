# Учебная практика: управление очередью заявок на выпуск и обновление ПО

Вариант № 2: ОКВЭД 58.29 «Издание прочих программных продуктов», основной бизнес-процесс
«Поставка и обновление программного продукта».

| Каталог | Назначение |
|---|---|
| `component/` | Python-компонент `relqueue`: правила R01–R10, приоритет и очередь, оценка времени доставки, CLI и HTTP-сервис; тесты `pytest` |
| `calc/` | Инженерный расчёт времени доставки дистрибутива (`delivery_calc.py`, результат в `delivery_result.json`) |
| `sql/` | Схема PostgreSQL из 10 таблиц, учебные данные, запросы |
| `deploy/` | `Dockerfile`, `docker-compose.yml`, конфигурация nginx, плейбук Ansible |
| `evidence/` | Сохранённые результаты запусков (тесты, PostgreSQL, Ansible, балансировка, расчёт) |
| `tools/` | Генераторы учебного реестра и SQL-данных |
| `report/` | Генератор отчёта и диаграммы |

## Запуск

```bash
cd component
python -m pip install -e .[test]
python -m pytest -v
python -m relqueue check data/sample_requests.csv --today 2026-12-07 --out out
python -m relqueue estimate --size-mb 7400 --channel portal --clients 1500 --window-h 24
python -m relqueue verify data/artifacts/docflow-4.3.0.bin <sha256-из-реестра>
cd ../calc && python delivery_calc.py
cd ../deploy && docker compose up -d --build && curl http://127.0.0.1:8088/health
```

Данные в репозитории учебные и обезличенные. Пароль СУБД задаётся переменной `POSTGRES_PASSWORD`.
