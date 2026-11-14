# Pause eBPFOS implementation

- Date: 2026-09-30
- Scope: eBPFOS Coder agent duty and desktop heartbeat
- Status: deployed

## User request and approval

> “我们整体的方案是什么? 整体的从头到尾说一遍? 现在的代码和 repo 是不是先要整理一下? 实现方案是什么? 从头说一下, 并且整理一下? 暂停所有实现”

> “暂停所有实现”

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | `ebpfos-supervisor` CronJob suspend | `false`; every 10 minutes | `true` | Stop implementation while the operator reviews the whole design | No automatic code progress until resumed | Approved by the quoted request |
| P2 | Desktop eBPFOS heartbeat | Active every 30 minutes | Paused | Avoid another instruction to resume implementation | No automatic supervision until resumed | Approved by the quoted request |
| P3 | Already-running eBPFOS contributor turn and Job | Running | Stop without deleting the Workspace, PVC, repository, or session journal | Make the pause effective now | In-flight investigation is interrupted; persisted state remains | Approved by the quoted request |
| P4 | General daily supervision automation | Included eBPFOS among unrelated duties | Exclude only eBPFOS while leaving unrelated duties active | Prevent a second scheduler from resuming implementation | eBPFOS receives no daily follow-up until resumed | Approved by the quoted request |

## Evidence and implementation

At 2026-10-01 06:48 UTC, the retained eBPFOS Workspace was still running contributor and `ebpfos-supervisor` had one active Job. The desktop heartbeat was active. No eBPFOS source edit is part of this pause. The review of architecture and repository cleanup is read-only pending the operator's next direction.

## Follow-up 2026-10-01: redesign and coordinated lanes

> “先去把仓库整理一下, 清理掉所有弯路, 然后按照你说的去做, 你可以用 assistant (4-5 个) / contributor local large (1-2 个) 当作subagent 五六路并行, 不需要 assistant 的 subagent, 你负责高层统筹, 它们负责实现?”

The operator reviewed the design and replaced the successor route. In eBPFOS, `2c22453` records the new design and `6c54c86` removes the successor pipeline. Pre-pivot local results were moved to `/workspaces/ebpfos-archive/2026-10-01/` on the same Workspace volume. Implementation resumed as six manually launched lanes inside the existing Workspace, with prompts and logs under `/workspaces/.agent-state/ebpfos-lanes/`: five assistant lanes and one contributor lane. The contributor lane uses `fleet/local-small` because `local-large` was temporarily removed from the gateway by the NCCLbpf confirmation record. P1 and P2 are unchanged: the `ebpfos-supervisor` CronJob stays suspended and the desktop heartbeat stays paused. No cluster configuration changed.

## Validation and rollback

The pause commit `351b1a0e` was pushed to `main`; Flux reported Ready at `main@sha1:351b1a0eb1d02c23ebb3c6028af86a83debf7ee2`. The live CronJob reported `suspend=true`. Two already-created Jobs (`ebpfos-supervisor-29847220` and `ebpfos-supervisor-29847290`) were annotated with this approval and deleted; their remotely launched contributor processes received SIGTERM and their runner logs recorded `agent_exit=143`. A subsequent process check found no active eBPFOS contributor process. The desktop automation file reported `status = "PAUSED"`. The Workspace, PVC, and persisted session journal were not deleted. The repository-wide audit reported unrelated pre-existing LiteLLM drift, unrelated dirty-file approval failure, an older malformed decision record, and a missing local `bash`; the changed Kustomize tree rendered the eBPFOS CronJob with `suspend: true`.

The separate active daily supervision automation was updated to exclude eBPFOS only; its other duties remain active. The existing assistant task titled “监管 eBPFOS Workspace 与 Supervisor” was sent the operator's pause instruction, but its consumption had not yet been confirmed. The live CronJob remained suspended with no active Job on the final cluster read.

To resume, remove `suspend: true` through a recorded forward Git change and reactivate the desktop heartbeat only when requested. Do not recreate the old Job merely to resume.
