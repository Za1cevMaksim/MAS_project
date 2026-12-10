#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$project_dir"

mode="${1:-offline}"
base_url="${AGENT_EXPERIMENTER_BASE_URL:-http://127.0.0.1:1234/v1}"
model="${AGENT_EXPERIMENTER_MODEL:-google/gemma-4-12b-qat}"
repeats="${REPEATS:-5}"
seed_base="${SEED_BASE:-20261022}"
max_tokens="${MAX_TOKENS:-3000}"
run_tag="$(date +%Y%m%d_%H%M%S)"

usage() {
  echo "Usage: ./run.sh [offline|smoke|pilot|all|help]"
  echo
  echo "  offline  Unit tests + deterministic demo; no LM Studio calls (default)."
  echo "  smoke    One task, all three variants, one repeat through LM Studio."
  echo "  pilot    Nine tasks, all variants, REPEATS=5 by default."
  echo "  all      Offline check, then smoke, then full pilot."
  echo "  research Protocol 4: four workflows; see ./run.sh research --help."
  echo "  forecast-study  Raw monthly turnover CSV + observation; three-agent study and replay."
  echo "  study    New CSV/JSON + research observation: ./run.sh study --help"
  echo "  intent-probe  Check passage, denominator and primary metric: ./run.sh intent-probe --help"
  echo "  study-pilot   Three external-input cases x four variants; generates comparison.md."
  echo "  revised  Protocol 6: --suite pilot|dev|final --variant all|conditional|single|mas|mas_review|baseline"
  echo "  frozen   Protocol 5: preregistered study; frozen-report DIR... compares completed matrices."
  echo "  frozen-next MODEL [--dry-run]  Repeat the finished Gemma matrix and compare both models."
  echo "  research-report DIR...  Compare matching v4.1 runs offline."
  echo
  echo "Environment overrides:"
  echo "  AGENT_EXPERIMENTER_BASE_URL  default: $base_url"
  echo "  AGENT_EXPERIMENTER_MODEL     default: $model"
  echo "  AGENT_EXPERIMENTER_OUTPUT    custom result directory"
  echo "  REPEATS, SEED_BASE, MAX_TOKENS"
  echo "  DRY_RUN=1                    show LM configuration without calling it"
}

validate_number() {
  local name="$1"
  local value="$2"
  if [[ ! "$value" =~ ^[1-9][0-9]*$ ]]; then
    echo "ERROR: $name must be a positive integer, got '$value'." >&2
    exit 2
  fi
}

offline_check() {
  echo "== Offline validation =="
  PYTHONPATH=src python3 -m unittest discover -s tests -v
  PYTHONPATH=src python3 -m agent_experimenter run \
    --backend demo \
    --variant all \
    --repeats 1 \
    --seed-base "$seed_base" \
    --output results/demo_v3
  PYTHONPATH=src python3 -m agent_experimenter report \
    --input results/demo_v3/runs.jsonl \
    --output results/demo_v3
  echo "Offline report: $project_dir/results/demo_v3/REPORT.md"
}

check_lmstudio() {
  echo "== LM Studio preflight =="
  echo "Endpoint: $base_url"
  echo "Model:    $model"
  if [[ "${DRY_RUN:-0}" == "1" ]]; then
    echo "DRY_RUN=1: LM Studio call skipped."
    return 1
  fi
  local models_json
  models_json="$(curl -fsS --max-time 10 "$base_url/models")"
  if ! python3 -c '
import json, sys
payload = json.load(sys.stdin)
requested = sys.argv[1]
available = [str(item.get("id", "")) for item in payload.get("data", [])]
if requested not in available:
    print("ERROR: requested model is not loaded: " + requested, file=sys.stderr)
    print("Available models: " + (", ".join(available) if available else "none"), file=sys.stderr)
    raise SystemExit(1)
' "$model" <<<"$models_json"; then
    exit 3
  fi
  echo "LM Studio server and model are ready."
}

lm_run() {
  local run_kind="$1"
  local run_repeats="$2"
  local task_id="$3"
  local default_output="results/lmstudio_${run_kind}_v3_${run_tag}"
  local output_dir="${AGENT_EXPERIMENTER_OUTPUT:-$default_output}"
  local command=(
    python3 -m agent_experimenter run
    --backend lmstudio
    --base-url "$base_url"
    --model "$model"
    --max-tokens "$max_tokens"
    --variant all
    --repeats "$run_repeats"
    --seed-base "$seed_base"
    --output "$output_dir"
  )
  if [[ -n "$task_id" ]]; then
    command+=(--task "$task_id")
  fi

  echo "== LM Studio $run_kind =="
  echo "Output: $project_dir/$output_dir"
  if [[ "$run_kind" == "pilot" ]]; then
    echo "Matrix: 9 tasks × $run_repeats repeats × 3 variants."
    echo "Expected LLM calls without repairs: $((45 * run_repeats)); maximum with one repair: $((63 * run_repeats))."
  fi
  PYTHONPATH=src "${command[@]}"
  PYTHONPATH=src python3 -m agent_experimenter report \
    --input "$output_dir/runs.jsonl" \
    --output "$output_dir"
  echo "Report: $project_dir/$output_dir/REPORT.md"
}

validate_number REPEATS "$repeats"
validate_number SEED_BASE "$seed_base"
validate_number MAX_TOKENS "$max_tokens"

case "$mode" in
  revised-report)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.revised_report "$@"
    ;;
  study-pilot)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.open_pilot "$@"
    ;;
  study-audit)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.open_audit "$@"
    ;;
  intent-probe)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.intent_probe "$@"
    ;;
  forecast-study)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.forecast_study "$@"
    ;;
  study)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.open_study "$@"
    ;;
  revised)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.revised "$@"
    ;;
  frozen-next)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.next_model "$@"
    ;;
  frozen-report)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.frozen_report "$@"
    ;;
  frozen)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.frozen "$@"
    ;;
  research-report)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.research_report "$@"
    ;;
  research)
    shift
    PYTHONPATH=src exec python3 -m agent_experimenter.research "$@"
    ;;
  offline)
    offline_check
    ;;
  smoke)
    PYTHONPATH=src python3 -m unittest discover -s tests -q
    check_lmstudio || exit 0
    lm_run smoke 1 independent_positive
    ;;
  pilot)
    PYTHONPATH=src python3 -m unittest discover -s tests -q
    check_lmstudio || exit 0
    lm_run pilot "$repeats" ""
    ;;
  all)
    offline_check
    check_lmstudio || exit 0
    lm_run smoke 1 independent_positive
    unset AGENT_EXPERIMENTER_OUTPUT || true
    lm_run pilot "$repeats" ""
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Unknown mode: $mode" >&2
    usage >&2
    exit 2
    ;;
esac
