from __future__ import annotations

from collections import defaultdict

from simulator_core.scenario_loader import Scenario


def analyze_cpu_load(scenario: Scenario) -> dict[str, float]:
    cpu_loads: dict[str, float] = defaultdict(float)

    for app in scenario.applications:
        cpu_loads[app.equipment] += app.cpu_load_percent

    return dict(cpu_loads)

