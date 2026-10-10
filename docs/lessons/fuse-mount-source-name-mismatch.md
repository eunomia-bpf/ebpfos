# The conformance harness expected a different FUSE mount source

A filesystem may mount correctly while a harness rejects it because the configured source name differs from the source recorded in the mount table. That failure happens before filesystem tests.

## What happened

The July 1 [AgentFS xfstests report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-agentfs-xfstests-workload-reproduction.md) records the documented `TEST_DEV=<database>` configuration running zero tests: AgentFS mounted as `agentfs:<database>`, which failed xfstests’ exact source lookup. A temporary helper stripped that prefix when calling AgentFS, while TEST_DEV/SCRATCH_DEV retained it for mount-table matching. This adapted run reached tests; a closed ten-test subset failed four, and the longer quick run remained interrupted. Raw: `results/reproduction/2026-07-01-official-workloads/agentfs-xfstests/summary.json`, `mount-helper-adapter.log` and `summary-smoke-subset-adapted.json`.

## Root cause

The harness and mount implementation used different names for the same database source. The report directly records the failed `findmnt -S` expectation.

## Options and trade-offs

A narrowly scoped mount helper preserves the tested filesystem and makes the harness reach its body, at adapter maintenance cost. Removing source checks wholesale loses protection against testing the wrong mount. A different filesystem or synthetic mock reduces effort but changes Linux behavior under test. The adapter does not repair the conformance failures, improve product speed or establish stock admission.

## Decision and rule location

The historical adapter and adapted negative result were reported separately from the unmodified instructions. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own the distinction between setup, executed source and actual execution evidence.

## Notice it early

Compare configured source, actual mount-table source and mount helper arguments. Count tests reached, preserve the original setup failure, and label adapted versus unmodified runs.
