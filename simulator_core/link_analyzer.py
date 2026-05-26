from __future__ import annotations

import math

from drawio_arch_bridge import DrawioArchitecture
from simulator_core.scenario_loader import Scenario


DEFAULT_MAX_PAYLOAD_PER_UNIT_BYTES = 1500
DEFAULT_OVERHEAD_PER_UNIT_BYTES = 0


def _get_transfer_model(link_properties: dict) -> dict:
    """
    Extrait le modèle de transfert générique depuis les propriétés du lien.

    Convention recommandée dans la note draw.io du lien :

    transfer_model:
      max_payload_per_unit_bytes: 1472
      overhead_per_unit_bytes: 46

    Le terme "unit" est volontairement générique :
    - paquet Ethernet/IP/UDP,
    - trame CAN,
    - transaction bus,
    - bloc mémoire,
    - message IPC,
    - transfert DMA simplifié, etc.
    """

    transfer_model = link_properties.get("transfer_model", {})

    if not isinstance(transfer_model, dict):
        transfer_model = {}

    max_payload_per_unit_bytes = int(
        transfer_model.get(
            "max_payload_per_unit_bytes",
            link_properties.get("max_payload_per_unit_bytes", DEFAULT_MAX_PAYLOAD_PER_UNIT_BYTES),
        )
    )

    overhead_per_unit_bytes = int(
        transfer_model.get(
            "overhead_per_unit_bytes",
            link_properties.get("overhead_per_unit_bytes", DEFAULT_OVERHEAD_PER_UNIT_BYTES),
        )
    )

    return {
        "max_payload_per_unit_bytes": max_payload_per_unit_bytes,
        "overhead_per_unit_bytes": overhead_per_unit_bytes,
    }


def analyze_link_load(
    architecture: DrawioArchitecture,
    scenario: Scenario,
) -> dict[str, dict]:
    """
    Calcule la charge de chaque lien utilisé par le scénario.

    Modèle générique :

        payload applicatif
            ↓
        découpage en N unités de transfert
            ↓
        ajout overhead par unité
            ↓
        calcul du débit réel consommé sur le lien

    Formules :

        units = ceil(payload_bytes / max_payload_per_unit_bytes)

        overhead_total_bytes =
            units * overhead_per_unit_bytes

        total_bytes_on_link =
            payload_bytes + overhead_total_bytes
    """

    links_by_name = {
        link.name: link
        for link in architecture.links
    }

    results: dict[str, dict] = {}

    for flow in scenario.flows:
        link = links_by_name.get(flow.link)
        if link is None:
            continue

        capacity_mbps = float(link.properties.get("speed_mbps", 0))

        transfer_model = _get_transfer_model(link.properties)

        max_payload_per_unit_bytes = transfer_model["max_payload_per_unit_bytes"]
        overhead_per_unit_bytes = transfer_model["overhead_per_unit_bytes"]

        payload_bytes = int(flow.payload_kib * 1024)

        if max_payload_per_unit_bytes <= 0:
            units_per_period = 0
        else:
            units_per_period = math.ceil(
                payload_bytes / max_payload_per_unit_bytes
            )

        overhead_total_bytes_per_period = (
            units_per_period * overhead_per_unit_bytes
        )

        total_bytes_on_link_per_period = (
            payload_bytes + overhead_total_bytes_per_period
        )

        period_s = flow.period_ms / 1000.0

        useful_mbps = (payload_bytes * 8 / period_s) / 1_000_000
        overhead_mbps = (
            overhead_total_bytes_per_period * 8 / period_s
        ) / 1_000_000
        used_mbps = (
            total_bytes_on_link_per_period * 8 / period_s
        ) / 1_000_000

        flow_result = {
            "flow_name": flow.name,
            "source": flow.source,
            "destination": flow.destination,
            "payload_bytes": payload_bytes,
            "period_ms": flow.period_ms,

            "max_payload_per_unit_bytes": max_payload_per_unit_bytes,
            "overhead_per_unit_bytes": overhead_per_unit_bytes,
            "units_per_period": units_per_period,

            "overhead_total_bytes_per_period": int(overhead_total_bytes_per_period),
            "total_bytes_on_link_per_period": int(total_bytes_on_link_per_period),

            "useful_mbps": round(useful_mbps, 3),
            "overhead_mbps": round(overhead_mbps, 3),
            "used_mbps": round(used_mbps, 3),
        }

        if flow.link not in results:
            results[flow.link] = {
                "capacity_mbps": capacity_mbps,
                "flows": [],

                "total_useful_mbps": 0.0,
                "total_overhead_mbps": 0.0,
                "total_used_mbps": 0.0,

                "total_units_per_period": 0,
                "total_overhead_bytes_per_period": 0,
                "total_bytes_on_link_per_period": 0,
            }

        results[flow.link]["flows"].append(flow_result)

        results[flow.link]["total_useful_mbps"] += useful_mbps
        results[flow.link]["total_overhead_mbps"] += overhead_mbps
        results[flow.link]["total_used_mbps"] += used_mbps

        results[flow.link]["total_units_per_period"] += units_per_period
        results[flow.link]["total_overhead_bytes_per_period"] += overhead_total_bytes_per_period
        results[flow.link]["total_bytes_on_link_per_period"] += total_bytes_on_link_per_period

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

        info["total_overhead_bytes_per_period"] = int(
            info["total_overhead_bytes_per_period"]
        )
        info["total_bytes_on_link_per_period"] = int(
            info["total_bytes_on_link_per_period"]
        )

    return results
