# Resume the eBPFOS contributor duty

- Date: 2026-10-01
- Scope: `agent-duties/ebpfos-supervisor` CronJob and the existing `yunwei356/ebpfos-dev` Workspace
- Status: approved

## User request and approval

> “你还是恢复 contributor 的 schedule work 在集群里面恢复”

> “prompt 不需要要求它统筹别的模型, 只允许 contributor large 统筹别的 contributor small, 不要用 assistant”

> “你来用\ assistant”

The desktop coordinator keeps coordinating the assistant lanes; the cluster duty is an contributor-only worker.

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| O1 | `ebpfos-supervisor` suspend | `true` | `false`, schedule unchanged `*/10 * * * *` | Restore the scheduled contributor work in the cluster | One contributor turn every 10 minutes when none is active (runner lock) | Approved by the quoted request |
| O2 | Duty command | suspended `claude --continue` coordinator command | `omp --session-dir .../omp-sessions --continue -p` worker prompt: the contributor-duty items in `docs/implementation.md` (differential tests in `tools/difftest`, layer-4 assembly inventory in `experiments/a-asm`); contributor local-large may delegate only to contributor local-small subagents; no assistant; must not start, resume or stop the lanes under `/workspaces/.agent-state/ebpfos-lanes` | The pre-pause prompt targeted the abandoned verifier-semantics route; the operator limited the duty to contributor and kept assistant coordination with the desktop session | Overlap with assistant lanes is avoided by explicit item ownership in `docs/implementation.md` | Approved by the quoted requests |

## Evidence and implementation

This supersedes the rolled-back [assistant coordinator record](2026-10-01-ebpfos-claude-coordinator.md). The redesign, lanes and runbook (`docs/coordination.md`, eBPFOS commit `418a658`) are described there and in [the pause record](2026-09-30-pause-ebpfos-implementation.md). The two contributor lanes previously launched by hand (difftest `D`, assembly inventory `A`) are stopped and their items handed to this duty. The contributor session directory, runner, schedule and Workspace are the pre-pause ones; contributor's default role resolves to `fleet/local-large` through the Workspace policy.

## Validation and rollback

After Flux applies, verify the CronJob is not suspended, the next Job reaches the Workspace and `/workspaces/.agent-state/ebpfos-supervisor/run.log` shows a new contributor turn. Roll back with `suspend: true` through a forward Git change.
