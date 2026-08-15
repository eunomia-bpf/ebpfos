#!/bin/sh
# Positive, coverage, reachability, and negative gates for RecoveryAdmission.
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
        "$@" -config "$cfg.cfg" RecoveryAdmission.tla)
}

run_check()
{
    run_tlc RecoveryAdmission
}

run_coverage()
{
    tmpdir_recovery=$(mktemp -d)
    log="$tmpdir_recovery/coverage.log"
    trap 'rm -rf -- "$tmpdir_recovery"' EXIT HUP INT TERM

    run_tlc RecoveryAdmission -coverage 1 >"$log" 2>&1
    cat "$log"

    for action in PrepareRecovery PublishRecoverableE3 AcquireBeforeMarker \
                  AcquireBetweenMutationAndFence EnterE3Mutex CommitE3 \
                  BackpressureOnFull ReleaseToken FaultPrivateMutation \
                  OpenRaceWindow FenceAdmissions DrainTokens BeginE4Rebuild \
                  ReplayOneDelta MarkE4Ready PublishE4 AcquireRetry \
                  EnterRetryMutex CommitRetry; do
        grep -E "^<${action} .*: [0-9]+:[1-9][0-9]*$" "$log" >/dev/null || {
            echo "recovery action was not exercised: $action" >&2
            exit 1
        }
    done

    echo "RECOVERY_COVERAGE_PASS every canonical recovery action was exercised"
    rm -rf -- "$tmpdir_recovery"
    trap - EXIT HUP INT TERM
}

require_false_witness()
{
    cfg=$1
    invariant=$2
    description=$3
    tmpdir_recovery=$4
    log="$tmpdir_recovery/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "recovery witness was not reached: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "recovery witness failed for the wrong reason: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "RECOVERY_WITNESS_REACHED $description ${states:-states=reported-in-trace}"
}

run_witness()
{
    tmpdir_recovery=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir_recovery"' EXIT HUP INT TERM

    require_false_witness RecoveryAdmissionRaceWitness \
        NoRaceAdmissionWitness \
        "marker_before_race=1 between_acquire=1 fence_after_window=1" \
        "$tmpdir_recovery"
    require_false_witness RecoveryAdmissionFullWitness \
        NoFullRecoveryWitness \
        "full_delta=2 race_token_backpressured=1 fresh_e4=1 same_invocation_retry=1" \
        "$tmpdir_recovery"

    rm -rf -- "$tmpdir_recovery"
    trap - EXIT HUP INT TERM
}

run_mutant()
{
    cfg=$1
    invariant=$2
    tmpdir_recovery=$3
    log="$tmpdir_recovery/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "recovery mutant unexpectedly passed: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "recovery mutant failed for the wrong reason: $cfg (expected $invariant)" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "RECOVERY_MUTANT_CAUGHT name=$cfg invariant=$invariant ${states:-states=reported-in-trace}"
}

run_mutants()
{
    tmpdir_recovery=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir_recovery"' EXIT HUP INT TERM

    run_mutant RecoveryMutantFenceBeforeRace ForensicRaceOrdering "$tmpdir_recovery"
    run_mutant RecoveryMutantPostFenceAcquire AdmissionFence "$tmpdir_recovery"
    run_mutant RecoveryMutantMutableBase CanonicalBaseImmutable "$tmpdir_recovery"
    run_mutant RecoveryMutantLostDelta DeltaCommitExact "$tmpdir_recovery"
    run_mutant RecoveryMutantReorderedDelta DeltaCommitExact "$tmpdir_recovery"
    run_mutant RecoveryMutantPublishUnpreparedE4 PublicationRequiresPreparedE4 "$tmpdir_recovery"
    run_mutant RecoveryMutantStaleEpoch FreshEpochPublication "$tmpdir_recovery"
    run_mutant RecoveryMutantFaultAttemptCommitted FaultAttemptNeverCommits "$tmpdir_recovery"
    run_mutant RecoveryMutantDoubleRetry RetryExactlyOnce "$tmpdir_recovery"
    run_mutant RecoveryMutantCapacityOverflow BoundedLogBackpressure "$tmpdir_recovery"

    echo "RECOVERY_MUTANTS_PASS all deliberately broken recovery protocols were rejected"
    rm -rf -- "$tmpdir_recovery"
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
mutants)
    run_mutants
    ;;
all)
    run_check
    run_coverage
    run_witness
    run_mutants
    ;;
*)
    echo "usage: $0 [tla2tools.jar] [check|coverage|witness|mutants|all]" >&2
    exit 2
    ;;
esac
