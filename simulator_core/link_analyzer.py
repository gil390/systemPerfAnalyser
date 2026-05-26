from __future__ import annotations

import math
from collections import defaultdict

from drawio_arch_bridge import DrawioArchitecture
from simulator_core.scenario_loader import Scenario


def analyze_link_load(
    architecture: DrawioArchitecture,
    scenario: Scenario,
) -> dict[str, dict]:

    results: dict[str, dict] = defaultdict(dict)

    links_by_name = {
        link.name: link
        for link in architecture.links
    }

    for flow in scenario.flows:
        link = links_by_name.get(flow.link)
        if link is None:
            continue

        speed_mbps = float(link.properties.get("speed_mbps", 0))
        mtu_bytes = int(link.properties.get("mtu_bytes", 1500))

        overhead = link.properties.get("overhead", {})
        overhead_bytes_per_frame = 0

        if isinstance(overhead, dict):
            overhead_bytes_per_frame = int(overhead.get("bytes_per_frame", 0))

        payload_bytes = flow.payload_kib * 1024
        packets = math.ceil(payload_bytes / mtu_bytes)

        payload_total_bytes = payload_bytes
        overhead_total_bytes = packets * overhead_bytes_per_frame
        total_bytes_on_link = payload_total_bytes + overhead_total_bytes

        period_s = flow.period_ms / 1000.0

        useful_mbps = (payload_total_bytes * 8 / period_s) / 1_000_000
        overhead_mbps = (overhead_total_bytes * 8 / period_s) / 1_000_000
        total_mbps = (total_bytes_on_link * 8 / period_s) / 1_000_000

        load_percent = 0.0
        if speed_mbps > 0:
            load_percent = (total_mbps / speed_mbps) * 100

        results[flow.link] = {
            "flow_name": flow.name,
            "payload_bytes": int(payload_total_bytes),
            "mtu_bytes": mtu_bytes,
            "packets": packets,
            "overhead_bytes_per_frame": overhead_bytes_per_frame,
            "overhead_total_bytes": int(overhead_total_bytes),
            "total_bytes_on_link": int(total_bytes_on_link),
            "useful_mbps": round(useful_mbps, 3),
            "overhead_mbps": round(overhead_mbps, 3),
            "used_mbps": round(total_mbps, 3),
            "capacity_mbps": speed_mbps,
            "load_percent": round(load_percent, 3),
        }

    return dict(results)