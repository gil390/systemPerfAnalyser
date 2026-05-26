from __future__ import annotations

from collections import defaultdict

from drawio_arch_bridge import DrawioArchitecture
from simulator_core.scenario_loader import Scenario


def analyze_link_load(
    architecture: DrawioArchitecture,
    scenario: Scenario,
) -> dict[str, dict]:

    results: dict[str, dict] = defaultdict(dict)

    link_speeds = {}

    for link in architecture.links:
        speed = float(link.properties.get("speed_mbps", 0))
        link_speeds[link.name] = speed

    for flow in scenario.flows:
        payload_bits = flow.payload_kib * 1024 * 8
        period_s = flow.period_ms / 1000.0

        used_mbps = (payload_bits / period_s) / 1_000_000

        capacity = link_speeds.get(flow.link, 0)

        load_percent = 0.0
        if capacity > 0:
            load_percent = (used_mbps / capacity) * 100

        results[flow.link] = {
            "used_mbps": round(used_mbps, 3),
            "capacity_mbps": capacity,
            "load_percent": round(load_percent, 3),
        }

    return dict(results)

