# eBPFOS lane keeper also runs in the phobos-vt Workspace

- Date: 2026-11-12
- Scope: new CronJob `agent-duties/ebpfos-phobos-supervisor` in `services/agent-duties/duties.yaml`, which runs in the `yunwei356/ebpfos-phobos` Workspace
- Status: deployed (live)
- Acting agent: assistant (eBPFOS coordinator)

## User request and approval

> “要确保这几个 lane 能一直持续工作, 而不是停下来” (2026-11-01)

> “每一个 workspace 一个 contributor 在里面跑, 持续推进. local large” (2026-11-11)

## Defaults and decisions

| ID | Current state | Approved state | Reason | Risk and rollback |
| --- | --- | --- | --- | --- |
| PHOBOS | Only the will Workspace (`yunwei356/ebpfos-dev`) has a lane keeper. The phobos-vt Workspace runs the contributor lane CORE, the 6-hour assistant audit loop and the queue daemon, and a container restart stops all three until the coordinator notices. | A sibling CronJob runs the same runner every 10 minutes in `yunwei356/ebpfos-phobos` with `bash /workspaces/.agent-state/ebpfos-lanes/ensure-lanes.sh` | The phobos-vt container was OOM-killed five times on 2026-11-11, and every time the lanes and the queue daemon waited for a hand restart. On 2026-11-12 no coordinator check ran for almost three hours. | The script restarts only loops that are gone and skips lanes with a STOP file. Rollback deletes the CronJob in Git. |
| ENGINE | `ensure-lanes.sh` restarted every lane with the assistant runner `lane-loop.sh` | It restarts a lane with `agent-loop.sh` and the engine in `<lane>/kind` (default contributor); a lane of kind `audit` is restarted with its own `audit-loop.sh`, keeping six hours from its last run; the queue daemon starts detached | Development runs on contributor since 2026-11-11, so a assistant restart would bring a lane back on the wrong engine. | The script lives in the Workspaces; the old version is kept as `ebpfos-lanes/stopped/ensure-lanes.sh.codex` on will. |

## Evidence and implementation

- **Change.** `services/agent-duties/duties.yaml` gains `ebpfos-phobos-supervisor`. It is a copy of `ebpfos-supervisor` with the Workspace name `yunwei356/ebpfos-phobos`. The schedule (`*/10 * * * *`), runner, state folder and log are the same as the will duty's. Its `approval-ref` and `user-words` annotations point here.
- **Script.** The same `ensure-lanes.sh` is in both Workspaces. Run by hand on 2026-11-12, it reported AUDIT and CORE as RUN on phobos-vt and CONFIGS as RUN on will.

## Run deadline (2026-11-12 11:55 UTC)

On 2026-11-12 the phobos-vt Workspace container was OOM-killed at 10:49 and at 11:10. The keeper run started at 11:10 hung on the restarting Workspace for 32 minutes. With `concurrencyPolicy: Forbid`, every later run waited behind it, so the lanes and the queue daemon stayed down until the coordinator restarted them by hand at 11:45. The stuck Job was deleted after it was annotated for the admission gate. Both keeper CronJobs now set `activeDeadlineSeconds: 480` in their job template. A normal run takes about 10 seconds and the longest seen took 4 minutes 18 seconds. The other duties, which run long agent turns, keep no deadline.

## Validation and rollback

- **Validation.** Check two things:
  1. The next run ends with `agent_exit=0` in `/workspaces/.agent-state/ebpfos-supervisor/run.log` on phobos-vt.
  2. A lane whose loop is gone, with no STOP file, comes back within ten minutes on its own engine.
- **Rollback.** Remove the CronJob from Git; Flux deletes it.
