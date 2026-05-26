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
        lines.append(f"    total packets/period: {info['total_packets_per_period']}")

        lines.append("    flows:")

        for flow in info["flows"]:
            lines.append(f"      - {flow['flow_name']}")
            lines.append(f"          path: {flow['source']} -> {flow['destination']}")
            lines.append(f"          payload: {flow['payload_bytes']} bytes")
            lines.append(f"          period: {flow['period_ms']} ms")
            lines.append(f"          mtu: {flow['mtu_bytes']} bytes")
            lines.append(f"          packets/period: {flow['packets_per_period']}")
            lines.append(f"          overhead/frame: {flow['overhead_bytes_per_frame']} bytes")
            lines.append(f"          useful: {flow['useful_mbps']:.3f} Mbps")
            lines.append(f"          overhead: {flow['overhead_mbps']:.3f} Mbps")
            lines.append(f"          used: {flow['used_mbps']:.3f} Mbps")
    return "\n".join(lines)

