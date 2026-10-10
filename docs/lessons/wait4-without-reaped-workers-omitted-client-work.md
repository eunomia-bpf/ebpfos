# Parent wait4 did not account for unreaped FxMark workers

A parent process resource record is not automatically the aggregate work of a multiprocess benchmark. Worker accounting depends on the actual wait/reap relationships and can be omitted even when the benchmark exits.

## What happened

The July 26 [FxMark implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md), Cell Runner, records that FxMark’s parent does not reap every worker. A wait4 record for that parent therefore was not used as an aggregate client resource metric. The same document reports a corrected 50-boot, 450-observation matrix, results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v2/, but keeps client aggregate resources outside its paper claim. This is a source/accounting limitation, not an observed numerical total asserted here.

## Root cause

The proposed accounting scope exceeded the reaped process tree represented by the record. The report explicitly ties the limitation to missing worker reaping.

## Options and trade-offs

Use benchmark-owned explicit worker reaping and retain each worker’s resource record, if changing the source harness is disclosed and preserves work. Process/cgroup accounting can cover actual descendants at observation effort but must include worker lifetimes and avoid unrelated tasks. Reporting only the parent is cheap and valid with that narrower label. Full OS work must be retained in Linux-faithful compilation; stock acceptance alone proves no resource totals, and absent aggregate data cannot support a whole-system CPU advantage.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual observed stages and bounded scope. The historical FxMark comparison withheld aggregate client resources. [Daemon resource windows](daemon-resource-window.md) records the separate baseline accounting scope.

## Notice it early

Draw the actual fork and wait graph, including orphaned and exited workers. Check which descendants contribute to the final rusage before naming it total client work.
