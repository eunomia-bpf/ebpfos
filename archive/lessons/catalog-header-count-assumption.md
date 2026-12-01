# A fixed header count rejected the compiler's complete catalog

A test can reject a valid compiler catalog because it hard-codes an old output count. Counting files is not the same property as checking that every emitted operation description matches the pinned kernel data.

## What happened

On 2026-10-10 [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8) recorded a legacy generated-data test expecting eleven headers while the C++ catalog emitted twenty-two. The correction requires a nonempty output and retains exact comparison of every emitted header with its pinned kernel data; both outputs remain in `results/p-local-carry-20261010.tar.gz`. The [test diff](https://github.com/eunomia-bpf/ebpfos/blob/9064e0f8/tools/componentizer/plan/test_koperation_data.py) shows only the obsolete count assertion changed.

This is a host diagnostic correction. The carry operation's native/eBPF differential and zero original scoped admissions are separate evidence in [the unlocked carry lesson](unlocked-bit-carry-contract.md), not outcomes earned by this assertion change.

## Root cause

The test encoded the previous catalog's size instead of the data compatibility it needed to protect. Adding valid output descriptions invalidated the incidental count while preserving the per-header comparison.

## Options and trade-offs

Updating the literal count would fix this instance cheaply but repeat the trap on the next catalog addition. Removing all checks would lose meaningful descriptor compatibility coverage. Requiring actual output and comparing every emitted header keeps that coverage with small test effort. A declared completeness inventory could protect a genuinely missing operation, but a new inventory should not be invented merely to retain a numeric gate. Linux semantics, stock checks and runtime performance are unchanged; [Design P1/P2](../../docs/design.md) still requires C++ compiler descriptions matching the pinned L1.

## Decision and rule location

[test_koperation_data.py](../../tools/componentizer/plan/test_koperation_data.py) checks nonempty output and exact pinned data. [AGENTS.md Execution evidence](../../AGENTS.md) excludes checks without a real property; [Design Compilation](../../docs/design.md) owns operation semantics. This file records the stale assertion without imposing another count rule.

## Notice it early

Name the property each catalog assertion protects. Exercise an actual descriptor addition and distinguish valid extra output from empty, incompatible or missing required data.

## Opcode-count recurrence, 2026-10-11

The selector-read family exposed a second literal count in the same test:
`test_encoding_binds_control_register_and_scope` expected twenty recipes,
while the complete MC catalog emitted forty-six. Remove that assertion;
retain exact CR encodings, descriptor ABI/encoding agreement, source-scope
requirements and rejection of extra bytes or fixups. All three scoped
catalog methods then pass. Initial and corrected host logs are retained in
`results/p-segment-read-20261011.tar.gz`; the [assembly report and CSV](../../experiments/p-asm-files/BATCH.md)
keep this diagnostic repair separate from stock admission and differential
execution. Updating the count to forty-six would repeat the same trap.

## IR assertion recurrence, 2026-10-11

The narrow-XCHG host screen on 2026-10-11 repeated the incidental-output
trap: its first wide regression assertion expected `atomicrmw xchg` and
no inline assembly. The existing compiler correctly emitted four
`atomicrmw volatile xchg` operations and eight empty memory barriers.
The corrected check retains volatile exchanges and their barriers and
compares complete BPF object bytes between the frozen arms; they match.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cites
`results/p-narrow-xchg-20261011.tar.gz`, including
`wide-regression-initial-failure.json` and the final comparison. This is
a host test correction, with no KVM or admission credit.

## Related lessons

[Unlocked carry contract](unlocked-bit-carry-contract.md), [unnecessary admission gates](unnecessary-admission-gates.md), [unwired regression tests](unwired-regression-tests.md), [frozen compiler header layout](../../docs/dev/lessons/frozen-compiler-header-layout.md).


## Native runtime catalog counts, 2026-10-16

The [combined native export replay/CSVs](../experiments/p-asm-files/native-current-exports-20261016/analysis.md) first compares checked-dispatch metadata to15,519, the address-array count. These are different sets: SC’s actual guest reports24,635 metadata entries/15,492 callable addresses; adding the three direct exports reports24,637/15,492. The first readback stops after a successful guest. Correct the reader against actual metadata and retain complete old prototype/ID comparisons and all inherited native guard controls; do not rerun execution to repair a host assertion or expand callable permissions to satisfy a count. The same captured guest supplies the corrected readback, separately from the later final-storage image boot.
