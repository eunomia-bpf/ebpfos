#!/bin/sh
# Compatibility entry point; the shared effects tool owns the implementation.
set -eu
exec sh "$(dirname -- "$0")/../effects/build.sh" "$@"
