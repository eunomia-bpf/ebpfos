# Earlier field trace offsets no longer matched the planner's source layout

A trace key can keep its source function, line and record name while its field offset changes in another configured build. Transferring the old frequency to the new offset would assume a semantic field correspondence the recorded keys do not establish. [October 2 match audit](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).

## What happened

On October 2 at 05:43 UTC, [3dc54256](https://github.com/eunomia-bpf/ebpfos/commit/3dc54256) audited E2's 103 field keys / 221 executions against the planner's saved exact IR. Ninety-three keys / 204 executions matched the full source-basename, function, record, field, direction and line tuple. Ten keys / seventeen executions matched the other coordinates but had different bit offsets. For example, shmem_mmap_prepare's inode read at line 2961 changed from @bit384 to @bit576, accounting for eight executions. Raw: `results/p-dynamic-key-audit-20261002/keys.tsv`. [Whole audit](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).

The planner kept those seventeen observations unmatched and used static weight only for the current sites. It added aggregate match counts to the contract; the earlier contract and eight planner tables stayed unchanged after removing that aggregate field. This was a static join of an earlier real KVM trace, with no new guest, component admission or execution. [Audit and control](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).

## Root cause

The report calls the offset differences consistent with build-layout drift, without establishing that the pairs denote the same semantic member. That cause remains an inference, rather than a reproduced layout-change experiment. Source coordinates alone omit the configured record layout; even an exact tuple match cannot prove state or workload equivalence. [Recorded cause limits](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).

## Options and trade-offs

Joining by function and line would recover every apparent frequency cheaply, but could weight a different Linux field. Requiring the complete recorded key conservatively leaves observations unused, reducing workload weighting while preserving the unknown correspondence. A fresh trace on the matching configured source, or a source/type analysis establishing actual member correspondence, costs measurement or compiler effort and can recover valid pairs. None grants write ownership or stock pointer authority; these weights change planning, not code semantics or runtime speed. This fits today's configured source input and measured compiled grouping, without copying canonical IR/images or adding a product identity gate. [Chosen join](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md), [design](../../docs/design.md), [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

The historical planner withheld cross-offset transfer and exposed the unmatched counts. Today's [design Types, Components and Measurement](../../docs/design.md) owns actual source layouts and measured call behavior; [implementation](../../docs/implementation.md) requires the matching whole-image experiment. The unsafe inference was avoided; cross-build semantic correspondence and complete compiled grouping remain **open**, not proved by this audit. [Historical decision](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).

## Notice it early

Report matched and unmatched keys and their observed counts. Inspect a same-line access with a changed offset before relaxing a join, and preserve the unmatched row instead of silently dropping it or transferring its weight. An exact identifier join still needs the actual source/type and workload context. [Concrete changed-offset example](https://github.com/eunomia-bpf/ebpfos/blob/3dc54256/archive/experiments/p-planner/dynamic-key-match.md).
