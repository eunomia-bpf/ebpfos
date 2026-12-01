# Inline MSR reads add their own exception records

An exception-table size expectation based only on explicit test instructions
can reject a valid completed experiment when inline accessors emit records too.

## What happened

On 2026-10-10 [c07eab406](https://github.com/eunomia-bpf/ebpfos/commit/c07eab406bcc0d686f6da027a260443399b0e418)
retained the initial failed host audit and its repair with the native result.

The first host audit of the
[selector-fault prototype](../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md)
asserted that its emitted exception table was exactly 24 bytes: two
12-byte entries for the two explicit selector-load sites. It failed after
the KVM guest had already completed all 512 calls with zero failures.

The emitted module has four entries, types `[9, 1, 9, 5]`. The two type-9
entries come from the separate inline RDMSR observations before and after
the assembly window. Frozen
`b809cfaaf37b:arch/x86/include/asm/msr.h` implements `__rdmsr()` with an
`EX_TYPE_RDMSR` exception-table entry; `native_read_msr()` uses that primitive.
They remain present even though this control exercised valid FS-base reads.

Raw `results/px3-fs-selector-fault-recovery-20261010-01/` retains the original
executed runner/auditor, first assertion traceback, actual module and
corrected analysis. The adjacent
[CSV](../experiments/proto/archive/native-abi/fs-selector-fault-recovery/measurements.csv)
contains the host diagnostic and four total/two MSR record counts. The
corrected audit checks the relevant type-1/type-5 entries and reports all
entries. It no longer requires unrelated inline helpers to contribute none.
No second guest run or product change was needed.

An emitted exception table includes the compiled inline accessors, not just
the explicitly studied source sites. Inspect the actual entries and their
source operations before imposing a table-size expectation. This is a
fixture/toolchain fact; the current execution-evidence rule stays in
[CONTRIBUTING.md](../../CONTRIBUTING.md).

## Root cause

The table expectation counted the two written selector sites but omitted
compiled inline read helpers. Their type-9 entries exist even when the tested
MSR accesses succeed. The [producer's source and module audit](../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md)
establish the cause; no failed guest behavior was inferred from the assertion.

## Options and trade-offs

An exact two-entry check is simple but asserts an incorrect compiled layout.
Inspecting all records and checking the relevant type-1/type-5 source sites
costs decoding effort and preserves the actual recovery semantics. Disabling
inline recovery records to fit the expectation would change Linux behavior.
Discarding the completed guest and rerunning would spend guest time without
repairing the host assumption. Rechecking its retained module/logs preserves
the observed result without claiming new execution. These choices are inferred
from this failure; [Design Compilation](../../docs/design.md) requires source instruction
and section semantics, with ordinary stock admission still separate. No
compiled performance or verifier gain follows from fixing the auditor.

## Decision and rule location

The [corrected host audit and CSV](../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md)
check actual relevant records and report the complete table. [CONTRIBUTING.md execution
evidence](../../CONTRIBUTING.md) owns honest failed/successful stage attribution;
this fixture repair adds no product gate.

## Notice it early

Disassemble/list emitted records, map each to source helpers, and distinguish
host assertion failure from the completed guest outcome. Preserve the initial
traceback and exact repaired audit instead of rerunning to erase the failure.
[Retained key evidence](../experiments/proto/archive/native-abi/fs-selector-fault-recovery/measurements.csv).

## Related lessons

[Exception-table types](exception-table-types.md),
[selector fault recovery](fs-selector-fault-recovery-changes-hidden-base.md),
[safe MSR reads](msr-safe-fault-status.md).
