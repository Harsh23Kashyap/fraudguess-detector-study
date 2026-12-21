# Environment setup on a fresh machine

Needs: macOS or Linux, uv, a JDK 11 or newer (javac and java), curl, about 200 MB of disk.

1. Python environment (pinned by `uv.lock`):

   ```
   cd environment
   uv sync --frozen
   .venv/bin/python -c "import numpy, sklearn, pyod; print(numpy.__version__, sklearn.__version__, pyod.__version__)"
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

4. Tests: `environment/.venv/bin/python -m pytest tests -q`.

The runners in `scripts/` find the jars and classes at these paths; they never download anything.
