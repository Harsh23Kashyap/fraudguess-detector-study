#!/bin/bash
# AMENDMENT-2 clean rerun; via: PRT_HEAVY_GB=8 python3 -m prt heavy -- /bin/bash scripts/rerun_clean_a2.sh a2run2
# Venv in private/build/venv-<run> (removed at the end), caches off, McCatch rebuilt and byte-compared.
set -euo pipefail
RUN="$1"
PKG="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$PKG/../.." && pwd)"
LOG="$PKG/results/amendment2-logs"
mkdir -p "$LOG"
export UV_NO_CACHE=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPYCACHEPREFIX="$(mktemp -d /tmp/study-a2rerun-pyc.XXXXXX)"
VENV="$PKG/private/build/venv-$RUN"

test ! -e "$VENV" || { echo "refusing: $VENV exists"; exit 1; }
test ! -e "$PKG/results/amendment2/$RUN" || { echo "refusing: results/amendment2/$RUN exists"; exit 1; }
echo "start $(date +%Y-%m-%dT%H:%M:%S%z)" > "$LOG/$RUN.steps.log"
(cd "$PKG/environment" && UV_PROJECT_ENVIRONMENT="$VENV" uv sync --frozen --no-cache) > "$LOG/$RUN.venv.log" 2>&1
PY="$VENV/bin/python"
"$PY" -c "import numpy, sklearn, pyod, sys; print(sys.version.split()[0], numpy.__version__, sklearn.__version__, pyod.__version__)" \
  | tee "$LOG/$RUN.versions.txt"

NEW="$PKG/private/build/rerun-$RUN/classes"
test ! -e "$NEW" || { echo "refusing: $NEW exists"; exit 1; }
mkdir -p "$NEW"
SRC="$PKG/private/third_party/mccatch-raw/code/vectorial/mccatch/src/main/java/elki/outlier/distance"
javac -nowarn -encoding UTF-8 --release 11 -cp "$(ls "$ROOT"/cache/jars/*.jar | tr '\n' ':')" -d "$NEW" "$SRC"/*.java \
  > "$LOG/$RUN.javac.log" 2>&1
(cd "$NEW" && command find . -name '*.class' | sort | xargs shasum -a 256) > "$LOG/$RUN.classes-new.sha256"
(cd "$PKG/private/build/mccatch/classes" && command find . -name '*.class' | sort | xargs shasum -a 256) \
  > "$LOG/$RUN.classes-used.sha256"
if cmp -s "$LOG/$RUN.classes-new.sha256" "$LOG/$RUN.classes-used.sha256"; then
  echo "mccatch classes: fresh build identical to the classes the runner loads" | tee "$LOG/$RUN.classes-compare.txt"
else
  echo "mccatch classes: fresh build DIFFERS from the classes the runner loads" | tee "$LOG/$RUN.classes-compare.txt"
  exit 3
fi
echo "venv and classes ready $(date +%Y-%m-%dT%H:%M:%S%z)" >> "$LOG/$RUN.steps.log"

"$PY" "$PKG/scripts/run_amendment2.py" "$RUN" --workers 6 --resume > "$LOG/$RUN.run.log" 2>&1
echo "run exit 0 $(date +%Y-%m-%dT%H:%M:%S%z)" >> "$LOG/$RUN.steps.log"
"$PY" "$PKG/scripts/analyze_amendment2.py" "$RUN" > "$LOG/$RUN.analyze.log" 2>&1
echo "analyze exit 0 $(date +%Y-%m-%dT%H:%M:%S%z)" >> "$LOG/$RUN.steps.log"
rm -rf "$PYTHONPYCACHEPREFIX" "$VENV"
echo "venv removed; rerun $RUN finished $(date +%Y-%m-%dT%H:%M:%S%z)" >> "$LOG/$RUN.steps.log"
