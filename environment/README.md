# Environment setup on a fresh machine

The website build does not need Java or McCatch. The following setup describes the original detector runs: macOS or Linux, uv, a JDK 11 or newer (javac and java) and curl. Disk requirements depend on the inputs and number of retained runs.

The historical runners compute `<research root>` as two directories above the package. Keep a separate execution copy in a layout such as `<research root>/packages/study-284/`, with jars at `<research root>/cache/jars/`. This standalone repository supplies the Python hash/receipt helper in `vendor/`, not the full original toolkit CLI.

1. Python environment (pinned by `uv.lock`):

   ```
   uv sync --project environment --frozen
   environment/.venv/bin/python -c "import numpy, sklearn, pyod; print(numpy.__version__, sklearn.__version__, pyod.__version__)"
   ```

   Expected: `2.2.6 1.6.1 2.0.5`.

2. Java jars (pinned by `jars.lock.txt`): download each file from `https://repo1.maven.org/maven2/<maven-path>` into `<research root>/cache/jars/` and check it:

   ```
   cd <research root>/cache/jars
   awk '!/^#/ {print $3}' <package>/environment/jars.lock.txt | while read p; do curl -sSf -O https://repo1.maven.org/maven2/$p; done
   awk '!/^#/ {print $1"  "$2}' <package>/environment/jars.lock.txt | shasum -a 256 -c
   ```

3. McCatch: the authors' code has no licence file, so it is not shipped here. Fetch it yourself from https://github.com/BraulioSanchez/McCatch at commit cdc4207cd02cfa0b968f7b4200a5990b4cbb38ce into `private/third_party/mccatch-raw/`, then compile:

   ```
   javac -nowarn -encoding UTF-8 --release 11 -cp "$(ls <research root>/cache/jars/*.jar | tr '\n' ':')" \
     -d private/build/mccatch/classes private/third_party/mccatch-raw/code/vectorial/mccatch/src/main/java/elki/outlier/distance/*.java
   ```

4. From the package root, tests use the bundled helper:

   ```sh
   PYTHONPATH=vendor environment/.venv/bin/python -m pytest tests -q
   ```

   The full suite generates small synthetic examples and invokes bootstrap helpers. The publication review’s ten deterministic tests are listed in `tests/README.md`; they do not establish a new full-suite or detector-rerun pass.

The HTTP baseline separately reads `private/third_party/mccatch-raw/datasets/vectorial/benchmark/http_preprocessed.csv`; it is not shipped. The original seals also name unshipped McCatch Java files, and publication copies normalize paths in some historical records. A standalone hash check cannot establish the exact original execution environment. See `SOURCE_RELEASE_NOTES.md`.

The runners in `scripts/` find the jars and classes at these paths; they never download anything.
