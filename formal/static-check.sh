#!/bin/sh
# This is a structural fallback, not a TLA+ parser or model checker.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
SPEC="$ROOT/EpochReplace.tla"
CFG="$ROOT/EpochReplace.cfg"

test -s "$SPEC"
test -s "$CFG"
grep -q '^Init ==' "$SPEC"
grep -q '^Next ==' "$SPEC"
grep -q '^Spec ==' "$SPEC"
grep -q '^SPECIFICATION Spec$' "$CFG"
grep -q '^AbstractCounterSpec ==' "$SPEC"
grep -q '^PROPERTY AbstractCounterSpec$' "$CFG"

awk '/^INVARIANT / { print $2 }' "$CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$SPEC" || {
        echo "missing invariant definition: $invariant" >&2
        exit 1
    }
done

for action in Invoke CommitActive BeginReplace ReplayOne FreezeFrontier \
              CommitReplacement PrepareFault CandidateCallFault \
              RollbackFreshEpoch; do
    grep -q "^${action}" "$SPEC" || {
        echo "missing action: $action" >&2
        exit 1
    }
done

grep -q 'CandidateCallFault(c)' "$SPEC"
grep -q 'epochHistory.*Append' "$SPEC" || {
    echo "fresh-epoch witness not found" >&2
    exit 1
}
grep -q 'CandidateRights.*\\subseteq.*capRights' "$SPEC"

echo "STATIC_CHECK_PASS files, configured invariants, and required actions present"
echo "STATIC_CHECK_LIMITATION no TLA+ parsing or state-space exploration performed"
