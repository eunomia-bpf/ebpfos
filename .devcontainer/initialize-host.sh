#!/usr/bin/env bash
# Prepare host-only bind-mount paths without reading or copying credential contents.
set -euo pipefail

root_dir=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
env_file="${root_dir}/.env"

if [[ $(uname -s) != Linux ]]; then
  echo "eBPFOS devcontainer requires a Linux Docker host" >&2
  exit 2
fi
if [[ ! -c /dev/kvm ]]; then
  echo "missing /dev/kvm on the Docker host" >&2
  exit 2
fi

codex_auth_file=${EBPFOS_CODEX_AUTH_FILE:-"${HOME}/.codex/auth.json"}
bpftool_file=${EBPFOS_BPFTOOL_FILE:-"${HOME}/.local/share/ebpfos-toolchain/bpftool-v7.7.0"}
github_auth_dir=${EBPFOS_GITHUB_AUTH_DIR:-"${HOME}/.config/ebpfos-agent/github"}
codex_state_dir=${EBPFOS_CODEX_STATE_DIR:-"${HOME}/.local/share/ebpfos-devcontainer/codex"}
agentsight_config_dir=${EBPFOS_AGENTSIGHT_CONFIG_DIR:-"${HOME}/.config/agentsight-ebpfos"}
agentsight_data_dir=${EBPFOS_AGENTSIGHT_DATA_DIR:-"${HOME}/.local/share/agentsight-ebpfos"}
agentsight_port=${EBPFOS_AGENTSIGHT_PORT:-17395}
state_image_file=${EBPFOS_STATE_IMAGE_FILE:-"${HOME}/.config/ebpfos-agent/state-image"}
state_image=${EBPFOS_STATE_IMAGE:-}
if [[ -z ${state_image} && -f ${state_image_file} ]]; then
  state_image=$(<"${state_image_file}")
fi
kvm_gid=$(stat -c '%g' /dev/kvm)

if [[ ! -f ${codex_auth_file} ]]; then
  echo "missing Codex file credential: ${codex_auth_file}" >&2
  echo "run 'codex login' on the host or set EBPFOS_CODEX_AUTH_FILE" >&2
  exit 2
fi
if [[ ! -f ${bpftool_file} ]]; then
  echo "missing policy-pinned bpftool: ${bpftool_file}" >&2
  echo "install the eBPFOS v7.7.0 toolchain binary or set EBPFOS_BPFTOOL_FILE" >&2
  exit 2
fi
printf '%s  %s\n' \
  8d90219edf52eacd3416ded92f2137f7ab87eeef2379b5d4b24e5395a79c9587 \
  "${bpftool_file}" | sha256sum -c - >/dev/null

for path in \
  "${codex_auth_file}" \
  "${bpftool_file}" \
  "${github_auth_dir}" \
  "${codex_state_dir}" \
  "${agentsight_config_dir}" \
  "${agentsight_data_dir}" \
  "${state_image_file}" \
  "${state_image}"; do
  if [[ ${path} == *$'\n'* || ${path} == *"'"* ]]; then
    echo "unsupported quote or newline in bind-mount path: ${path}" >&2
    exit 2
  fi
done

mkdir -p \
  "${github_auth_dir}" \
  "${codex_state_dir}" \
  "${agentsight_config_dir}" \
  "${agentsight_data_dir}"
chmod 700 \
  "${github_auth_dir}" \
  "${codex_state_dir}" \
  "${agentsight_config_dir}" \
  "${agentsight_data_dir}"

tmp_file=$(mktemp "${env_file}.tmp.XXXXXX")
trap 'rm -f -- "${tmp_file}"' EXIT
{
  printf "EBPFOS_KVM_GID='%s'\n" "${kvm_gid}"
  printf "EBPFOS_CODEX_AUTH_FILE='%s'\n" "${codex_auth_file}"
  printf "EBPFOS_BPFTOOL_FILE='%s'\n" "${bpftool_file}"
  printf "EBPFOS_GITHUB_AUTH_DIR='%s'\n" "${github_auth_dir}"
  printf "EBPFOS_CODEX_STATE_DIR='%s'\n" "${codex_state_dir}"
  printf "EBPFOS_AGENTSIGHT_CONFIG_DIR='%s'\n" "${agentsight_config_dir}"
  printf "EBPFOS_AGENTSIGHT_DATA_DIR='%s'\n" "${agentsight_data_dir}"
  printf "EBPFOS_AGENTSIGHT_PORT='%s'\n" "${agentsight_port}"
  if [[ -n ${state_image} ]]; then
    printf "EBPFOS_STATE_IMAGE='%s'\n" "${state_image}"
  fi
} >"${tmp_file}"
chmod 600 "${tmp_file}"
mv -f -- "${tmp_file}" "${env_file}"
trap - EXIT

echo "prepared eBPFOS devcontainer host paths"
if [[ ! -f ${github_auth_dir}/id_ed25519 ]]; then
  echo "parent GitHub deploy key is not provisioned; run .devcontainer/provision-github-deploy-key.sh on the host" >&2
fi
if [[ ! -f ${github_auth_dir}/id_ed25519-ebpfos-linux ]]; then
  echo "kernel GitHub deploy key is not provisioned; run .devcontainer/provision-github-deploy-key.sh eunomia-bpf/ebpfos-linux on the host" >&2
fi
