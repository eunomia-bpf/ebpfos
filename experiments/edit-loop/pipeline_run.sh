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
stamp=$(date -u +%Y%m%dT%H%M%SZ)
exec 9> "$tree/.lock"
flock 9
mkdir -p "$tree/raw"
# REV=origin/main names the remote main when the job starts, which a
# queued job reaches only after a fetch.
case ${REV:-main} in origin/*) git -C "$shared" fetch -q origin ;; esac
if [ ! -d "$pipeline" ]; then
  git -C "$shared" worktree add -q --detach "$pipeline" "${REV:-main}"
fi
# The kernel checkout is the submodule's own worktree at the recorded commit.
# An earlier link moves aside first, since git refuses a link at a submodule
# path; nothing is deleted.
if [ -L "$pipeline/kernel" ]; then
  mv "$pipeline/kernel" "$tree/raw/pipeline-kernel-before.$stamp"
fi
if ! git -C "$pipeline" diff --quiet -- . ':!kernel'; then
  # A run writes its reports into this checkout (docs/function-status.md).
  # They are kept as a diff in raw before the checkout moves.
  git -C "$pipeline" diff -- . ':!kernel' > "$tree/raw/pipeline-local.$stamp.diff"
fi
git -C "$pipeline" checkout -q -f --detach "$(git -C "$shared" rev-parse "${REV:-main}")"
kernel=$(git -C "$pipeline" rev-parse HEAD:kernel)
if [ ! -e "$pipeline/kernel/.git" ]; then
  # An empty submodule folder moves aside as well.
  if [ -e "$pipeline/kernel" ]; then
    mv "$pipeline/kernel" "$tree/raw/pipeline-kernel-folder.$stamp"
  fi
  git -C "$shared/kernel" worktree add -q --detach "$pipeline/kernel" "$kernel"
fi
git -C "$pipeline/kernel" checkout -q --detach "$kernel"
echo "pipeline at $(git -C "$pipeline" log --oneline -1), kernel at $(git -C "$pipeline/kernel" log --oneline -1)"
out=$2
shift 2
[ $# -gt 0 ] || set -- boot
exec sh "$pipeline/experiments/edit-loop/tree_steps.sh" "$tree" "$out" "$@"
