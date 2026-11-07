#!/bin/sh
# Run tree targets with committed pipeline code and a committed kernel. Lanes
# edit the shared checkout in place; a tree job imports its tools from
# TREE/pipeline, a worktree moved to REV when the job starts, and builds the
# kernel commit REV records, from TREE/pipeline/kernel, a worktree of the
# kernel repository (audit 2026-11-07 F04, F19). An edit in progress never
# reaches a running job. One job at a time holds TREE/.lock.
# usage: [REV=commit] pipeline_run.sh TREE OUT [TARGET...]  (REV defaults to
# main; the targets default to boot, which reaches every stage)
set -eu
tree=$1
shared=/workspaces/repository
pipeline=$tree/pipeline
exec 9> "$tree/.lock"
flock 9
if [ ! -d "$pipeline" ]; then
  git -C "$shared" worktree add -q --detach "$pipeline" "${REV:-main}"
fi
if ! git -C "$pipeline" diff --quiet; then
  # A run writes its reports into this checkout (docs/function-status.md).
  # They are kept as a diff in raw before the checkout moves.
  mkdir -p "$tree/raw"
  git -C "$pipeline" diff > "$tree/raw/pipeline-local.$(date -u +%Y%m%dT%H%M%SZ).diff"
fi
git -C "$pipeline" checkout -q -f --detach "$(git -C "$shared" rev-parse "${REV:-main}")"
kernel=$(git -C "$pipeline" rev-parse HEAD:kernel)
if [ -L "$pipeline/kernel" ] || [ ! -e "$pipeline/kernel/.git" ]; then
  # The kernel checkout is the submodule's own worktree at the recorded commit.
  # The earlier link or empty submodule folder moves aside; nothing is deleted.
  mkdir -p "$tree/raw"
  [ -e "$pipeline/kernel" ] || [ -L "$pipeline/kernel" ] && \
    mv "$pipeline/kernel" "$tree/raw/pipeline-kernel-before.$(date -u +%Y%m%dT%H%M%SZ)"
  git -C "$shared/kernel" worktree add -q --detach "$pipeline/kernel" "$kernel"
fi
git -C "$pipeline/kernel" checkout -q --detach "$kernel"
echo "pipeline at $(git -C "$pipeline" log --oneline -1), kernel at $(git -C "$pipeline/kernel" log --oneline -1)"
out=$2
shift 2
[ $# -gt 0 ] || set -- boot
exec sh "$pipeline/experiments/edit-loop/tree_steps.sh" "$tree" "$out" "$@"
