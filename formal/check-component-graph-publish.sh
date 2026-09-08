#!/bin/sh
# Positive, coverage, witness, and premise-removal gates for the shared core.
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
    (cd "$ROOT" && "$ROOT/run-tlc.sh" "$TLA_TOOLS" \
        "$@" -config "$cfg.cfg" \
        ComponentGraphPublish.tla)
}

require_violation()
{
    cfg=$1
    invariant=$2
    label=$3
    tmpdir=$4
    log="$tmpdir/$cfg.log"

    if run_tlc "$cfg" >"$log" 2>&1; then
        echo "component-graph gate did not reach $label: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    fi
    grep -F "Invariant $invariant is violated." "$log" >/dev/null || {
        echo "component-graph gate failed for the wrong reason: $cfg" >&2
        sed -n '1,260p' "$log" >&2
        exit 1
    }
    states=$(sed -n 's/^\([0-9][0-9]* states generated.*\)$/\1/p' \
        "$log" | tail -n 1)
    echo "COMPONENT_GRAPH_GATE_PASS name=$label ${states:-states=reported-in-trace}"
}

run_check()
{
    run_tlc ComponentGraphPublish
}

run_coverage()
{
    tmpdir=$(mktemp -d)
    log="$tmpdir/coverage.log"
    trap 'rm -rf -- "$tmpdir"' EXIT HUP INT TERM
    run_tlc ComponentGraphPublish -coverage 1 >"$log" 2>&1
    cat "$log"
    for action in Stage Acquire Complete BeginPublication RefreshAndRecheck \
                  CommitPublication RollbackPublication \
                  CloseFailedCandidateIds CloseRetiredOldIds; do
        grep -E "^<${action} .*: [0-9]+:[1-9][0-9]*$" "$log" >/dev/null || {
            echo "component-graph action was not exercised: $action" >&2
            exit 1
        }
    done
    echo "COMPONENT_GRAPH_COVERAGE_PASS every canonical action was exercised"
    rm -rf -- "$tmpdir"
    trap - EXIT HUP INT TERM
}

run_witnesses()
{
    tmpdir=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir"' EXIT HUP INT TERM
    require_violation ComponentGraphPublishCommitWitness NoCommitWitness \
        "all_roles_committed_old_ids_closed_new_epoch_call_completed" "$tmpdir"
    require_violation ComponentGraphPublishRollbackWitness NoRollbackWitness \
        "early_burn_graph_exact_gate_reopened_completed_call_recorded_candidate_ids_closed" "$tmpdir"
    require_violation ComponentGraphPublishRollbackContinuityWitness NoRollbackContinuityWitness \
        "new_call_acquired_after_rollback_completed_on_old_graph" "$tmpdir"
    rm -rf -- "$tmpdir"
    trap - EXIT HUP INT TERM
}

run_mutants()
{
    tmpdir=$(mktemp -d)
    trap 'rm -rf -- "$tmpdir"' EXIT HUP INT TERM
    require_violation ComponentGraphPublishMutantPartial \
        AtomicAllRolePublication "partial_role_publish_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantMixedEpoch \
        NoMixedRoleEpoch "mixed_role_epoch_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantAuthority \
        AuthorityUnionDoesNotGrow "authority_amplification_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantType \
        TypedBindings "role_contract_interface_mismatch_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantNoRecheck \
        PublicationRechecksExact "commit_without_recheck_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantReopen \
        GateClosedBeforeCommit "precommit_reopen_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantRetire \
        RetirementAfterQuiescence "retire_before_drain_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantGrant \
        GrantLifecycleCoupled "partial_grant_consume_rejected" "$tmpdir"
    require_violation ComponentGraphPublishMutantRollback \
        RollbackIsExact "rollback_graph_mutation_rejected" "$tmpdir"
    echo "COMPONENT_GRAPH_MUTANTS_PASS all nine removed premises were rejected"
    rm -rf -- "$tmpdir"
    trap - EXIT HUP INT TERM
}

case "$MODE" in
check) run_check ;;
coverage) run_coverage ;;
witness) run_witnesses ;;
mutants) run_mutants ;;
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
