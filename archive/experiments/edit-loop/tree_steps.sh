#!/bin/sh
# Run tree targets in order and time each one (docs/design/engineering.md,
# "Three minutes from edit to boot"). Stops at the first failing target.
# usage: tree_steps.sh TREE OUT [--function-events FILE] TARGET...
set -u
tree=$1 out=$2
shift 2
function_events=
if [ "${1:-}" = --function-events ]; then
  function_events=$2
  shift 2
fi
function_events_make=$(printf '%s' "$function_events" | sed 's/\$/$$/g')
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
mkdir -p "$out"
# A sampler records the host's CPU counters every 5 s next to the step times, so
# a step's wall time can be set against the CPU time it used (tools.aot.step_profile).
( while :; do echo "$(date +%s) $(head -n 1 /proc/stat)" >> "$out/cpu.log"; sleep 5; done ) &
sampler=$!
trap 'kill $sampler 2>/dev/null' EXIT
run_steps() {
for target in "$@"; do
  start=$(date +%s)
  echo "target=$target start=$start" >> "$out/$target.log"
  # EXPORT_JOBS narrows the export width on a busy host; empty keeps the
  # exporter's own memory-derived choice.
  # EXTRA_CONFIG carries a Kconfig fragment merged after the rung's own, so a
  # variant build (the per-object publication: CONFIG_EBPFOS_AUTOBIND=n) keeps
  # the rung's identity instead of needing a seventh level.
  # RUNG and JOBS are forwarded because this is a shell script, not a recursive
  # make: an outer `make ... RUNG=02-network image` leaves RUNG as a make
  # variable that never reaches the inner make's environment, so a rung switch
  # through the image target would otherwise build the tree's current rung.
  make -f tools/aot/tree.mk T="$tree" ${RUNG:+RUNG=$RUNG} ${JOBS:+JOBS=$JOBS} \
    ${EXPORT_JOBS:+EXPORT_JOBS=$EXPORT_JOBS} \
    ${EXTRA_CONFIG:+EXTRA_CONFIG=$EXTRA_CONFIG} \
    ${function_events:+"FUNCTION_EVENTS=$function_events_make"} "$target" >> "$out/$target.log" 2>&1
  rc=$?
  echo "$target rc=$rc seconds=$(( $(date +%s) - start )) start=$start" | tee -a "$out/times.txt"
  [ $rc -eq 0 ] || exit $rc
done
}
# Parse the invocation and exit together before a long step. The shared
# script may change while it runs; never resume reading its changed tail.
run_steps "$@"; exit $?
