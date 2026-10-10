# A live network dependency changed or prevented the oracle

A workload whose setup or correctness assertion depends on live external services can fail independently of the candidate implementation, making the result unstable across hosts and dates.

## What happened

The July 1 [security/network suite](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-terminal-bench-security-network-suite-reproduction.md) left two official tasks negative: `broken-networking` could not reach `archive.ubuntu.com`, so apt/curl/uv/pytest setup never completed; `cron-broken-network` passed curl integrity checks but matched only 10/46 expected example.com lines. Four self-contained tasks passed. Raw: `results/reproduction/2026-07-01-official-workloads/terminal-bench-security-network-oracle-suite/summary.json` and per-task sessions/results under its dated run directory.

The [July 26 Bazel preflight implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-build-action-sandboxing-preflight-implementation.md) supplies another actual setup failure: Bazel 8.7 tried to download external rules_cc inside the offline guest. The [revised plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-build-action-sandboxing-experiment-plan.md) selected Bazel 6.5.0’s self-contained native genrule path. This changes the benchmark version and must remain explicit; it avoids the network dependency rather than proving offline compatibility of 8.7. The subsequent V3 modified-kernel result at `results/experiments/build-action-sandboxing-preflight/20260727T011459Z-build-action-preflight-v3/` checked the scoped two-action oracle, not full Bazel sandbox semantics.

## Root cause

The mirror dependency blocked setup; the live-page content assertion failed after setup. Those boundaries are observed. The report does not identify whether routing, remote content or another network condition caused every discrepancy.

## Options and trade-offs

Retaining the official failures preserves artifact fidelity without pretending they diagnose a compiler bug. A controlled local server or vendored inputs improve repeatability, but change the original workload and require an explicit adaptation plus an equivalent oracle. Repeated live retries cost time and may obscure the first failure. These are orchestration choices; they neither change stock verifier acceptance nor establish Linux equivalence or performance.

## Decision and rule location

The two tasks were excluded from clean release workload seeds pending controlled dependencies. [design Measurement](../design.md) owns matched source oracles; [AGENTS.md Execution evidence](../../AGENTS.md) owns negative and unexecuted results.

## Notice it early

List external setup and assertion dependencies before running. Distinguish no test execution from an executed failed assertion, and retain live response evidence rather than classifying both as implementation failure.
