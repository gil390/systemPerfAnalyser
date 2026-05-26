from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ApplicationScenario:
    name: str
    equipment: str
    cpu_load_percent: float


@dataclass
class FlowScenario:
    name: str
    source: str
    destination: str
    link: str
    payload_kib: float
    period_ms: float


@dataclass
class Scenario:
    name: str
    applications: list[ApplicationScenario]
    flows: list[FlowScenario]


def load_scenario(path: str | Path) -> Scenario:
    path = Path(path)

    with path.open("r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)

    applications = [
        ApplicationScenario(
            name=app["name"],
            equipment=app["equipment"],
            cpu_load_percent=float(app["cpu_load_percent"]),
        )
        for app in data.get("applications", [])
    ]

    flows = [
        FlowScenario(
            name=flow["name"],
            source=flow["source"],
            destination=flow["destination"],
            link=flow["link"],
            payload_kib=float(flow["payload_kib"]),
            period_ms=float(flow["period_ms"]),
        )
        for flow in data.get("flows", [])
    ]

    return Scenario(
        name=data.get("name", "unnamed_scenario"),
        applications=applications,
        flows=flows,
    )

