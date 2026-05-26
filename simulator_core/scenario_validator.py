from __future__ import annotations

from dataclasses import dataclass

from drawio_arch_bridge import DrawioArchitecture
from simulator_core.scenario_loader import Scenario


@dataclass
class ValidationIssue:
    level: str  # "ERROR" ou "WARNING"
    message: str


def _get_transfer_model(link_properties: dict) -> dict:
    transfer_model = link_properties.get("transfer_model", {})

    if not isinstance(transfer_model, dict):
        transfer_model = {}

    return transfer_model


def validate_scenario(
    architecture: DrawioArchitecture,
    scenario: Scenario,
) -> list[ValidationIssue]:

    issues: list[ValidationIssue] = []

    component_names = {component.name for component in architecture.components}
    link_names = {link.name for link in architecture.links}

    links_by_name = {
        link.name: link
        for link in architecture.links
    }

    # Applications
    for app in scenario.applications:
        if app.equipment not in component_names:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"application '{app.name}' references unknown equipment '{app.equipment}'",
                )
            )

        if app.cpu_load_percent < 0:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"application '{app.name}' has invalid cpu_load_percent={app.cpu_load_percent}",
                )
            )

    # Flows
    for flow in scenario.flows:
        if flow.source not in component_names:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' references unknown source equipment '{flow.source}'",
                )
            )

        if flow.destination not in component_names:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' references unknown destination equipment '{flow.destination}'",
                )
            )

        if flow.link not in link_names:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' references unknown link '{flow.link}'",
                )
            )
            continue

        link = links_by_name[flow.link]

        if "speed_mbps" not in link.properties:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"link '{flow.link}' has no speed_mbps property",
                )
            )
        else:
            try:
                speed_mbps = float(link.properties["speed_mbps"])
                if speed_mbps <= 0:
                    issues.append(
                        ValidationIssue(
                            "ERROR",
                            f"link '{flow.link}' has invalid speed_mbps={link.properties['speed_mbps']}",
                        )
                    )
            except (TypeError, ValueError):
                issues.append(
                    ValidationIssue(
                        "ERROR",
                        f"link '{flow.link}' has non numeric speed_mbps={link.properties['speed_mbps']}",
                    )
                )

        transfer_model = _get_transfer_model(link.properties)

        if "transfer_model" not in link.properties:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    f"link '{flow.link}' has no transfer_model property; default generic model will be used",
                )
            )

        if "max_payload_per_unit_bytes" not in transfer_model:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    f"link '{flow.link}' has no transfer_model.max_payload_per_unit_bytes property; default value will be used",
                )
            )
        else:
            try:
                max_payload = int(transfer_model["max_payload_per_unit_bytes"])
                if max_payload <= 0:
                    issues.append(
                        ValidationIssue(
                            "ERROR",
                            f"link '{flow.link}' has invalid transfer_model.max_payload_per_unit_bytes={max_payload}",
                        )
                    )
            except (TypeError, ValueError):
                issues.append(
                    ValidationIssue(
                        "ERROR",
                        f"link '{flow.link}' has non numeric transfer_model.max_payload_per_unit_bytes="
                        f"{transfer_model['max_payload_per_unit_bytes']}",
                    )
                )

        if "overhead_per_unit_bytes" not in transfer_model:
            issues.append(
                ValidationIssue(
                    "WARNING",
                    f"link '{flow.link}' has no transfer_model.overhead_per_unit_bytes property; default value will be used",
                )
            )
        else:
            try:
                overhead = int(transfer_model["overhead_per_unit_bytes"])
                if overhead < 0:
                    issues.append(
                        ValidationIssue(
                            "ERROR",
                            f"link '{flow.link}' has invalid transfer_model.overhead_per_unit_bytes={overhead}",
                        )
                    )
            except (TypeError, ValueError):
                issues.append(
                    ValidationIssue(
                        "ERROR",
                        f"link '{flow.link}' has non numeric transfer_model.overhead_per_unit_bytes="
                        f"{transfer_model['overhead_per_unit_bytes']}",
                    )
                )

        link_endpoints = {link.source_name, link.target_name}
        flow_endpoints = {flow.source, flow.destination}

        if link_endpoints != flow_endpoints:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' uses link '{flow.link}' but endpoints do not match "
                    f"flow={flow.source}->{flow.destination}, "
                    f"link={link.source_name}->{link.target_name}",
                )
            )

        if flow.payload_kib <= 0:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' has invalid payload_kib={flow.payload_kib}",
                )
            )

        if flow.period_ms <= 0:
            issues.append(
                ValidationIssue(
                    "ERROR",
                    f"flow '{flow.name}' has invalid period_ms={flow.period_ms}",
                )
            )

    return issues


def has_errors(issues: list[ValidationIssue]) -> bool:
    return any(issue.level == "ERROR" for issue in issues)


def format_issues(issues: list[ValidationIssue]) -> str:
    return "\n".join(
        f"[{issue.level}] {issue.message}"
        for issue in issues
    )
