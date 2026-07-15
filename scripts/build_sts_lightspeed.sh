#!/usr/bin/env bash
# Build sts_lightspeed Python module with RL combat bindings.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STS_DIR="$ROOT/third_party/sts_lightspeed"
BUILD_DIR="$STS_DIR/build"
BINDINGS_SRC="$ROOT/third_party/rl_combat_bindings.cpp"
BINDINGS_HDR="$ROOT/third_party/rl_combat_bindings.h"
PATCH_MARKER="$STS_DIR/.rl_bindings_applied"

PYTHON="${PYTHON:-python3}"
JOBS="${JOBS:-$(sysctl -n hw.ncpu 2>/dev/null || nproc 2>/dev/null || echo 4)}"

if ! command -v cmake >/dev/null 2>&1; then
  echo "cmake not found. Install with: brew install cmake"
  exit 1
fi

cd "$STS_DIR"
git submodule update --init --recursive

# Copy RL combat bindings into the sts_lightspeed tree for compilation.
cp "$BINDINGS_SRC" "$STS_DIR/bindings/rl_combat_bindings.cpp"
cp "$BINDINGS_HDR" "$STS_DIR/bindings/rl_combat_bindings.h"

# Patch slaythespire.cpp once to register combat bindings.
if [[ ! -f "$PATCH_MARKER" ]]; then
  python3 - <<'PY'
from pathlib import Path

cpp = Path("bindings/slaythespire.cpp")
text = cpp.read_text()
include = '#include "rl_combat_bindings.h"\n'
call = '    sts_rl::bind_combat(m);\n'

if include.strip() not in text:
    text = text.replace('#include "slaythespire.h"\n', '#include "slaythespire.h"\n#include "rl_combat_bindings.h"\n')

if "sts_rl::bind_combat" not in text:
    text = text.replace(
        "#ifdef VERSION_INFO\n    m.attr(\"__version__\") = MACRO_STRINGIFY(VERSION_INFO);",
        call + "\n#ifdef VERSION_INFO\n    m.attr(\"__version__\") = MACRO_STRINGIFY(VERSION_INFO);",
    )

cpp.write_text(text)

cmake = Path("CMakeLists.txt")
cmake_text = cmake.read_text()
extra_src = "bindings/rl_combat_bindings.cpp"
if extra_src not in cmake_text:
    cmake_text = cmake_text.replace(
        "bindings/bindings-util.cpp ${sts_lightspeed_SOURCES})",
        "bindings/bindings-util.cpp bindings/rl_combat_bindings.cpp ${sts_lightspeed_SOURCES})",
    )
    cmake.write_text(cmake_text)

Path(".rl_bindings_applied").write_text("ok\n")
PY
fi

mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"

cmake .. \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DPYTHON_EXECUTABLE="$("$PYTHON" -c 'import sys; print(sys.executable)')" \
  -DPython3_EXECUTABLE="$("$PYTHON" -c 'import sys; print(sys.executable)')"

cmake --build . -j"$JOBS"

echo ""
echo "Built slaythespire module at: $BUILD_DIR/slaythespire*.so"
echo "Verify with:"
echo "  PYTHONPATH=$BUILD_DIR $PYTHON -c 'import slaythespire; print(slaythespire.BattleContext)'"
