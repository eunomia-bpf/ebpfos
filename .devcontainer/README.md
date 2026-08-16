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

- `initialize-host.sh` mounts the host's `~/.codex/auth.json` read-only at its
  final path, `/home/vscode/.codex/auth.json`. It is never copied into the
  container filesystem, a project-state directory, or an image layer.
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

## Project-state image

The normal configuration keeps Codex history in a host directory. The
`state/devcontainer.json` configuration instead starts an immutable private
image containing the eBPFOS-specific Codex state and chat JSONL files. It still
mounts Codex auth, GitHub deploy keys, the GitHub App token, AgentSight binding
configuration, and bpftool from the current host at runtime.

Build and push the state image only from a trusted Linux host that can reach the
private registry:

```sh
EBPFOS_AGENTSIGHT_BINARY=/path/to/agentsight \
EBPFOS_IMPORTED_CODEX_HOME=/path/to/second/sanitized/codex-home \
  .devcontainer/build-state-image.sh
```

The builder uses the project state at
`~/.local/share/ebpfos-devcontainer/codex`, merges unique sessions from the
second state directory, accepts only byte-identical or append-only versions of
the same task, and rejects divergent collisions. Both sanitized source
snapshots remain under `.imports` while the longer append-only version becomes
the resumable session. The builder excludes auth and credential-named files,
pushes an immutable tag, and writes the resulting digest reference to
`~/.config/ebpfos-agent/state-image`. Copy that small,
non-secret reference to another host along with its host-local credentials, or
set `EBPFOS_STATE_IMAGE` explicitly before opening the state configuration.
The image's `/usr/local/share/ebpfos/state-manifest.json` records only revision
and session counts, never chat bodies or credentials.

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

An AgentSight Node containing the container-bridge change can also bind with
`--docker-container <name>`. It resolves the labeled container user and
workspace, runs the bridge with `docker exec`, and uses the existing capability
token for session reads and messages. It does not copy Codex or GitHub auth to
the host and does not take over a running TUI; a busy task returns a conflict.
