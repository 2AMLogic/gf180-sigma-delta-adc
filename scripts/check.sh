#!/usr/bin/env bash
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

BEHAVIORAL_DIR="${BEHAVIORAL_DIR:-sim/behavioral}"
ANALYSIS_DIR="${ANALYSIS_DIR:-sim/analysis}"
DECIMATOR_DIR="${DECIMATOR_DIR:-verification/decimator}"
BEHAVIORAL_PINS=("numpy==2.5.5" "scipy==1.18.1" "mpmath==1.4.1")
RTL_PINS=("cocotb==2.1.0" "numpy==2.5.5" "scipy==1.18.1" "mpmath==1.4.1")
BEHAVIORAL_README="sim/behavioral/README.md"
export UV_PYTHON="${UV_PYTHON:-3.12}"

LOG="$(mktemp)"
trap 'rm -f "$LOG"' EXIT
failed=""

step() {
  local name="$1"
  shift
  echo "== $name"
  if "$@"; then
    echo "-- $name: PASS"
  else
    echo "-- $name: FAIL"
    failed="$failed $name"
  fi
}

readme_pins() {
  local expected actual
  expected="$(printf '%s\n' "${BEHAVIORAL_PINS[@]}" | sort)"
  actual="$(grep -oE -- '--with[= ][A-Za-z0-9_.-]+==[0-9][0-9A-Za-z.]*' "$BEHAVIORAL_README" \
    | sed -E 's/^--with[= ]//' | sort -u)"
  if [ "$expected" = "$actual" ]; then
    echo "README pins agree with $0: ${BEHAVIORAL_PINS[*]}"
    return 0
  fi
  echo "the --with pins in $BEHAVIORAL_README differ from $0 (< script, > README):"
  diff <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") || true
  return 1
}

# unit_tests <dir>: discover and run <dir>/test_*.py; every file must run a test
unit_tests() {
  local dir="$1"
  local with=() pin status files file module missing=() rc
  if ! command -v uv >/dev/null; then
    echo "uv is not installed; see https://docs.astral.sh/uv/getting-started/installation/"
    return 1
  fi
  for pin in "${BEHAVIORAL_PINS[@]}"; do
    with+=(--with "$pin")
  done
  uv run --no-project "${with[@]}" python -IB -m unittest discover -s "$dir" -v 2>&1 | tee "$LOG"
  status="${PIPESTATUS[0]}"
  rc=0
  if [ "$status" -ne 0 ]; then
    echo "unittest exited $status"
    rc=1
  fi
  shopt -s nullglob
  files=("$dir"/test_*.py)
  shopt -u nullglob
  if [ "${#files[@]}" -eq 0 ]; then
    echo "no test_*.py files under $dir"
    return 1
  fi
  for file in "${files[@]}"; do
    module="$(basename "$file" .py)"
    grep -qF "($module." "$LOG" || missing+=("$module")
  done
  if [ "${#missing[@]}" -ne 0 ]; then
    echo "no tests ran from: ${missing[*]}"
    return 1
  fi
  echo "tests ran from ${#files[@]} test files under $dir"
  return "$rc"
}

# rtl_cmd <name> <cmd...>: run a decimator check under the pinned RTL toolchain.
# cocotb 2.1.0's cp312 Icarus VPI module needs a libvpi_shim.so the wheel does not
# ship; the cp313 wheel does not, so the RTL steps run on Python 3.13.
rtl_cmd() {
  local name="$1"
  shift
  if ! command -v iverilog >/dev/null; then
    echo "iverilog is not installed (apt-get install iverilog)"
    return 1
  fi
  local with=() pin
  for pin in "${RTL_PINS[@]}"; do
    with+=(--with "$pin")
  done
  UV_PYTHON=3.13 uv run --no-project "${with[@]}" python -B "$@" 2>&1 | tee "$LOG"
  status="${PIPESTATUS[0]}"
  grep -E "TESTS=|passed:|failed:|skipped:|regression:" "$LOG" | tail -5 || true
  if grep -q "^\s*$" /dev/null; then :; fi
  return "$status"
}

step "readme-pins" readme_pins
step "reuse-check" python3 -I scripts/reuse-check.py
step "erc-rerun-command" python3 -IB flow/test_erc_command.py
step "decimator-power" python3 -IB flow/power/test_run_power.py
step "behavioral-tests" unit_tests "$BEHAVIORAL_DIR"
step "analysis-tests" unit_tests "$ANALYSIS_DIR"
step "decimator-coef-regen" rtl_cmd coef verification/decimator/gen_coef.py --check
step "decimator-response" rtl_cmd response "$DECIMATOR_DIR/response.py"
step "decimator-folded" rtl_cmd folded "$DECIMATOR_DIR/folded.py" --quick
step "decimator-verification-tools" rtl_cmd verification-tools "$DECIMATOR_DIR/test_verification_tools.py"
step "decimator-rtl-cocotb" rtl_cmd rtl "$DECIMATOR_DIR/run_tests.py" --capture-out "${DECIMATOR_CAPTURE_OUT:-$DECIMATOR_DIR/sim_build_capture}"

if [ -n "$failed" ]; then
  echo "checks failed:$failed" >&2
  exit 1
fi
echo "all checks passed"
