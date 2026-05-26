from pathlib import Path

from drawio_arch_bridge import DrawioArchitectureBridge


input_file = Path("test_convention_notes.drawio")

bridge = DrawioArchitectureBridge(input_file).load()
arch = bridge.extract_architecture()

print("Page:", arch.page_name)
print("\nComposants:")
for c in arch.components:
    print(f"- {c.name}: {c.properties}")

print("\nLiens:")
for l in arch.links:
    print(f"- {l.source_name} -> {l.target_name} [{l.name}]: {l.properties}")
