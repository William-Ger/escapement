#!/usr/bin/env bash
# Run a part script in headless Blender:  blender/run.sh blender/parts/third_wheel.py
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 \
  --python-expr "import sys; sys.path.insert(0, '$HERE')" --python "$@" 2>&1 | grep -v -E '^(Fra:|Saved:| Time:|$)'
