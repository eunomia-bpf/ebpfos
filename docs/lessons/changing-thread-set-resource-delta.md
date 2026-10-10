# Portal thread membership changed across resource snapshots

Two per-thread snapshots cannot provide a complete resource delta when threads appear or disappear between them. Subtracting only matching threads omits real daemon work.

## What happened

The [August 1 portal RQ2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) records preflight 3 completing both mechanisms and their transaction oracles, but analysis rejecting nine portal threads before measurement versus ten afterward. No analysis outputs were produced. Raw results/experiments/application-file-sharing-rq2-official-preflight/20260801T113049Z-3ee783a/. The historical protocol closed without formal comparison; a manually added terminal failure label was not emitted by the recorded Make target and does not repair the missing resource observation.

The August 7 [Spindle formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) excludes daemon scheduler/CPU/context-switch results in repetitions 2, 7 and 8 because thread counts changed and the collector retained no matching TID sets. The primary paired latency result remained valid and inconclusive: ratio 1.0104, interval [0.9668, 1.0491], at results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/. Its earlier [preflight attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d17a80da/docs/tmp/2026-08-07-spindle-rq2-preflight-attempt-3.md) had instead rejected an otherwise valid lazy worker transition 6 to 7. Allowing legitimate worker creation preserves baseline semantics; it does not make independent all-thread snapshot subtraction valid. Stable process/cgroup accounting or exact thread identity and exit accounting would be needed for those secondary claims.

## Root cause

The accounting method assumed stable daemon thread membership over the measured interval, although the real service could create another worker.

## Options and trade-offs

Use a source-faithful resource observation that includes actual thread creation/exit, at additional instrumentation effort, or narrow the resource claim explicitly. Matching-ID subtraction is cheap but incomplete. Forcing a fixed service thread set can change the official workload and needs its own scope. Repeating until membership happens to match risks selection and cannot silently replace a failed planned sample. Stock admission and correct application bytes remain separate from resource completeness; today’s same-source performance comparison must report the real service budget.

## Decision and rule location

The recorded comparison remained invalid and its resource-accounting repair was not established by that run. [Design Measurement](../design.md), [daemon resource window](daemon-resource-window.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual measured work and honest failure scope.

## Notice it early

Create and retire a daemon thread between snapshots. Verify its work is accounted for or explicitly reported unavailable before computing total resources.
