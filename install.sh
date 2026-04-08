#!/usr/bin/env bash
# Create .venv with a Python that has wheels for most scientific/AI deps (avoids tiktoken builds on 3.14).
set -euo pipefail
cd "$(dirname "$0")"

pick_python() {
  for cmd in python3.13 python3.12 python3.11; do
    if command -v "$cmd" >/dev/null 2>&1; then
      echo "$cmd"
      return 0
    fi
  done
  echo "python3"
}

PY="$(pick_python)"
maj_min="$("$PY" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"

if [[ "$maj_min" == "3.14" ]]; then
  echo "Note: Python 3.14 is new; this app’s deps are fine, but other tools you add may pull"
  echo "  packages (e.g. tiktoken) that lack wheels — use 3.13 in that case."
  echo ""
fi

echo "Using: $PY ($("$PY" --version 2>&1))"
"$PY" -m venv .venv --clear
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  echo "Bootstrapping pip inside .venv (ensurepip)..."
  .venv/bin/python -m ensurepip --upgrade
fi
.venv/bin/python -m pip install -U pip
.venv/bin/python -m pip install -r requirements.txt
echo ""
echo "Done. Run:  source .venv/bin/activate && python main.py"
echo "(No global 'pip' needed — always use:  python3 -m pip  or  .venv/bin/python -m pip)"
