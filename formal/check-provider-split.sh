#!/bin/sh
# Positive, coverage, reachability, and premise-removal gates for ProviderSplit.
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
        "$@" -config "$cfg.cfg" ProviderSplit.tla)
}

run_check()
{
    run_tlc ProviderSplit
}

run_coverage()
{
    tmpdir_split=$(mktemp -d)
    log="$tmpdir_split/coverage.log"
    trap 'rm -rf -- "$tmpdir_split"' EXIT HUP INT TERM

    run_tlc ProviderSplit -coverage 1 >"$log" 2>&1
    cat "$log"

    for action in CombinedAppend PrepareSplit ReplaySplitDelta AcquireOld \
                  CompleteOld PublishPair WriterCommit ReaderApply \
                  FaultReader RecoverReaderOne ReadObserve RetireOld \
                  AcquireRole CompleteRole SealCheckpoint \
                  RejectInvalidRestore RejectTransitionInput \
                  RollbackPartialConversion ExecutePrivateConversion \
                  StageHotConversion BeginHotPublication \
                  RefreshHotPublication RollbackHotPublication \
                  RetireHotFailedIds CommitHotPublication \
                  CloseHotRetiredRoleFds \
                  RestoreTransition; do
        grep -E "^<${action} .*: [0-9]+:[1-9][0-9]*$" "$log" >/dev/null || {
            echo "provider-split action was not exercised: $action" >&2
            exit 1
        }
    done

    echo "PROVIDER_SPLIT_COVERAGE_PASS every canonical action was exercised"
    rm -rf -- "$tmpdir_split"
    trap - EXIT HUP INT TERM
}

require_false_witness()
{
    cfg=$1
    invariant=$2
    description=$3
    tmpdir_split=$4
    log="$tmpdir_split/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "provider-split witness was not reached: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "provider-split witness failed for the wrong reason: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "PROVIDER_SPLIT_WITNESS_REACHED $description ${states:-states=reported-in-trace}"
}

run_witness()
{
    tmpdir_split=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir_split"' EXIT HUP INT TERM

    require_false_witness ProviderSplitSuccessWitness \
        NoSuccessfulSplitWitness \
        "pair_published=1 post_split_write=1 reader_caught_up=1 predecessor_retired=1" \
        "$tmpdir_split"
    require_false_witness ProviderSplitRecoveryWitness \
        NoReaderRecoveryWitness \
        "writer_committed=1 reader_faulted=1 reader_rebuilt=1 writer_replays=0" \
        "$tmpdir_split"
    require_false_witness ProviderSplitConversionWitness \
        NoPrivateConversionWitness \
        "reader_partial_rollback=1 writer_partial_rollback=1 burned_pairs=2 alpha_exact=1 graph_epoch_unchanged=1 grants_staged=1" \
        "$tmpdir_split"
    require_false_witness ProviderSplitHotPublicationWitness \
        NoHotPublicationWitness \
        "precommit_rollback=1 failed_ids_retired=1 concurrent_delta=1 pair_consumed=1 atomic_epoch=1 old_roles_retired=1 new_dispatch=1" \
        "$tmpdir_split"
    require_false_witness ProviderSplitCheckpointWitness \
        NoCheckpointRestoreWitness \
        "checkpoint_sealed=1 old_roles_detached=1 fresh_pair_restored=1 post_restore_append=1" \
        "$tmpdir_split"
    require_false_witness ProviderSplitRejectedRestoreWitness \
        NoRejectedRestoreWitness \
        "invalid_record_rejected=1 route_closed=1 providers_live=0 state_unchanged=1" \
        "$tmpdir_split"
    require_false_witness ProviderSplitTransitionRejectWitness \
        NoTransitionRejectWitness \
        "bad_adapter_digest_rejected=1 unsigned_adapter_rejected=1 wrong_schema_rejected=1 authority_amplification_rejected=1 target_maps_mutated=0" \
        "$tmpdir_split"

    rm -rf -- "$tmpdir_split"
    trap - EXIT HUP INT TERM
}

