"""Командная строка: check, verify, estimate, serve."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from . import integrity
from .delivery import estimate, max_clients
from .engine import build_queue, check_requests, load_config, summarize
from .loader import load_requests
from .report import console_table, queue_table, write_reports


def _check(args) -> int:
    config = load_config(args.config)
    today = date.fromisoformat(args.today) if args.today else date.today()
    try:
        requests = load_requests(args.registry)
    except (OSError, ValueError) as exc:
        print(f"Ошибка загрузки: {exc}", file=sys.stderr)
        return 2
    results = check_requests(requests, config, today)
    queue = build_queue(requests, results, config, today)
    summary = summarize(requests, results, queue)
    print(console_table(results))
    print()
    print(queue_table(requests, queue))
    print()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    json_path, csv_path = write_reports(args.out, requests, results, queue, summary)
    print(f"Отчёт: {json_path}\nОчередь: {csv_path}")
    return 0


def _verify(args) -> int:
    actual = integrity.sha256_file(args.file)
    ok = integrity.verify_file(args.file, args.sha256)
    print(f"{'OK' if ok else 'FAIL'} {args.file}\n  ожидается: {args.sha256.lower()}\n  фактически: {actual}")
    return 0 if ok else 1


def _estimate(args) -> int:
    config = load_config(args.config)
    channel = config["channels"][args.channel]
    est = estimate(args.size_mb, channel, args.clients, config["delivery_model"])
    print(f"Канал: {args.channel}, размер: {args.size_mb} МБ, одновременных загрузок: {args.clients}")
    print(f"Скорость на клиента: {est['b_eff']:.2f} Мбит/с (ограничение: {est['limit']})")
    print(f"Время доставки: {est['total']:.1f} с = {est['total'] / 3600:.2f} ч")
    if args.window_h:
        n = max_clients(args.size_mb, channel, args.window_h * 3600, config["delivery_model"])
        print(f"В окно {args.window_h} ч укладывается до {n} одновременных загрузок")
    return 0


def _serve(args) -> int:
    from .server import serve
    serve(port=args.port)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="relqueue", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check", help="проверить реестр заявок и построить очередь")
    p.add_argument("registry")
    p.add_argument("--today", help="дата проверки ГГГГ-ММ-ДД (по умолчанию сегодня)")
    p.add_argument("--config")
    p.add_argument("--out", default="out")
    p.set_defaults(func=_check)
    p = sub.add_parser("verify", help="сверить SHA-256 файла с ожидаемым значением")
    p.add_argument("file")
    p.add_argument("sha256")
    p.set_defaults(func=_verify)
    p = sub.add_parser("estimate", help="оценить время доставки дистрибутива")
    p.add_argument("--size-mb", type=float, required=True)
    p.add_argument("--channel", default="cdn")
    p.add_argument("--clients", type=int, default=1)
    p.add_argument("--window-h", type=float)
    p.add_argument("--config")
    p.set_defaults(func=_estimate)
    p = sub.add_parser("serve", help="запустить HTTP-сервис")
    p.add_argument("--port", type=int, default=8081)
    p.set_defaults(func=_serve)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
