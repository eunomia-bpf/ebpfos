# eBPFOS development container

The VS Code Tunnel belongs on the Linux Docker host. Connect to that host with
Remote Tunnels, open this repository, and run **Dev Containers: Reopen in
Container**. The repository stays on the host and is mounted at
`/workspaces/ebpfos`; the container does not run its own Tunnel.

The container includes the kernel, eBPF, QEMU/KVM, TLA+, Codex, and AgentSight
tooling used by this repository. `/dev/kvm` is passed through with the host KVM
group instead of running the container privileged.

The admission policy also pins an exact bpftool binary. Keep the verified
binary at `~/.local/share/ebpfos-toolchain/bpftool-v7.7.0`, or set
`EBPFOS_BPFTOOL_FILE` to its host path before opening the container. The
initializer checks its SHA-256 before mounting it read-only.

## Credential boundaries

No credential is built into the image or committed to Git.

- `initialize-host.sh` mounts the host's `~/.codex/auth.json` read-only at
  `/run/secrets/ebpfos/codex-auth.json`. On first creation, `post-create.sh`
  seeds a private, writable container copy under a host-persisted project state
  directory. This lets Codex refresh its cache without rewriting the host file.
- Git pushes use separate write-enabled deploy keys scoped to the parent and
  kernel repositories. GitHub does not allow one deploy key to be reused across
  repositories. Provision both keys on each host with:

  ```sh
  .devcontainer/provision-github-deploy-key.sh
  .devcontainer/provision-github-deploy-key.sh eunomia-bpf/ebpfos-linux
  ```

  A deploy key cannot open pull requests or write issues. For those API actions,
  use a GitHub App installed only on the repository and have a host-side broker
  refresh its one-hour installation token at
  `~/.config/ebpfos-agent/github/token`. Inside the container, use `gh-agent`
  rather than `gh`; the GitHub App private key must remain on the host.

Override host paths with `EBPFOS_CODEX_AUTH_FILE`, `EBPFOS_BPFTOOL_FILE`,
`EBPFOS_GITHUB_AUTH_DIR`, `EBPFOS_CODEX_STATE_DIR`,
`EBPFOS_AGENTSIGHT_CONFIG_DIR`, or `EBPFOS_AGENTSIGHT_DATA_DIR` before opening
the container. This is the portability boundary when moving to another Linux
machine.

## AgentSight

The container starts its own unprivileged AgentSight `monitor` and `bind`
processes. This Node sees the container's process namespace and Codex state, so
the hosted AgentSight session composer can resume a stopped Codex session and
keep sending messages through `codex app-server`. It intentionally cannot take
over an unrelated, already-running Codex TUI.

The persistent private binding URL is written to:

```sh
~/.agentsight/devcontainer/bind.log
```

The bind API listens on container port 7395, forwarded by VS Code. AgentSight
configuration and monitor data persist in host directories outside the Git
repository.

The host AgentSight Node can see container processes, but current releases do
not discover the container's separate Codex state or resume it with
`docker exec`. Use the container Node for messaging until that host-side feature
exists upstream.
