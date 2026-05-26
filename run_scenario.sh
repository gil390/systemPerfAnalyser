#!/bin/bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

if [ ! -d "venv" ]; then
    echo "=== Création du venv ==="
    python -m venv venv
fi

source venv/bin/activate

if ! python -c "import yaml" >/dev/null 2>&1; then
    echo "=== Installation de PyYAML ==="
    pip install pyyaml
fi

if ! python -c "import drawio_arch_bridge" >/dev/null 2>&1; then
    echo "=== Installation de drawio_arch_bridge ==="
    pip install -e ./drawio_arch_bridge
fi

echo "=== Lancement du scénario ==="

PYTHONPATH="$ROOT_DIR:$ROOT_DIR/drawio_arch_bridge" \
python examples/example_run_scenario.py