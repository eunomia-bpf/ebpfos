#!/usr/bin/env bash
# eBPFOS supervisor: launch/continue the agent chain; never double-start.
# Model routes are tried in order (launch dying in the window = route down);
# the lock fd is closed in the child so grandchildren cannot hold it.
set -euo pipefail
STATE=/workspaces/.agent-state/ebpfos-supervisor
WORK=/workspaces/repository
MODELS=(spark-gateway/glm-5.3-flash-nvfp4-dflash2-200k spark-gateway/qwen3.8-27b-nvfp4-200k)
mkdir -p -- "$STATE/logs"
exec 9>"$STATE/supervisor.lock"
flock -n 9 || exit 0
pgrep -f "opencode ((run .* )?--dir |)$WORK" >/dev/null && exit 0
for M in "${MODELS[@]}"; do
  nohup setsid opencode run -c --auto --model "$M" --dir "$WORK" \
    "Continue the eBPFOS work: advance the highest open TODO in docs/implementation.md; commit and push each verified load-bearing step." \
    >>"$STATE/logs/supervisor-$(date +%s).log" 2>&1 </dev/null 9>&- &
  sleep 60; kill -0 "$!" 2>/dev/null && exit 0
done
exit 1
