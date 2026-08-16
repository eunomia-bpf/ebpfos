#!/bin/sh
# Positive, action-coverage, reachability, and premise-mutant gates.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
TLA_TOOLS=${1:-"$ROOT/../.build/tools/tla2tools.jar"}
MODE=${2:-check}
TLC_WORKERS=${TLC_WORKERS:-1}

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
    (
        state_dir=$(mktemp -d "${TMPDIR:-/tmp}/admission-tlc.XXXXXX")
        trap 'rm -rf -- "$state_dir"' EXIT HUP INT TERM
        cd "$ROOT"
        java -XX:+UseParallelGC -jar "$TLA_TOOLS" -workers "$TLC_WORKERS" \
            -metadir "$state_dir" "$@" -config "$cfg.cfg" Admission.tla
    )
}

run_check()
{
    run_tlc Admission
}

run_coverage()
{
    tmpdir_admission=$(mktemp -d "${TMPDIR:-/tmp}/admission-coverage.XXXXXX")
    log="$tmpdir_admission/coverage.log"
    trap 'rm -rf -- "$tmpdir_admission"' EXIT HUP INT TERM

    if ! run_tlc Admission -coverage 1 >"$log" 2>&1; then
        echo "canonical admission coverage run failed" >&2
        sed -n '1,400p' "$log" >&2
        exit 1
    fi
    grep -E 'Model checking completed|^[0-9]+ states generated|^The depth' \
        "$log"

    for action in LegacyBegin LegacyCommitBeforeActivation \
                  RemoveLegacyBinding ActivatePolicy \
                  LegacyCommitAfterActivation FileEnroll BeginSeal \
                  ConcurrentSealAttempt SealCopyoutSuccess SealCopyoutFault \
                  CloseSourceFds BeginOrdinary CloseClaimedGrant \
                  ReuseClosedGrantFd AbortOrdinary PublishOrdinary \
                  AcquireBeforeRotation RotatePolicy AcquireWhileDraining \
                  ExecuteAcquired BeginRecoveryPair RejectInvalidPair \
                  AttemptRotateWhileStaged AbortRecoveryBeforeArm \
                  AttemptOldArm ArmV2 RetryWaiting MarkRecoveryReady \
                  PublishE4 FailRecoveryAfterArm; do
        action_line=$(grep -E "^<${action} .*: [0-9]+:[1-9][0-9]*$" \
            "$log" | tail -n 1 || true)
        test -n "$action_line" || {
            echo "admission action was not exercised: $action" >&2
            exit 1
        }
        echo "$action_line"
    done

    echo "ADMISSION_COVERAGE_PASS every required canonical admission action was exercised"
    rm -rf -- "$tmpdir_admission"
    trap - EXIT HUP INT TERM
}

require_false_witness()
{
    cfg=$1
    invariant=$2
    description=$3
    tmpdir_admission=$4
    log="$tmpdir_admission/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "admission witness was not reached: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "admission witness failed for the wrong reason: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "ADMISSION_WITNESS_REACHED $description ${states:-states=reported-in-trace}"
}

run_witnesses()
{
    tmpdir_admission=$(mktemp -d "${TMPDIR:-/tmp}/admission-witness.XXXXXX")
    trap 'rm -rf -- "$tmpdir_admission"' EXIT HUP INT TERM

    require_false_witness AdmissionOrdinaryWitness NoOrdinaryWitness \
        "managed_native_to_v1_to_v2 source_fds_closed=1" \
        "$tmpdir_admission"
    require_false_witness AdmissionRecoveryWitness NoRecoveryRotationWitness \
        "drain_wait_retry=1 recovery_pair=1 e3_to_ready_e4=1" \
        "$tmpdir_admission"
    require_false_witness AdmissionRollbackWitness NoRollbackAndLegacyWitness \
        "legacy_straddle_rejected=1 seal_copyout_rollback=exact" \
        "$tmpdir_admission"
    require_false_witness AdmissionStaleWitness NoStaleWitness \
        "fresh_old_generation_becomes_effectively_stale=1" \
        "$tmpdir_admission"
    require_false_witness AdmissionFdWitness NoFdLifetimeWitness \
        "source_and_grant_fds_closed_reused_txn_ref_stable=1" \
        "$tmpdir_admission"

    rm -rf -- "$tmpdir_admission"
    trap - EXIT HUP INT TERM
}

