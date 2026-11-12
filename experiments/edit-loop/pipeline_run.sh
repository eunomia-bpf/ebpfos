#!/bin/sh
# Run tree targets from the one shared checkout and its kernel submodule.
# Operator, 2026-11-11 (highest priority): one kernel version, one worktree,
# one image and one base per Workspace; no new worktree, clone or snapshot.
# Commit before submitting: a tree job builds what the checkout holds when it
# starts. One job at a time holds TREE/.lock.
# usage: [REV=commit] pipeline_run.sh TREE OUT [TARGET...]  (REV is recorded;
# the targets default to boot, which reaches every stage)
set -eu
tree=$1
shared=/workspaces/repository
exec 9> "$tree/.lock"
flock 9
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
