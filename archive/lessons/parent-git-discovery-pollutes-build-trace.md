# A workload build searched the parent repository

A source tree extracted inside another repository can discover the outer Git metadata. Generated version information and filesystem traces then depend on the containing project rather than the intended upstream input.

## What happened

The [June 14 build-trace report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-real-build-graph-workload-trace.md) records Redis release-header generation searching the parent namei_ext repository and polluting the file-operation trace with project/kernel paths. Its build and trace recipes set GIT_CEILING_DIRECTORIES to the per-run source root. The corrected run `results/workloads/runs/20260614T-workloads-git-ceiling/` recorded 1,234,834 Redis file-operation lines and no parent-project/kernel trace pollution. The report does not name a separate raw directory for the earlier contaminated trace.

## Root cause

Git discovery crossed the extracted release tree’s boundary. The report identifies the upward search; an actual change to a particular generated version string is not established here.

## Options and trade-offs

A per-command Git discovery ceiling is inexpensive and preserves the intended release-tarball build. Building a genuine upstream Git checkout can also be valid, but its metadata becomes part of a different declared workload input. Filtering unrelated lines after collection leaves any build effects intact and can hide real dependencies. These choices affect the native oracle and performance denominator, not stock verifier semantics; today’s Linux compilation still needs its configured source inputs intact.

## Decision and rule location

The historical workload recipes bounded Git discovery. [Design Measurement](../../docs/design.md) owns comparable source and workload conditions; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest raw observations.

## Notice it early

Inspect generated-version commands and upward file accesses in a build trace. Check the discovered Git root from the actual child working directory before attributing accesses to the workload.
