#!/bin/sh
# Compatibility arguments; the retired target loop is in archive/experiments/edit-loop.
exec sh "$([ -f "$(dirname -- "$0")/pipeline_run.sh" ] && echo "$(dirname -- "$0")/pipeline_run.sh" || { [ -f tools/aot/pipeline_run.sh ] && echo tools/aot/pipeline_run.sh || echo /workspaces/repository/tools/aot/pipeline_run.sh; })" "$@"
