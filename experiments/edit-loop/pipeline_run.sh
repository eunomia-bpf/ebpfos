#!/bin/sh
# Run tree targets from the one shared checkout and its kernel submodule.
# Operator, 2026-11-11 (highest priority): one kernel version, one worktree,
# one image and one base per Workspace; no new worktree, clone or snapshot.
# Commit before submitting: a tree job builds what the checkout holds when it
# starts. TREE/.lock serialises writers; read-only targets share it.
# usage: [REV=commit] pipeline_run.sh TREE OUT [TARGET...]  (REV is recorded;
# the targets default to boot, which reaches every stage)
set -eu
tree=$1
shared=/workspaces/repository
# Read-only jobs take the lock shared and writers take it exclusive. That lets
# several readers run at once; it does NOT let a reader proceed during a rebuild
# - an flock -s holder still blocks an flock -x writer, which is the exclusion
# that keeps a rebuild from racing a census. A target list cannot decide which
# a job needs: kops-subset writes inputs/prepared when KOPS_REPREPARE is set and
# only reads it otherwise, so the caller states what it knows with LINK=shared
# and everything else takes the exclusive lock.
readonly_targets=${READ_ONLY_TARGETS:-}
exec 9> "$tree/.lock"
if [ "${LINK:-exclusive}" = shared ] || [ -n "$readonly_targets" ]; then
  flock -s 9
else
  flock 9
fi
mkdir -p "$tree/raw"
head=$(git -C "$shared" rev-parse HEAD)
case ${REV:-} in
  ''|main|origin/main) ;;
  *) git -C "$shared" merge-base --is-ancestor "$(git -C "$shared" rev-parse "$REV")" "$head" ||
       echo "pipeline: requested $REV is not contained in the checkout HEAD $head; building HEAD" >&2 ;;
esac
echo "pipeline at $(git -C "$shared" log --oneline -1), kernel at $(git -C "$shared/kernel" log --oneline -1)"
out=$2
shift 2
[ $# -gt 0 ] || set -- boot
exec "${PYTHON:-python3}" -m tools.aot.step_profile record "$out" -- \
  sh "$shared/experiments/edit-loop/tree_steps.sh" "$tree" "$out" "$@"
