#!/bin/sh
# Time an already committed edit through the one persistent build tree.
# The caller commits the changed input before submitting the queue job.
# The shared pipeline owns locking, step timing and failure propagation.
# usage: RUNG=configuration REV=commit edit_loop.sh TREE OUT
set -eu
if [ "$#" -ne 2 ]; then
  echo 'usage: RUNG=configuration REV=commit edit_loop.sh TREE OUT (commit the edit before submission)' >&2
  exit 2
fi
: "${RUNG:?set RUNG to the configuration being measured}"
tree=$1 out=$2
root=$(cd "$(dirname "$0")/../.." && pwd)
exec sh "$root/experiments/edit-loop/pipeline_run.sh" "$tree" "$out" native units export boot
