from pathlib import Path

from drawio_arch_bridge import DrawioArchitectureBridge


input_file = Path("../test_convention_notes.drawio")
output_file = Path("../test_convention_notes_modifie.drawio")

bridge = DrawioArchitectureBridge(input_file).load()
arch = bridge.extract_architecture()

print("Page:", arch.page_name)
print("\nComposants:")
for c in arch.components:
    print(f"- {c.name}: {c.properties}")

print("\nLiens:")
for l in arch.links:
    print(f"- {l.source_name} -> {l.target_name} [{l.name}]: {l.properties}")

bridge.upsert_component_note(
    "EqptA",
    "type: cpu\nfrequency_mhz: 400\ncores: 1\nload_limit_percent: 80",
)

bridge.upsert_link_note(
    "LienL",
    "type: ethernet\nspeed_mbps: 100\nlatency_us: 50\njitter_us: 10",
)

bridge.set_component_fill_color("EqptA", "#d5e8d4")
bridge.set_link_stroke_color("LienL", "#ff0000")
bridge.save(output_file)

print(f"\nFichier écrit: {output_file}")
