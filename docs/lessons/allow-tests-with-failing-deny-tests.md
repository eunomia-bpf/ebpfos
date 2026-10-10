# Passing allow cases did not establish path denial

A sandbox test subset can permit intended accesses correctly while also permitting accesses it must deny. Build success, many passing cases and a repaired setup problem do not establish the denied-path safety property.

## What happened

The [July 1 Sandlock reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-branchfs-sandlock-workload-reproduction.md) records a short-path named UNIX-socket rerun: four allow-path tests passed, but five deny-path tests failed because the operation succeeded instead of returning `EACCES`. Raw: `results/reproduction/2026-07-01-official-workloads/sandlock/sandlock-core-named-unix-short-target.log`. The reproduction withheld full Sandlock conformance and reused only supported workspace/protected-path subsets.

## Root cause

The denial expectations were observably unmet on this host after the path-length repair. The report does not establish whether the remaining cause was the sandbox, kernel feature/context or test environment; assigning one would be an inference.

## Options and trade-offs

Retaining negative controls detects an actual safety property at bounded test effort. Debugging the exact host/kernel/policy path can close that property but requires new evidence. Reusing independently supported lifecycle operations is cheaper and narrows claims. Disabling denial expectations would remove the property being tested. Today’s compiled Linux and policy-free substrate must preserve source checks; this external result is neither a stock verifier defect nor a performance comparison.

## Decision and rule location

The historical report retained five failures and withheld whole-system conformance. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) own honest safety and executed scope; [design Safety](../design.md) owns the current safety properties.

## Notice it early

Include the accesses that must fail, inspect actual errno/success, and rerun them after infrastructure repairs. Keep unrelated positive coverage separate from an unresolved denial property.