run_mutant()
{
    cfg=$1
    invariant=$2
    tmpdir_split=$3
    log="$tmpdir_split/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "provider-split mutant unexpectedly passed: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "provider-split mutant failed for the wrong reason: $cfg (expected $invariant)" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "PROVIDER_SPLIT_MUTANT_CAUGHT name=$cfg invariant=$invariant ${states:-states=reported-in-trace}"
}

run_mutants()
{
    tmpdir_split=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir_split"' EXIT HUP INT TERM

    run_mutant ProviderSplitMutantPartialPublish AtomicPairPublication "$tmpdir_split"
    run_mutant ProviderSplitMutantOpenReadLag OpenReadCoherence "$tmpdir_split"
    run_mutant ProviderSplitMutantLostDelta DeltaExact "$tmpdir_split"
    run_mutant ProviderSplitMutantDuplicateReplay ReaderReplayExactlyOnce "$tmpdir_split"
    run_mutant ProviderSplitMutantReaderAppend RoleSeparation "$tmpdir_split"
    run_mutant ProviderSplitMutantWriterRead RoleSeparation "$tmpdir_split"
    run_mutant ProviderSplitMutantMixedEpoch SingleEpochRouting "$tmpdir_split"
    run_mutant ProviderSplitMutantWrongPredecessor SignedPairPredecessor "$tmpdir_split"
    run_mutant ProviderSplitMutantWriterReplay NoWriterReplayDuringReaderRecovery "$tmpdir_split"
    run_mutant ProviderSplitMutantRetireBeforeDrain RetirementAfterDrain "$tmpdir_split"
    run_mutant ProviderSplitMutantCheckpointBeforeDrain CheckpointClosesCalls "$tmpdir_split"
    run_mutant ProviderSplitMutantSealUnequal CorruptOrMixedRestoreIsAtomic "$tmpdir_split"
    run_mutant ProviderSplitMutantReopenCheckpoint CheckpointClosesCalls "$tmpdir_split"
    run_mutant ProviderSplitMutantCheckpointRoleLive NoProviderLiveWhileCheckpointed "$tmpdir_split"
    run_mutant ProviderSplitMutantRestoreOneRole RestoreUsesFreshRoleInstances "$tmpdir_split"
    run_mutant ProviderSplitMutantReuseCheckpoint CheckpointOneShot "$tmpdir_split"
    run_mutant ProviderSplitMutantResurrectE4 NoE4Resurrection "$tmpdir_split"
    run_mutant ProviderSplitMutantPublishUnvalidatedRestore CorruptOrMixedRestoreIsAtomic "$tmpdir_split"
    run_mutant ProviderSplitMutantAcceptCorruptRestore CorruptOrMixedRestoreIsAtomic "$tmpdir_split"
    run_mutant ProviderSplitMutantReuseRoleInstances RestoreUsesFreshRoleInstances "$tmpdir_split"
    run_mutant ProviderSplitMutantWrongAdapterDigest AdapterBindingExact "$tmpdir_split"
    run_mutant ProviderSplitMutantUnsignedAdapter AdapterBindingExact "$tmpdir_split"
    run_mutant ProviderSplitMutantWrongTargetSchema RestoreAdapterRefines "$tmpdir_split"
    run_mutant ProviderSplitMutantRestoreAuthorityAmplification RestoreAuthorityConserved "$tmpdir_split"
    run_mutant ProviderSplitMutantHotPartialPublish HotAtomicPairPublication "$tmpdir_split"
    run_mutant ProviderSplitMutantHotPublishWithoutRecheck HotPublicationRechecksExact "$tmpdir_split"
    run_mutant ProviderSplitMutantHotReopenBeforeCommit HotGateClosedBeforeCommit "$tmpdir_split"
    run_mutant ProviderSplitMutantHotRetireBeforeDrain HotRetirementAfterDrain "$tmpdir_split"
    run_mutant ProviderSplitMutantHotAuthorityAmplification RoleSeparation "$tmpdir_split"

    echo "PROVIDER_SPLIT_MUTANTS_PASS all twenty-nine removed premises were rejected"
    rm -rf -- "$tmpdir_split"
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
