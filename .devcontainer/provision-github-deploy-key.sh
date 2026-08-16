#!/usr/bin/env bash
# Create one repository-scoped write key. Run this on the Docker host, not in the container.
set -euo pipefail

repo=${1:-eunomia-bpf/ebpfos}
github_auth_dir=${EBPFOS_GITHUB_AUTH_DIR:-"${HOME}/.config/ebpfos-agent/github"}
case "${repo}" in
  eunomia-bpf/ebpfos)
    key_name=id_ed25519
    ;;
  eunomia-bpf/ebpfos-linux)
    key_name=id_ed25519-ebpfos-linux
    ;;
  *)
    echo "unsupported repository: ${repo}" >&2
    exit 2
    ;;
esac
private_key=${github_auth_dir}/${key_name}
public_key=${private_key}.pub
host_label=$(hostname -s | tr -cd 'A-Za-z0-9._-')
title="$(basename "${repo}")-devcontainer-${host_label:-host}"

command -v gh >/dev/null || { echo "missing gh CLI on host" >&2; exit 2; }
gh auth status >/dev/null
mkdir -p "${github_auth_dir}"
chmod 700 "${github_auth_dir}"

if [[ ! -f ${private_key} ]]; then
  ssh-keygen -q -t ed25519 -N '' -C "${title}" -f "${private_key}"
fi
chmod 600 "${private_key}"
chmod 644 "${public_key}"

public_value=$(<"${public_key}")
if gh api "repos/${repo}/keys" --paginate --jq '.[].key' | grep -Fqx -- "${public_value}"; then
  echo "GitHub deploy key already installed for ${repo}"
  exit 0
fi

gh api --method POST "repos/${repo}/keys" \
  -f title="${title}" \
  -f key="${public_value}" \
  -F read_only=false \
  --jq '"installed GitHub deploy key id=\(.id) title=\(.title)"'
