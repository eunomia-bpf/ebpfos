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
# The targets are everything after TREE and OUT. Read them here, without
# consuming the positional parameters, because the lock decision below depends
# on them and the rest of the script still expects TREE OUT [TARGET...].
if [ $# -le 2 ]; then
  requested=boot
else
  requested=''
  index=0
  for target in "$@"; do
    index=$((index + 1))
    if [ "$index" -gt 2 ]; then
      requested="$requested $target"
    fi
  done
  requested=${requested# }
fi

# Read-only jobs take the lock shared and writers take it exclusive. That lets
# several readers run at once; it does NOT let a reader proceed during a rebuild
# - an flock -s holder still blocks an flock -x writer, which is the exclusion
# that keeps a rebuild from racing a census.
#
# The lock follows the targets (coordinator, 2026-11-14: "the shared tree lock
# has no caller yet; make pipeline_run.sh choose the lock from the targets
# itself"), so no lane has to remember a flag.
#
# A name is not evidence (KOPS, 2026-11-14). Checked the recipes rather than
# their names, and every one that looked read-only writes canonical inputs:
#   verified-census        depends on verified-inputs, which runs $(MAKE) to
#                          produce native.btf, image_export and pools.json;
#   verified-field-subset  calls prepare() into tree/inputs/prepared;
#   kops-subset            passes --assembly-reprepare when KOPS_REPREPARE is
#                          set, which also calls prepare() there.
# So no target is marked read-only here: the list stays empty, everything takes
# the exclusive lock, and a lane that knows its run only reads retained inputs
# says so with LINK=shared. That keeps the earlier explicit mode reachable while
# removing the guess - two such writers can no longer be let in together.
readonly_targets=''
shared_only=yes
for target in $requested; do
  case " $readonly_targets " in
    *" $target "*) ;;
    *) shared_only=no ;;
  esac
done
exec 9> "$tree/.lock"
if [ "${LINK:-}" = exclusive ]; then
  shared_only=no
elif [ "${LINK:-}" = shared ]; then
  shared_only=yes
fi
if [ "$shared_only" = yes ]; then
  flock -s 9
else
  flock 9
fi
# Export the locked tree AFTER the lock is held, so a step can tell that its
# ancestor already owns the lease. A child cannot simply reuse fd 9: step_profile
# closes inherited descriptors in the child it starts. A probe that opens the
# same file again would wait on its own ancestor forever, because flock on a
# distinct open description conflicts even within one process tree. The name is
# KOPS's, so the recipe's conditional and this export cannot drift apart
# (KOPS, 2026-11-14, repo commit 9b3382c93d).
PIPELINE_LOCKED_TREE=$tree
export PIPELINE_LOCKED_TREE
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
