#!/bin/sh
# Negative-model gate: every deliberately broken protocol must be rejected
# by the named semantic invariant, not by a parser/type/configuration error.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
TLA_TOOLS=${1:-"$ROOT/../.build/tools/tla2tools.jar"}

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

TMPDIR_MUTANTS=$(mktemp -d)
trap 'rm -rf -- "$TMPDIR_MUTANTS"' EXIT HUP INT TERM

run_mutant()
{
    cfg=$1
    invariant=$2
    log="$TMPDIR_MUTANTS/$cfg.log"

    if (cd "$ROOT" && java -XX:+UseParallelGC -jar "$TLA_TOOLS" \
            -config "$cfg.cfg" EpochReplace.tla) >"$log" 2>&1; then
        echo "mutant unexpectedly passed: $cfg" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    fi

    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "mutant failed for the wrong reason: $cfg (expected $invariant)" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    }

    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' "$log" | tail -n 1)
    echo "MUTANT_CAUGHT name=$cfg invariant=$invariant ${states:-states=reported-in-trace}"
}

run_mutant MutantFenceAfterAcquire AdmissionFence
run_mutant MutantPublishNoEpoch RouteEpochBinding
run_mutant MutantRewriteBaseClearDelta E2BaseImmutable

run_streaming_mutant()
{
    cfg=$1
    invariant=$2
    log="$TMPDIR_MUTANTS/$cfg.log"

    if (cd "$ROOT" && java -XX:+UseParallelGC -jar "$TLA_TOOLS" \
            -config "$cfg.cfg" StreamingCatchup.tla) >"$log" 2>&1; then
        echo "mutant unexpectedly passed: $cfg" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    fi

    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "mutant failed for the wrong reason: $cfg (expected $invariant)" >&2
        sed -n '1,240p' "$log" >&2
        exit 1
    }

    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' "$log" | tail -n 1)
    echo "MUTANT_CAUGHT name=$cfg invariant=$invariant ${states:-states=reported-in-trace}"
}

run_streaming_mutant StreamingMutantLostDelta NoLostOrDuplicateDelta
run_streaming_mutant StreamingMutantDuplicateReplay ReplayFIFOFrontier
run_streaming_mutant StreamingMutantDropBatchPayload PayloadCustody
run_streaming_mutant StreamingMutantUnverifiedOwnershipDrop ReleasedOnlyAfterVerify
run_streaming_mutant StreamingMutantFullRingCommit WriterEffectOnlyAfterEnqueue
run_streaming_mutant StreamingMutantStaleWaiter TerminalWaitersCanReselect
run_streaming_mutant StreamingMutantSkipFullValidation PublishRequiresFullValidation
run_streaming_mutant StreamingMutantCorruptReleasedPublish PublishedFullImageExact

"$ROOT/check-recovery.sh" "$TLA_TOOLS" mutants

echo "FORMAL_MUTANTS_PASS all deliberately broken protocols were rejected"
