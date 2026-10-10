# The runner umask changed the modes expected by the syscall oracle

A permission test that assumes fixed mode bits can fail on correct file creation when the runner’s umask removes those bits. Native and candidate runs must share the relevant process environment.

## What happened

The [June 30 filesystem report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) retained two of 22 failed permission checks on both native Linux and AgentFS. The July 2 [official AgentFS tests](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-agentfs-official-workload-reproduction.md) diagnosed the process `umask=0077`: exact `0644`/`0755` assertions were false. Rerunning the same upstream `tests/all.sh` with CI-like `umask 022` passed. Raw: `results/reproduction/2026-07-02-official-workloads/agentfs-official-tests/cli-integration-all.log` and the same result root’s rerun/summary. This did not repair or supersede the separately negative pjdfstest/xfstests conformance runs.

## Root cause

The test expected creation modes under a different umask from the actual process. The July 2 report directly diagnoses this environmental precondition.

## Options and trade-offs

Matching the documented test environment preserves the intended comparison at low orchestration effort. Deriving expectations from the selected umask tests more configurations but requires a clear oracle. Weakening permission assertions hides real regressions; changing Linux creation semantics to satisfy them reduces fidelity. This repair changes no stock verifier semantics and proves no product speed.

## Decision and rule location

The historical rerun matched umask and retained the original failures. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest scope and separate native comparison.

## Notice it early

Record inherited umask and credentials when a mode assertion fails on both sides. Check requested mode masked by umask before blaming the filesystem; keep broader conformance results separate.
