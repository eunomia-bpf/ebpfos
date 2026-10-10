# Cleanup success lacked the planned per-operation observations

A terminal success count can fold cleanup failures correctly while still omitting the raw operation results needed to review which resources were actually removed.

## What happened

The July 29 [Bazel formal-01 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-sandboxing-rq1-formal01-result-review.md) found both cgroup removals affected the final failure count but lacked individual case rows. All other recorded cases passed in three boots. The controller added remove_action_a_cgroup and remove_action_b_cgroup, and [formal 02](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-sandboxing-rq1-formal02-result-review.md) retained six removal records under results/experiments/build-action-sandboxing-rq1/20260729T180121Z-w3-formal02/. This was a raw-review gap, not an observed leaked cgroup or ignored removal error.

## Root cause

The runtime checked the cleanup result but its reporting boundary discarded the specific operation outcome required by the protocol.

## Options and trade-offs

Preserve actual removal status at the operation, with small reporting effort and no changed guest semantics. An aggregate summary has narrower review scope but may be sufficient for a claim that does not require independent resource detail. Inventing extra identity gates or repeating every correct run for arbitrary bookkeeping wastes effort; record only observations needed for the real claim or observed defect. Stock safety does not establish cleanup of OS resources, and these records supply no speed result.

## Decision and rule location

The historical controller and formal result supplied the planned cleanup rows. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own accurate observations without redundant gates.

## Notice it early

Follow each cleanup result into the terminal verdict and raw output. Preserve its errno/status when that resource lifecycle is part of the stated experiment.
