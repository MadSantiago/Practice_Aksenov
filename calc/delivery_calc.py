"""Инженерный расчёт: оценка времени доставки дистрибутива заказчику.

Модель та же, что в правиле R09 компонента relqueue (relqueue/delivery.py).
Результаты сохраняются в delivery_result.json и подставляются в отчёт.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "component"))
from relqueue.delivery import estimate, max_clients, protocol_efficiency, tcp_stream_mbps  # noqa: E402
from relqueue.engine import load_config  # noqa: E402

cfg = load_config()
model, channels = cfg["delivery_model"], cfg["channels"]

# 1. Сценарии: (подпись, канал, размер МБ, число одновременных загрузок)
scenarios = [
    ("A1", "cdn", 1850, 1),
    ("A2", "cdn", 1850, 1200),
    ("A3", "portal", 1850, 1),
    ("A4", "portal", 1850, 300),
    ("A5", "portal", 7400, 1500),
    ("A6", "cdn", 7400, 1500),
    ("A7", "portal", 2220, 1500),   # дельта-обновление: 7400 МБ × (1 − 0,70)
]
rows = []
for tag, ch, size, n in scenarios:
    e = estimate(size, channels[ch], n, model)
    rows.append({"tag": tag, "channel": ch, "size_mb": size, "clients": n, **e})

# 2. Чувствительность одного TCP-потока к потерям и RTT (формула Матиса)
sens = []
for rtt in (20, 60, 120):
    line = {"rtt_ms": rtt}
    for p in (0.0001, 0.0005, 0.001, 0.005):
        line[str(p)] = tcp_stream_mbps(model, rtt / 1000, p)
    sens.append(line)

# 3. Допустимое число одновременных загрузок для окон из конфигурации
limits = []
for tag, ch, size, typ in (("L1", "cdn", 1850, "release"), ("L2", "cdn", 120, "security"),
                           ("L3", "portal", 85, "hotfix"), ("L4", "portal", 7400, "update"),
                           ("L5", "cdn", 7400, "update")):
    w = cfg["delivery_window_hours"][typ]
    limits.append({"tag": tag, "channel": ch, "size_mb": size, "type": typ, "window_h": w,
                   "max_clients": max_clients(size, channels[ch], w * 3600, model)})

# 4. Кривая «время доставки — число загрузок» для рисунка
curve = {}
for ch in channels:
    curve[ch] = [{"n": n, "hours": estimate(1850, channels[ch], n, model)["total"] / 3600}
                 for n in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)]

result = {"eta": protocol_efficiency(model), "scenarios": rows, "sensitivity": sens,
          "limits": limits, "curve": curve}
Path(__file__).with_name("delivery_result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"η = {result['eta']:.4f}")
print(f"{'Сц':3} {'канал':7} {'МБ':>5} {'N':>5} {'B_кл':>7} {'B_tcp':>7} {'B_срв':>8} {'B_эф':>7} "
      f"{'огранич.':14} {'Tуст':>6} {'Tпер,с':>9} {'Tпров':>6} {'T,с':>9} {'T,ч':>6}")
for r in rows:
    print(f"{r['tag']:3} {r['channel']:7} {r['size_mb']:>5} {r['clients']:>5} {r['b_client']:7.2f} "
          f"{r['b_tcp']:7.2f} {r['b_server']:8.2f} {r['b_eff']:7.2f} {r['limit']:14} "
          f"{r['t_setup']:6.2f} {r['t_transfer']:9.1f} {r['t_verify']:6.2f} {r['total']:9.1f} "
          f"{r['total'] / 3600:6.2f}")
print("\nTCP-поток, Мбит/с (строки RTT, столбцы потери 0.0001/0.0005/0.001/0.005):")
for s in sens:
    print(s["rtt_ms"], [round(s[k], 1) for k in ("0.0001", "0.0005", "0.001", "0.005")])
print("\nДопустимое число одновременных загрузок:")
for l in limits:
    print(l)
