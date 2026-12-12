"""Оценка времени доставки дистрибутива заказчику (инженерный расчёт)."""
from __future__ import annotations

from math import floor, sqrt


def protocol_efficiency(model: dict) -> float:
    """Доля полезных данных в передаваемом потоке: MSS/(MSS+H) с учётом TLS."""
    mss = model["mss"]
    return mss / (mss + model["overhead_bytes"]) * model["tls_efficiency"]


def tcp_stream_mbps(model: dict, rtt_s: float, loss: float) -> float:
    """Ограничение одного TCP-потока по формуле Матиса, Мбит/с."""
    return model["mathis_c"] * model["mss"] * 8 / (rtt_s * sqrt(loss)) / 1e6


def estimate(size_mb: float, channel: dict, clients: int, model: dict) -> dict:
    """Время доставки одному клиенту при `clients` одновременных загрузках."""
    n = max(int(clients), 1)
    eta = protocol_efficiency(model)
    rtt = channel["rtt_ms"] / 1000
    b_client = channel["client_mbps"] * eta
    b_tcp = channel["streams"] * tcp_stream_mbps(model, rtt, channel["loss"])
    b_server = channel["server_mbps"] * eta / n
    limits = {"канал клиента": b_client, "TCP-потоки": b_tcp, "канал сервера": b_server}
    limit = min(limits, key=limits.get)
    b_eff = limits[limit]
    t_setup = model["handshake_rtts"] * rtt
    t_transfer = 8 * size_mb / b_eff
    t_verify = size_mb / model["hash_mb_s"] + model["signature_s"]
    return {
        "eta": eta, "b_client": b_client, "b_tcp": b_tcp, "b_server": b_server,
        "b_eff": b_eff, "limit": limit, "t_setup": t_setup,
        "t_transfer": t_transfer, "t_verify": t_verify,
        "total": t_setup + t_transfer + t_verify,
    }


def max_clients(size_mb: float, channel: dict, window_s: float, model: dict) -> int:
    """Наибольшее число одновременных загрузок, при котором доставка укладывается в окно."""
    one = estimate(size_mb, channel, 1, model)
    budget = window_s - one["t_setup"] - one["t_verify"]
    if budget <= 0:
        return 0
    need_mbps = 8 * size_mb / budget          # минимальная скорость на клиента
    if need_mbps > min(one["b_client"], one["b_tcp"]):
        return 0                              # окно не достижимо даже для одного клиента
    return floor(channel["server_mbps"] * one["eta"] / need_mbps)
