#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
result_dir="${1:-results/demo}"
output_name="${2:-agent_experimenter_22_oct.pptx}"
runtime_node="/home/maksim/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"

cd "$project_dir"
if [[ ! -f "$result_dir/audit_summary.csv" ]]; then
  PYTHONPATH=src python3 -m agent_experimenter audit \
    --input "$result_dir/runs.jsonl" \
    --output "$result_dir"
fi
"$runtime_node" presentation/build_deck.mjs "$result_dir" "presentation/output/$output_name"
echo "Slides ready: $project_dir/presentation/output/$output_name"
