from __future__ import annotations

import math
from collections import defaultdict

from drawio_arch_bridge import DrawioArchitecture
from simulator_core.scenario_loader import Scenario


def analyze_link_load(
    architecture: DrawioArchitecture,
    scenario: Scenario,
) -> dict[str, dict]:

    links_by_name = {
        link.name: link
        for link in architecture.links
    }

    results: dict[str, dict] = {}

    for flow in scenario.flows:
        link = links_by_name.get(flow.link)
        if link is None:
            continue

        speed_mbps = float(link.properties.get("speed_mbps", 0))
        mtu_bytes = int(link.properties.get("mtu_bytes", 1500))
        overhead_bytes_per_frame = int(link.properties.get("overhead", 0))

        payload_bytes = flow.payload_kib * 1024
        packets = math.ceil(payload_bytes / mtu_bytes)

        overhead_total_bytes = packets * overhead_bytes_per_frame
        total_bytes_on_link = payload_bytes + overhead_total_bytes

        period_s = flow.period_ms / 1000.0

        useful_mbps = (payload_bytes * 8 / period_s) / 1_000_000
        overhead_mbps = (overhead_total_bytes * 8 / period_s) / 1_000_000
        used_mbps = (total_bytes_on_link * 8 / period_s) / 1_000_000

        flow_result = {
            "flow_name": flow.name,
            "source": flow.source,
            "destination": flow.destination,
            "payload_bytes": int(payload_bytes),
            "period_ms": flow.period_ms,
            "mtu_bytes": mtu_bytes,
            "packets_per_period": packets,
            "overhead_bytes_per_frame": overhead_bytes_per_frame,
            "overhead_total_bytes_per_period": int(overhead_total_bytes),
            "total_bytes_on_link_per_period": int(total_bytes_on_link),
            "useful_mbps": round(useful_mbps, 3),
            "overhead_mbps": round(overhead_mbps, 3),
            "used_mbps": round(used_mbps, 3),
        }

        if flow.link not in results:
            results[flow.link] = {
                "capacity_mbps": speed_mbps,
                "flows": [],
                "total_useful_mbps": 0.0,
                "total_overhead_mbps": 0.0,
                "total_used_mbps": 0.0,
                "total_packets_per_period": 0,
            }

        results[flow.link]["flows"].append(flow_result)
        results[flow.link]["total_useful_mbps"] += useful_mbps
        results[flow.link]["total_overhead_mbps"] += overhead_mbps
        results[flow.link]["total_used_mbps"] += used_mbps
        results[flow.link]["total_packets_per_period"] += packets

    for link_name, info in results.items():
        capacity = info["capacity_mbps"]

        if capacity > 0:
            load_percent = (info["total_used_mbps"] / capacity) * 100
        else:
            load_percent = 0.0

        info["total_useful_mbps"] = round(info["total_useful_mbps"], 3)
        info["total_overhead_mbps"] = round(info["total_overhead_mbps"], 3)
        info["total_used_mbps"] = round(info["total_used_mbps"], 3)
        info["load_percent"] = round(load_percent, 3)

    return results