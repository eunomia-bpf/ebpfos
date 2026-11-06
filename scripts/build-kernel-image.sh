#!/bin/sh
# Compatibility alias: the configured rung is built through the shared queue.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
exec "${PYTHON:-python3}" -m tools.eval measure --rung "${RUNG:-01-minimal}" --kernel-source "${1:-$ROOT/kernel}" --jobs "${2:-$(nproc)}"
