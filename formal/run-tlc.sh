#!/bin/sh
# Run one TLC process with an owner-only metadir that cannot pollute formal/.
set -eu

test "$#" -ge 2 || {
    echo "usage: $0 tla2tools.jar [TLC arguments...]" >&2
    exit 2
}

TLA_TOOLS=$1
shift
case "$TLA_TOOLS" in
/*) ;;
*)
    TLA_TOOLS=$(CDPATH='' cd -- "$(dirname -- "$TLA_TOOLS")" && pwd)/$(basename -- "$TLA_TOOLS")
    ;;
esac
test -f "$TLA_TOOLS" || {
    echo "missing TLA+ tools jar: $TLA_TOOLS" >&2
    exit 2
}

state_dir=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-tlc.XXXXXX")
trap 'rm -rf -- "$state_dir"' EXIT HUP INT TERM
java -XX:+UseParallelGC -jar "$TLA_TOOLS" -metadir "$state_dir" "$@"
