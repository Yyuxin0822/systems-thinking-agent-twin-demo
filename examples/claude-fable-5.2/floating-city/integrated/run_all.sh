#!/usr/bin/env bash
# Rebuild every result, graph, ledger and check log from the scripts in the system folders.
# The scripts expect one flat working directory, so this copies them into ./work, runs the coupled pipeline there, and leaves outputs in ./work/out.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; root="$here/.."; work="${1:-$here/work}"
rm -rf "$work"; mkdir -p "$work/out"
cp "$root"/energy/*.py "$root"/water/*.py "$root"/waste/*.py "$root"/food/*.py "$root"/materials/*.py "$here"/build_integrated.py "$here"/check_integrated.py "$work"/
cd "$work"
python3 simulate_water.py water_results.json >/dev/null          # first pass, no digester return liquor yet
python3 simulate_waste.py waste_results.json >/dev/null
python3 simulate_food.py food_results.json >/dev/null
python3 simulate_materials.py materials_results.json >/dev/null
for i in 1 2 3 4; do                                              # water and waste iterate on sludge and return liquor
  python3 simulate_waste.py waste_results.json >/dev/null; python3 simulate_water.py water_results.json >/dev/null
done
python3 simulate_materials.py materials_results.json >/dev/null; python3 simulate_waste.py waste_results.json >/dev/null
python3 simulate.py results.json >/dev/null                       # energy takes every other system's loads
python3 build.py "$here/model.json"; python3 build_water.py; python3 build_waste.py; python3 build_food.py; python3 build_materials.py; python3 build_integrated.py
for s in energy:check.py water:check_water.py waste:check_waste.py food:check_food.py materials:check_materials.py integrated:check_integrated.py; do
  python3 "${s#*:}" > "out/checks-${s%%:*}.txt" || true
  echo "${s%%:*}: $(grep -c '^PASS' out/checks-${s%%:*}.txt) pass, $(grep -c '^FAIL' out/checks-${s%%:*}.txt) fail"
done
