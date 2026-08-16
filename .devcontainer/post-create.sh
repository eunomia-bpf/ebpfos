#!/usr/bin/env bash
set -euo pipefail

codex_version=${EBPFOS_CODEX_VERSION:-0.147.0}
codex_home=${CODEX_HOME:-"${HOME}/.codex"}
github_key=/run/secrets/ebpfos/github/id_ed25519
github_kernel_key=/run/secrets/ebpfos/github/id_ed25519-ebpfos-linux

mkdir -p "${codex_home}" "${HOME}/.local/bin" "${HOME}/.ssh"
chmod 700 "${codex_home}" "${HOME}/.ssh"

if ! command -v codex >/dev/null 2>&1 \
  || [[ $(codex --version 2>/dev/null | awk '{print $2}') != "${codex_version}" ]]; then
  npm install --global "@openai/codex@${codex_version}"
fi

if [[ ! -r ${codex_home}/auth.json ]]; then
  echo "Codex auth must be mounted read-only at ${codex_home}/auth.json" >&2
  exit 2
fi

cat >"${HOME}/.ssh/known_hosts" <<'EOF'
github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl
EOF
chmod 600 "${HOME}/.ssh/known_hosts"

if [[ -f ${github_key} ]]; then
  cat >"${HOME}/.ssh/config" <<EOF
Host github-ebpfos
  HostName github.com
  User git
  IdentityFile ${github_key}
  IdentitiesOnly yes
  StrictHostKeyChecking yes
  UserKnownHostsFile ${HOME}/.ssh/known_hosts
EOF
  chmod 600 "${HOME}/.ssh/config"
  git config --global --replace-all \
    'url.git@github-ebpfos:eunomia-bpf/ebpfos.git.insteadOf' \
    'https://github.com/eunomia-bpf/ebpfos.git'
fi

if [[ -f ${github_kernel_key} ]]; then
  cat >>"${HOME}/.ssh/config" <<EOF

Host github-ebpfos-linux
  HostName github.com
  User git
  IdentityFile ${github_kernel_key}
  IdentitiesOnly yes
  StrictHostKeyChecking yes
  UserKnownHostsFile ${HOME}/.ssh/known_hosts
EOF
  chmod 600 "${HOME}/.ssh/config"
  git config --global --replace-all \
    'url.git@github-ebpfos-linux:eunomia-bpf/ebpfos-linux.git.insteadOf' \
    'https://github.com/eunomia-bpf/ebpfos-linux.git'
fi

ln -sfn /workspaces/ebpfos/.devcontainer/bin/gh-agent "${HOME}/.local/bin/gh-agent"

codex login status
agentsight --version
if [[ ! -f /workspaces/ebpfos/kernel/kernel/ebpfos/Kconfig ]]; then
  echo "kernel submodule is missing; run: git submodule update --init --depth 1" >&2
fi
