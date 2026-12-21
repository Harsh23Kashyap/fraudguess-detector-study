#!/bin/bash
# Usage via prt heavy: scripts/rerun_clean.sh <run>; fresh venv, McCatch rebuilt and byte-compared.
set -euo pipefail
RUN="$1"
PKG="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$PKG/../.." && pwd)"
LOG="$PKG/results/rerun-logs"
mkdir -p "$LOG"
export UV_NO_CACHE=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPYCACHEPREFIX="$(mktemp -d /tmp/study-rerun-pyc.XXXXXX)"

test ! -e "$PKG/environment/.venv-rerun" || { echo "refusing: environment/.venv-rerun exists"; exit 1; }
(cd "$PKG/environment" && UV_PROJECT_ENVIRONMENT=.venv-rerun uv sync --frozen --no-cache) > "$LOG/$RUN.venv.log" 2>&1
PY="$PKG/environment/.venv-rerun/bin/python"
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

"$PY" "$PKG/scripts/run_extension.py" "$RUN" --workers 4 > "$LOG/$RUN.run.log" 2>&1
"$PY" "$PKG/scripts/analyze_extension.py" "$RUN" > "$LOG/$RUN.analyze.log" 2>&1
"$PY" "$PKG/scripts/analyze_boot10k.py" "$RUN" > "$LOG/$RUN.analyze-boot10k.log" 2>&1
rm -rf "$PYTHONPYCACHEPREFIX"
echo "rerun $RUN finished"
