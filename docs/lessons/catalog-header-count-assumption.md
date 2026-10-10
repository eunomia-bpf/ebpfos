# A fixed header count rejected the compiler's complete catalog

A test can reject a valid compiler catalog because it hard-codes an old output count. Counting files is not the same property as checking that every emitted operation description matches the pinned kernel data.

## What happened

On 2026-10-10 [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8) recorded a legacy generated-data test expecting eleven headers while the C++ catalog emitted twenty-two. The correction requires a nonempty output and retains exact comparison of every emitted header with its pinned kernel data; both outputs remain in `results/p-local-carry-20261010.tar.gz`. The [test diff](https://github.com/eunomia-bpf/ebpfos/blob/9064e0f8/tools/componentizer/plan/test_koperation_data.py) shows only the obsolete count assertion changed.

This is a host diagnostic correction. The carry operation's native/eBPF differential and zero original scoped admissions are separate evidence in [the unlocked carry lesson](unlocked-bit-carry-contract.md), not outcomes earned by this assertion change.

## Root cause

The test encoded the previous catalog's size instead of the data compatibility it needed to protect. Adding valid output descriptions invalidated the incidental count while preserving the per-header comparison.

## Options and trade-offs

Updating the literal count would fix this instance cheaply but repeat the trap on the next catalog addition. Removing all checks would lose meaningful descriptor compatibility coverage. Requiring actual output and comparing every emitted header keeps that coverage with small test effort. A declared completeness inventory could protect a genuinely missing operation, but a new inventory should not be invented merely to retain a numeric gate. Linux semantics, stock checks and runtime performance are unchanged; [Design P1/P2](../design.md) still requires C++ compiler descriptions matching the pinned L1.

## Decision and rule location

[test_koperation_data.py](../../tools/componentizer/plan/test_koperation_data.py) checks nonempty output and exact pinned data. [AGENTS.md Execution evidence](../../AGENTS.md) excludes checks without a real property; [Design Compilation](../design.md) owns operation semantics. This file records the stale assertion without imposing another count rule.

## Notice it early

Name the property each catalog assertion protects. Exercise an actual descriptor addition and distinguish valid extra output from empty, incompatible or missing required data.

## Related lessons

[Unlocked carry contract](unlocked-bit-carry-contract.md), [unnecessary admission gates](unnecessary-admission-gates.md), [unwired regression tests](unwired-regression-tests.md), [frozen compiler header layout](frozen-compiler-header-layout.md).
