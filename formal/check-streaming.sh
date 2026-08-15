#!/bin/sh
# Positive, coverage, and reachability gates for StreamingCatchup.tla.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
TLA_TOOLS=${1:-"$ROOT/../.build/tools/tla2tools.jar"}
MODE=${2:-check}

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

run_tlc()
{
    cfg=$1
    shift
    (cd "$ROOT" && java -XX:+UseParallelGC -jar "$TLA_TOOLS" \
        "$@" -config "$cfg.cfg" StreamingCatchup.tla)
}

run_check()
{
    run_tlc StreamingCatchup
}

run_coverage()
{
    tmpdir_stream=$(mktemp -d)
    log="$tmpdir_stream/coverage.log"
    trap 'rm -rf -- "$tmpdir_stream"' EXIT HUP INT TERM

    run_tlc StreamingCatchup -coverage 1 >"$log" 2>&1
    cat "$log"

    for action in SelectFresh ReselectWoken CommitSource BlockOnFull \
                  TakeBatch ReplayBatch VerifyBatch ReleaseBatch Freeze \
                  ValidateFullImage Publish Abort CommitTerminal; do
        grep -E "^<${action} .*: [0-9]+:[1-9][0-9]*$" "$log" >/dev/null || {
            echo "streaming action was not exercised: $action" >&2
            exit 1
        }
    done

    echo "STREAMING_COVERAGE_PASS every canonical streaming action was exercised"
    rm -rf -- "$tmpdir_stream"
    trap - EXIT HUP INT TERM
}

run_witness()
{
    tmpdir_stream=$(mktemp -d)
    log="$tmpdir_stream/publication-witness.log"
    ownership_log="$tmpdir_stream/ownership-witness.log"
    trap 'rm -rf -- "$tmpdir_stream"' EXIT HUP INT TERM

    if run_tlc StreamingCatchupWitness >"$log" 2>&1; then
        echo "full streaming publication witness was not reached" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    fi

    grep -F "Invariant NoFullStreamingPublish is violated." "$log" \
        >/dev/null || {
        echo "streaming witness failed for the wrong reason" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    }
    grep -F '/\ phase = "published"' "$log" >/dev/null
    grep -F '/\ freezeTail = 3' "$log" >/dev/null
    grep -F '/\ head = 3' "$log" >/dev/null
    grep -F '/\ candidateBytes = <<base, ' "$log" >/dev/null
    grep -F '/\ fullValidation = [state |-> "validated", tail |-> 3]' \
        "$log" >/dev/null

    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "STREAMING_WITNESS_REACHED published_tail=3 batch_size=1 full_validation=validated ${states:-states=reported-in-trace}"

    if run_tlc StreamingOwnershipWitness >"$ownership_log" 2>&1; then
        echo "inflight slot-reuse witness was not reached" >&2
        sed -n '1,240p' "$ownership_log" >&2
        exit 1
    fi
    grep -F "Invariant NoInflightSlotReuse is violated." "$ownership_log" \
        >/dev/null || {
        echo "inflight slot-reuse witness failed for the wrong reason" >&2
        sed -n '1,240p' "$ownership_log" >&2
        exit 1
    }
    grep -F '/\ batchPhase = "taken"' "$ownership_log" >/dev/null
    grep -F '/\ ring = <<' "$ownership_log" >/dev/null
    grep -F '/\ tail = 3' "$ownership_log" >/dev/null
    ownership_states=$(sed -n \
        's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$ownership_log" | tail -n 1)
    echo "STREAMING_OWNERSHIP_WITNESS_REACHED inflight_batch=1 reused_ring_slots=2 ${ownership_states:-states=reported-in-trace}"
    rm -rf -- "$tmpdir_stream"
    trap - EXIT HUP INT TERM
}

case "$MODE" in
check)
    run_check
    ;;
coverage)
    run_coverage
    ;;
witness)
    run_witness
    ;;
all)
    run_check
    run_coverage
    run_witness
    ;;
*)
    echo "usage: $0 [tla2tools.jar] [check|coverage|witness|all]" >&2
    exit 2
    ;;
esac
