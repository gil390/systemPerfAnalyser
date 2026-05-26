from __future__ import annotations


def build_report(
    scenario_name: str,
    cpu_results: dict,
    link_results: dict,
) -> str:

    lines = []

    lines.append(f"Scenario: {scenario_name}")
    lines.append("")
    lines.append("CPU:")

    for equipment, load in cpu_results.items():
        status = "OK" if load <= 100 else "OVERLOAD"
        lines.append(f"- {equipment}: {load:.2f} % -> {status}")

    lines.append("")
    lines.append("Links:")

    for link_name, info in link_results.items():
        status = "OK" if info["load_percent"] <= 100 else "SATURATED"

        lines.append(f"- {link_name}")
        lines.append(f"    capacity: {info['capacity_mbps']:.3f} Mbps")
        lines.append(f"    total useful: {info['total_useful_mbps']:.3f} Mbps")
        lines.append(f"    total overhead: {info['total_overhead_mbps']:.3f} Mbps")
        lines.append(f"    total used: {info['total_used_mbps']:.3f} Mbps")
        lines.append(f"    total load: {info['load_percent']:.3f} % -> {status}")
        lines.append(f"    total units/period: {info['total_units_per_period']}")
        lines.append(f"    total overhead bytes/period: {info['total_overhead_bytes_per_period']}")
        lines.append(f"    total bytes on link/period: {info['total_bytes_on_link_per_period']}")

        lines.append("    flows:")

        for flow in info["flows"]:
            lines.append(f"      - {flow['flow_name']}")
            lines.append(f"          path: {flow['source']} -> {flow['destination']}")
            lines.append(f"          payload: {flow['payload_bytes']} bytes")
            lines.append(f"          period: {flow['period_ms']} ms")
            lines.append(f"          max payload/unit: {flow['max_payload_per_unit_bytes']} bytes")
            lines.append(f"          overhead/unit: {flow['overhead_per_unit_bytes']} bytes")
            lines.append(f"          units/period: {flow['units_per_period']}")
            lines.append(f"          overhead bytes/period: {flow['overhead_total_bytes_per_period']} bytes")
            lines.append(f"          total bytes on link/period: {flow['total_bytes_on_link_per_period']} bytes")
            lines.append(f"          useful: {flow['useful_mbps']:.3f} Mbps")
            lines.append(f"          overhead: {flow['overhead_mbps']:.3f} Mbps")
            lines.append(f"          used: {flow['used_mbps']:.3f} Mbps")

    return "\n".join(lines)
