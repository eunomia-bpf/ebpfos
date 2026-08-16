#!/usr/bin/env bash
set -euo pipefail

state_dir=${HOME}/.agentsight/devcontainer
endpoint=${EBPFOS_AGENTSIGHT_ENDPOINT:-http://127.0.0.1:7395}
mkdir -p "${state_dir}"
chmod 700 "${state_dir}"

start_process() {
  local name=$1
  shift
  local pid_file="${state_dir}/${name}.pid"
  local log_file="${state_dir}/${name}.log"
  if [[ -f ${pid_file} ]]; then
    local old_pid
    old_pid=$(<"${pid_file}")
    if [[ ${old_pid} =~ ^[0-9]+$ ]] \
      && kill -0 "${old_pid}" 2>/dev/null \
      && [[ -r /proc/${old_pid}/cmdline ]] \
      && grep -aq agentsight "/proc/${old_pid}/cmdline" \
      && grep -aq "${name}" "/proc/${old_pid}/cmdline"; then
      return
    fi
  fi
  umask 077
  nohup "$@" >"${log_file}" 2>&1 </dev/null &
  printf '%s\n' "$!" >"${pid_file}"
}

start_process monitor agentsight monitor
start_process bind agentsight bind \
  --listen 0.0.0.0 \
  --server-port 7395 \
  --endpoint "${endpoint}" \
  --app-url https://app.agentsight.us/ \
  --no-open

sleep 0.2
if ! kill -0 "$(<"${state_dir}/bind.pid")" 2>/dev/null; then
  echo "AgentSight bind failed; see ${state_dir}/bind.log" >&2
  exit 1
fi
echo "AgentSight container node is running; the private binding URL is in ${state_dir}/bind.log"
