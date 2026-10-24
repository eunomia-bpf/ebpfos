#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
exec sh "$root/tools/componentizer/effects/build-fields.sh" "$@"
