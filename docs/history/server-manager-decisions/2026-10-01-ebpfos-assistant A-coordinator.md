# eBPFOS in-Workspace assistant coordinator duty

- Date: 2026-10-01
- Scope: `agent-duties/ebpfos-supervisor` CronJob and the existing `yunwei356/ebpfos-dev` Workspace
- Status: superseded by [Resume the eBPFOS contributor duty](2026-10-01-ebpfos-omp-duty-resume.md)

## User request and approval

> “你能不能让 workspace 里面的 assistant 去统筹别的 agent 去做事情? 而不是你自己统筹? 把集群里面的定时任务加回来?”

> “算了还是停掉吧? 先不用定时任务”

The operator withdrew C1 before Flux applied it; the CronJob stays suspended. C2 (the coordinator command) remains in Git under the suspended CronJob for a later resume.

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | `ebpfos-supervisor` suspend | `true` (pause of 2026-09-30) | `false`, schedule unchanged `*/10 * * * *` | Restore the cluster duty as the operator asked | A coordinator turn runs every 10 minutes when none is active (runner lock) | Rolled back by the second quote |
| C2 | Duty command | `omp --continue` implementer prompt | `claude --continue -p` coordinator prompt reading `docs/coordination.md` | Workspace assistant coordinates the existing assistant/contributor lanes instead of the desktop session | Coordinator may start or resume lanes; lanes use the Workspace's existing assistant and contributor credentials and the shared assistant account quota | Approved by the quoted request |

## Evidence and implementation

The redesign and lane setup are recorded in the follow-up of [the pause record](2026-09-30-pause-ebpfos-implementation.md). Lanes run detached under `/workspaces/.agent-state/ebpfos-lanes/` and are started with its `launch.sh`/`resume.sh`. The eBPFOS repository holds the coordinator runbook at `docs/coordination.md` (commit `418a658`). `assistant` 2.1.283 runs in the Workspace with `IS_SANDBOX=1` and `CLAUDE_CONFIG_DIR=/workspaces/.agent-state/claude`; a test prompt executed a Bash tool call there on 2026-10-01. The `datrail-daily-check` duty already runs `assistant -p` through the same runner. No new entity, Secret, model or schedule is introduced.

The rolled-back manifest kept the approved C2 command under the suspended CronJob, but its unquoted YAML plain scalar contained `coordinator: review`. YAML parsed that argument as a mapping, so Flux could not construct the typed CronJob patch and left the whole `agent-duties` Kustomization at `7c76b27a`. The repair serializes the same argument as a folded string. It changes no command bytes, schedule, suspension state, prompt, model, Workspace or permission boundary; it only makes the already-approved desired state renderable so Flux can reconcile it.

## Validation and rollback

After Flux applies the change, verify the CronJob is not suspended, the next Job reaches the Workspace and the runner log shows a `assistant` turn that inspected the lanes. Roll back by restoring `suspend: true` (and the previous command if needed) through a forward Git change; lanes keep running until stopped through their `pid` process groups.
