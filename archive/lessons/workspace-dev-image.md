# Deleting the devcontainer broke the Workspace bootstrap

A file that looks like an unused development extra may be part of the Workspace’s external startup binding. Removing it can make the entire checkout inaccessible.

## What happened

The [2026-10-01 abandoned-path record](../history/2026-10-01-abandoned-paths.md) corrects deletion in `d46a0ee`: envbuilder uses `.devcontainer/Dockerfile`; [8da2b81](https://github.com/eunomia-bpf/ebpfos/commit/8da2b81) restored it after roughly twelve hours of failed startup. The starting lessons separately reports one-to-two-hour image rebuilds on restart, preserved in [the review](../history/2026-10-10-lessons-review.md). Those durations are historical reports, not measurements made here.

## Root cause

Inference: cleanup was based on repository use alone and omitted the Coder Workspace dependency outside it.

## Options and trade-offs

Deleting unused files reduces old workflow influence, but removing bound startup configuration incurs long rebuild/recovery cost. Retaining the actual binding while simplifying unrelated extras costs little and preserves availability. Changing external Workspace configuration requires the genuine external authorization in CONTRIBUTING.md. None of this changes Linux semantics or stock verifier behavior; it protects the experiment infrastructure.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) distinguishes genuine external constraints; the explicit binding fact remains in [abandoned paths](../history/2026-10-01-abandoned-paths.md).

## Notice it early

Check envbuilder/Coder references before deleting development configuration. Preserve startup failures and exact dependency evidence instead of treating a restart as routine cleanup.

## Related lessons

[workspace group oom](../../docs/dev/lessons/workspace-group-oom.md), [canonical inputs tmp](canonical-inputs-tmp.md), [transitional removal](transitional-removal.md).