run_mutant()
{
    cfg=$1
    invariant=$2
    tmpdir_admission=$3
    log="$tmpdir_admission/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "admission mutant unexpectedly passed: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "admission mutant failed for the wrong reason: $cfg (expected $invariant)" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "ADMISSION_MUTANT_CAUGHT name=$cfg invariant=$invariant ${states:-states=reported-in-trace}"
}

run_mutants()
{
    tmpdir_admission=$(mktemp -d "${TMPDIR:-/tmp}/admission-mutants.XXXXXX")
    trap 'rm -rf -- "$tmpdir_admission"' EXIT HUP INT TERM

    run_mutant AdmissionMutantUntrustedRoot PolicyChainTrusted "$tmpdir_admission"
    run_mutant AdmissionMutantWrongRealm PolicyChainTrusted "$tmpdir_admission"
    run_mutant AdmissionMutantPolicyRollback PolicyChainTrusted "$tmpdir_admission"
    run_mutant AdmissionMutantWrongPrevious PolicyChainTrusted "$tmpdir_admission"
    run_mutant AdmissionMutantActivateWithLegacy CompleteMediation "$tmpdir_admission"
    run_mutant AdmissionMutantFakeNative ManagedNativeIdentity "$tmpdir_admission"
    run_mutant AdmissionMutantUnadmittedPublish PublishedBindingsAdmitted "$tmpdir_admission"
    run_mutant AdmissionMutantCopyoutOrphan SealRollbackExact "$tmpdir_admission"
    run_mutant AdmissionMutantSealWithoutReservation SealRollbackExact "$tmpdir_admission"
    run_mutant AdmissionMutantOwnerMismatch OwnerIdentity "$tmpdir_admission"
    run_mutant AdmissionMutantSealStalePolicy GrantPolicyAtSeal "$tmpdir_admission"
    run_mutant AdmissionMutantWrongProgramDigest ArtifactIdentity "$tmpdir_admission"
    run_mutant AdmissionMutantWrongMapDigest ArtifactIdentity "$tmpdir_admission"
    run_mutant AdmissionMutantWrongContractDigest ArtifactIdentity "$tmpdir_admission"
    run_mutant AdmissionMutantAuthorityAmplification AuthorityNonAmplification "$tmpdir_admission"
    run_mutant AdmissionMutantOrdinaryNonatomicClaim OrdinaryClaimAtomic "$tmpdir_admission"
    run_mutant AdmissionMutantWrongPredecessor ExactPredecessor "$tmpdir_admission"
    run_mutant AdmissionMutantStaleClaim StaleNeverClaimed "$tmpdir_admission"
    run_mutant AdmissionMutantPairPartial RecoveryPairAtomic "$tmpdir_admission"
    run_mutant AdmissionMutantPairBadChain RecoveryChainExact "$tmpdir_admission"
    run_mutant AdmissionMutantDrainingExecute DrainAcquireSafety "$tmpdir_admission"
    run_mutant AdmissionMutantWaitHoldsGate WaitersDropGate "$tmpdir_admission"
    run_mutant AdmissionMutantLegacyCommit CompleteMediation "$tmpdir_admission"
    run_mutant AdmissionMutantArmCopyout ArmInputOnly "$tmpdir_admission"
    run_mutant AdmissionMutantOldArmPublish ArmInputOnly "$tmpdir_admission"
    run_mutant AdmissionMutantRotateWhileStaged StagedPolicyCurrent "$tmpdir_admission"
    run_mutant AdmissionMutantContentGrantConfusion ContentAndGrantSeparate "$tmpdir_admission"
    run_mutant AdmissionMutantFdRebind TxnReferenceStable "$tmpdir_admission"
    run_mutant AdmissionMutantPublishUnreadyE4 RecoveryReadyBeforePublish "$tmpdir_admission"
    run_mutant AdmissionMutantDoubleConsume OneShotGrant "$tmpdir_admission"

    echo "ADMISSION_MUTANTS_PASS all deliberately broken admission premises were rejected"
    rm -rf -- "$tmpdir_admission"
    trap - EXIT HUP INT TERM
}

case "$MODE" in
check)
    run_check
    ;;
coverage)
    run_coverage
    ;;
witness|witnesses)
    run_witnesses
    ;;
mutants)
    run_mutants
    ;;
all)
    run_check
    run_coverage
    run_witnesses
    run_mutants
    ;;
*)
    echo "usage: $0 [tla2tools.jar] [check|coverage|witness|mutants|all]" >&2
    exit 2
    ;;
esac
