#!/usr/bin/env bash
set -euo pipefail

container=${EBPFOS_DEVCONTAINER:-ebpfos-state-devcontainer-dev-1}
workspace=${EBPFOS_WORKSPACE:-/home/will/workspace/ebpfos}
goal=${EBPFOS_GOAL_FILE:-${workspace}/docs/research/whole-os-goal.md}

[[ ${workspace} == /home/will/workspace/ebpfos ]] || {
  echo "refusing unexpected workspace: ${workspace}" >&2
  exit 2
}
[[ -r ${goal} ]] || { echo "missing goal: ${goal}" >&2; exit 2; }
[[ $(docker inspect --format '{{.State.Running}}' "${container}") == true ]] || {
  echo "container is not running: ${container}" >&2
  exit 1
}

exec docker exec -i \
  --user vscode \
  --workdir /workspaces/ebpfos \
  --env HOME=/home/vscode \
  --env CODEX_HOME=/home/vscode/.codex \
  "${container}" \
  codex exec resume --last \
    -c 'model_reasoning_effort="xhigh"' \
    --dangerously-bypass-approvals-and-sandbox \
    - <"${goal}"
