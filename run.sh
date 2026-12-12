#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$project_dir"
export PYTHONPATH="$project_dir/src${PYTHONPATH:+:$PYTHONPATH}"

mode="${1:-offline}"
if (( $# > 0 )); then
  shift
fi

usage() {
  cat <<'HELP'
Usage: ./run.sh [offline|defense-demo|study|study-final|forecast-study|help]

  offline         Run unit tests and replay the recorded defense example.
  defense-demo    Replay the recorded experiment without a model server.
  study           Run a study on paired predictions with a CSV/JSON and brief.
  study-final     Run the defense matrix. Add --help for available options.
  forecast-study  Run a study on a monthly turnover series.

Set AGENT_EXPERIMENTER_MODEL and AGENT_EXPERIMENTER_BASE_URL to configure the
live model server. For endpoints that require authentication, set
AGENT_EXPERIMENTER_API_KEY in the environment.
HELP
}

case "$mode" in
  offline)
    python3 -m unittest discover -s tests -q
    exec python3 scripts/defense_demo.py
    ;;
  defense-demo)
    exec python3 scripts/defense_demo.py
    ;;
  study)
    exec python3 -m agent_experimenter.open_study "$@"
    ;;
  study-final)
    exec python3 -m agent_experimenter.study_matrix --suite defense "$@"
    ;;
  forecast-study)
    exec python3 -m agent_experimenter.forecast_study "$@"
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    printf 'Unknown command: %s\n' "$mode" >&2
    usage >&2
    exit 2
    ;;
esac
