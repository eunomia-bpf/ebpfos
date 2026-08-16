#!/usr/bin/env bash
# Build an immutable eBPFOS dev image with project-scoped assistant history but no auth.
set -euo pipefail

root_dir=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
registry=${EBPFOS_REGISTRY:-100.119.56.45:30500}
repository=${EBPFOS_IMAGE_REPOSITORY:-ebpfos/devcontainer}
primary_home=${EBPFOS_PRIMARY_CODEX_HOME:-"${HOME}/.local/share/ebpfos-devcontainer/codex"}
imported_home=${EBPFOS_IMPORTED_CODEX_HOME:-}
agentsight_binary=${EBPFOS_AGENTSIGHT_BINARY:?set EBPFOS_AGENTSIGHT_BINARY to the container-bridge AgentSight binary}
devcontainer_cli_version=${EBPFOS_DEVCONTAINER_CLI_VERSION:-0.80.1}
source_revision=$(git -C "${root_dir}" rev-parse HEAD)
state_revision=${EBPFOS_STATE_REVISION:-"$(date -u +%Y%m%dT%H%M%SZ)-${source_revision:0:12}"}
base_image="${registry}/${repository}:base-${source_revision:0:12}"
state_image="${registry}/${repository}:state-${state_revision}"

if [[ ! ${state_revision} =~ ^[A-Za-z0-9_.-]+$ ]]; then
  echo "invalid state revision: ${state_revision}" >&2
  exit 2
fi
if [[ ${registry} == *$'\n'* || ${registry} == *"'"* \
   || ${repository} == *$'\n'* || ${repository} == *"'"* ]]; then
  echo "registry and repository must not contain quotes or newlines" >&2
  exit 2
fi
stage=$(mktemp -d)

cleanup() {
  rm -rf -- "${stage}"
}
trap cleanup EXIT

test -d "${primary_home}"
test -x "${agentsight_binary}"
mkdir -p "${stage}/codex-home"

copy_sanitized() {
  local source=$1
  local destination=$2
  rsync -a \
    --exclude='/auth.json' \
    --exclude='/auth.json.*' \
    --exclude='/credentials.json' \
    --exclude='/*.pem' \
    --exclude='/*.key' \
    "${source}/" "${destination}/"
}

copy_sanitized "${primary_home}" "${stage}/codex-home"
mkdir -p "${stage}/codex-home/.imports/primary"
copy_sanitized "${primary_home}" "${stage}/codex-home/.imports/primary"
primary_sessions=$(find "${primary_home}/sessions" -type f -name '*.jsonl' 2>/dev/null | wc -l)
imported_sessions=0
if [[ -n ${imported_home} ]]; then
  test -d "${imported_home}"
  mkdir -p "${stage}/imported" "${stage}/codex-home/.imports/secondary"
  copy_sanitized "${imported_home}" "${stage}/imported"
  copy_sanitized "${stage}/imported" "${stage}/codex-home/.imports/secondary"
  rsync -a --ignore-existing "${stage}/imported/" "${stage}/codex-home/"
  imported_sessions=$(find "${imported_home}/sessions" -type f -name '*.jsonl' 2>/dev/null | wc -l)
  while IFS= read -r -d '' imported_session; do
    relative=${imported_session#"${stage}/imported/"}
    merged_session="${stage}/codex-home/${relative}"
    if cmp -s "${merged_session}" "${imported_session}"; then
      continue
    fi
    merged_size=$(stat -c '%s' "${merged_session}")
    imported_size=$(stat -c '%s' "${imported_session}")
    if (( merged_size < imported_size )) \
      && cmp -s -n "${merged_size}" "${merged_session}" "${imported_session}"; then
      cp -a "${imported_session}" "${merged_session}"
      continue
    fi
    if (( imported_size < merged_size )) \
      && cmp -s -n "${imported_size}" "${merged_session}" "${imported_session}"; then
      continue
    fi
    echo "divergent session collision: ${relative}" >&2
    exit 2
  done < <(find "${stage}/imported/sessions" -type f -name '*.jsonl' -print0 2>/dev/null)
fi

for forbidden in \
  "${stage}/codex-home/auth.json" \
  "${stage}/codex-home/auth.json.bak" \
  "${stage}/codex-home/credentials.json"; do
  if [[ -e ${forbidden} ]]; then
    echo "credential file escaped sanitization: ${forbidden}" >&2
    exit 2
  fi
done

merged_sessions=$(find "${stage}/codex-home/sessions" -type f -name '*.jsonl' 2>/dev/null | wc -l)
if (( merged_sessions < primary_sessions || merged_sessions < imported_sessions )); then
  echo "session loss detected while merging Codex homes" >&2
  exit 2
fi

install -m 0755 "${agentsight_binary}" "${stage}/agentsight"
jq -n \
  --arg source_revision "${source_revision}" \
  --arg state_revision "${state_revision}" \
  --argjson primary_sessions "${primary_sessions}" \
  --argjson imported_sessions "${imported_sessions}" \
  --argjson merged_sessions "${merged_sessions}" \
  '{source_revision:$source_revision,state_revision:$state_revision,auth_in_image:false,primary_sessions:$primary_sessions,imported_sessions:$imported_sessions,merged_sessions:$merged_sessions}' \
  >"${stage}/state-manifest.json"

npx --yes "@devcontainers/cli@${devcontainer_cli_version}" build \
  --workspace-folder "${root_dir}" \
  --config "${root_dir}/.devcontainer/devcontainer.json" \
  --image-name "${base_image}"

docker build \
  --file "${root_dir}/.devcontainer/Dockerfile.state" \
  --build-arg "BASE_IMAGE=${base_image}" \
  --build-arg "STATE_REVISION=${state_revision}" \
  --build-arg "SOURCE_REVISION=${source_revision}" \
  --tag "${state_image}" \
  "${stage}"

docker push "${state_image}"
digest=$(docker image inspect --format '{{index .RepoDigests 0}}' "${state_image}")
mkdir -p "${HOME}/.config/ebpfos-agent"
printf '%s\n' "${digest}" >"${HOME}/.config/ebpfos-agent/state-image"
chmod 0600 "${HOME}/.config/ebpfos-agent/state-image"
printf 'state_image=%s\n' "${digest}"
printf 'merged_sessions=%s auth_in_image=no\n' "${merged_sessions}"
