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
        lines.append(f"    used: {info['used_mbps']:.3f} Mbps")
        lines.append(f"    capacity: {info['capacity_mbps']:.3f} Mbps")
        lines.append(f"    load: {info['load_percent']:.3f} % -> {status}")

    return "\n".join(lines)

