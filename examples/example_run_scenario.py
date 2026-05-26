from pathlib import Path

from drawio_arch_bridge import DrawioArchitectureBridge

from simulator_core.cpu_analyzer import analyze_cpu_load
from simulator_core.link_analyzer import analyze_link_load
from simulator_core.scenario_loader import load_scenario
from simulator_core.simulation_report import build_report

from simulator_core.scenario_validator import (
    validate_scenario,
    has_errors,
    format_issues,
)

ROOT = Path(__file__).resolve().parent.parent

architecture_file = ROOT / "architecture" / "test_convention_notes.drawio"
scenario_file = ROOT / "scenarios" / "scenario_001.yaml"

bridge = DrawioArchitectureBridge(architecture_file).load()
architecture = bridge.extract_architecture()

scenario = load_scenario(scenario_file)

issues = validate_scenario(architecture, scenario)

if issues:
    print(format_issues(issues))
    print()

if has_errors(issues):
    raise SystemExit("Simulation arrêtée : scénario invalide.")

cpu_results = analyze_cpu_load(scenario)

link_results = analyze_link_load(
    architecture,
    scenario,
)

report = build_report(
    scenario.name,
    cpu_results,
    link_results,
)

print(report)

