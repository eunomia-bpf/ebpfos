#!/bin/sh
# Run tree targets from the one shared checkout and its kernel submodule.
# Operator, 2026-11-11 (highest priority): one kernel version, one worktree,
# one image and one base per Workspace; no new worktree, clone or snapshot.
# Commit before submitting: a tree job builds what the checkout holds when it
# starts. Nothing is locked here: producers rename their outputs into place.
# usage: [REV=commit] pipeline_run.sh TREE OUT [--function-events FILE] [TARGET...]  (REV is recorded;
# the targets default to boot, which reaches every stage)
set -eu
tree=$1
out=$2
shift 2
rung=${RUNG-}
jobs=${JOBS-16}
while [ "${1:-}" = --rung ] || [ "${1:-}" = --jobs ]; do
  case $1 in --rung) rung=$2;; --jobs) jobs=$2;; esac
  shift 2
done
function_events=
if [ "${1:-}" = --function-events ]; then
  function_events=$2
  shift 2
fi
# A command-line make variable expands dollars; retain the path as data.
function_events_make=$(printf '%s' "$function_events" | sed 's/\$/$$/g')
shared=/workspaces/repository


# No lock. Coordinator, 2026-11-14 (operator: "我们不应该有莫名其妙的锁吧?"): an
# exclusion exists only where two processes write the same file, and the answer there is
# write-to-a-temporary-name-then-rename, not a lease. Every producer here already does
# that through tools/aot/outputs.py, and installing a new image is that same rename after
# its boot passed, so a reader sees either the old or the new file and never half of one.
#
# The lease this replaces was worse than redundant: step_profile holds fd 9 for the whole
# job, so a subset that only reads units/ waited behind a 30-minute export (PID 627574,
# held from 09:17:44 on 2026-11-14; job 834 and every subset queued behind it). It is
# removed, and with it the PIPELINE_LOCKED_TREE signal, whose only consumer was
# kops.mk's --tree-lock-held (a probe that opens the same file again would wait on its own
# ancestor forever). LINK= is still accepted so existing job commands run unchanged.

mkdir -p "$tree/raw"
head=$(git -C "$shared" rev-parse HEAD)
case ${REV:-} in
  ''|main|origin/main) ;;
  *) git -C "$shared" merge-base --is-ancestor "$(git -C "$shared" rev-parse "$REV")" "$head" ||
       echo "pipeline: requested $REV is not contained in the checkout HEAD $head; building HEAD" >&2 ;;
esac
echo "pipeline at $(git -C "$shared" log --oneline -1), kernel at $(git -C "$shared/kernel" log --oneline -1)"
[ $# -gt 0 ] || set -- boot
cd "$shared"
# The build itself is tree.mk's `image` target, so this script carries no
# second copy of the step loop and no second copy of where step records land.
exec "${PYTHON:-python3}" -m tools.aot.step_profile record --steps "$*" "$out" -- \
  make -f "$shared/tools/aot/tree.mk" -C "$shared" T="$tree" OUT="$out" \
  RUNG="$rung" JOBS="$jobs" ${function_events:+"FUNCTION_EVENTS=$function_events_make"} IMAGE_TARGETS="$*" image
