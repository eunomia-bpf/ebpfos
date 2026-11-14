# eBPFOS catalog diagnostic caused Workspace memory pressure

Observed 2026-11-03 UTC. Owner: assistant NUMS, temporarily assigned LINK ownership.

## Target and impact

The affected Workspace is `yunwei356/ebpfos-dev`, on node `will`. Live Kubernetes
PVC UID `f9e22130-1973-471f-bac5-90904fa36003` identifies
`coder-9891a55a-31fa-4b48-941d-935bf61e004b-longhorn-workspaces`. Its existing Pod
is `coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-25xc5`.

The owned full catalog reader exhausted memory while other lanes shared this
container. Kubernetes reports the container OOM-killed at **05:10:37 UTC** and
automatically started again at **05:10:39 UTC**, with restart count 1. Running
processes in the shared container were interrupted, including an observed
rung-3 Source job and the owned rung-1 preparation. Their partial outputs are
not completed verdicts. Retained PVC contents and ephemeral tool dependencies
still require verification after reconnection.

## Evidence and sequence

- The first owned reader, PID 2602165, reached approximately 22 GB RSS with
  2 GB available. It died with SIGKILL, wrapped as catalog-discovery exit 1.
  Afterwards 23 GB was available. The cgroup reported one OOM kill, without
  a before-counter sample; kernel logs were inaccessible.
- A diagnostic reader, PID 2730966, used temporary phase prints in its compiled
  executable. Those prints were removed from the shared source after building;
  the source diff and executable were retained under the existing NUMS build
  and results directories.
- The trace completed native DWARF inventory, table propagation, storage
  lookup and holder closure construction. RSS then rose to approximately
  13 GB during catalog JSON construction at 05:05 UTC. The diagnostic was
  allowed to continue despite the preceding full-reader memory failure.
  Containment was too late. Coder reported agent disconnection from 05:06 UTC.
- Coder SSH could not deliver the targeted stop. The fallback used the existing
  `scripts/kubectl-home.ps1` path, identified the Pod from the actual PVC UID,
  and attempted a read-only process check. OCI reported a stopped container.
  Subsequent status established the automatic OOM restart above.

Workspace evidence lives at
`/workspaces/repository/results/link-nums-runtime-repair/catalog/` and
`catalog-diagnostic/`, including terminal receipts, the phase-probe patch and
the native-entry diagnostic. Exact allocation ownership inside JSON expansion
remains under investigation; no repaired full-catalog result is claimed.

## Containment and recovery boundary

No manual Workspace restart, rebuild, Pod deletion, node reboot, power action,
credential change or runtime configuration mutation was issued. The affected
node still reported Ready, with no node MemoryPressure or DiskPressure in the
retrieved status. Recovery uses the existing Workspace and retained PVC.

The owned compilation result was already published through the measurement
command: repaired rung 1 has 21,236 definitions and 21,236 compiled; later
stages remain unknown. Previously completed rung-2 Native42/AOT45 measurements
precede this incident. Neither is evidence that interrupted jobs passed.

Before another full catalog attempt, repair and validate the observed memory
growth while preserving every required holder and source member. Do not add
caps, gates, filters or a replacement Workspace. Verify actual access, retained
inputs, tool dependencies and job receipts; resume owned work through its
existing recipe, and record the shared interruption in the Workspace handoff.
