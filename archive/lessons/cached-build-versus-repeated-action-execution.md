# Repeated Bazel samples could reuse a cached action

A repeated build command need not execute its action again. Timing reused build state as repeated filesystem work changes both the measured operation and the evidence count.

## What happened

The July 29 [Bazel RQ2 plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-rq2-plan-review.md) found three samples could reuse Bazel state and skip the genrule after the first. The [repaired plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-rq2-experiment-plan.md) gave every sample a fresh output base and unique ready, release, started, finished and output files. Genrules wrote sample identity so a cached/skipped action could not satisfy execution. This was a planning defect, not a report of an actual formal cached sample accepted as execution.

## Root cause

The repetition boundary recreated a command invocation but not the action’s build-state boundary.

## Options and trade-offs

Fresh per-sample output bases preserve the planned action execution with setup/disk effort; cleanup and raw compression keep that cost bounded. Unique action-completion records observe actual work. A warm incremental-build study is valid with its own workload and oracle but answers a different question. Disabling caching globally may change source build behavior beyond what is needed. Neither repetition count nor stock admission establishes Linux action execution or a speedup. Today’s native/compiled comparison must execute the same actual operation.

## Decision and rule location

The historical protocol made sample state and action observations distinct. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual work and matching comparison boundaries.

## Notice it early

Repeat one command twice and observe whether the action body ran both times. Preserve an action-produced sample marker and inspect build cache status before counting an execution sample.
