#!/bin/sh
# Run tree targets with the committed pipeline code. Lanes edit the shared
# checkout in place; a tree job imports its tools from TREE/pipeline, a
# worktree moved to the shared repository's main when the job starts, so an
# edit in progress never reaches a running job (tree run 512 of 2026-11-07
# failed importing a half-edited tools/kvm_guest). One job at a time holds
# TREE/.lock.
# usage: [REV=commit] pipeline_run.sh TREE OUT TARGET...  (REV defaults to main)
set -eu
tree=$1
shared=/workspaces/repository
pipeline=$tree/pipeline
exec 9> "$tree/.lock"
flock 9
if [ ! -d "$pipeline" ]; then
  git -C "$shared" worktree add -q --detach "$pipeline" main
  # The kernel is the shared submodule checkout; sync copies its changes.
  rmdir "$pipeline/kernel"
  ln -s "$shared/kernel" "$pipeline/kernel"
fi
git -C "$pipeline" checkout -q --detach "$(git -C "$shared" rev-parse "${REV:-main}")"
echo "pipeline at $(git -C "$pipeline" log --oneline -1)"
exec sh "$pipeline/experiments/edit-loop/tree_steps.sh" "$@"
