# Inline MSR reads add their own exception records

The first host audit of the
[selector-fault prototype](../../experiments/proto/fs-selector-fault-recovery/README.md)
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
[CSV](../../experiments/proto/fs-selector-fault-recovery/measurements.csv)
contains the host diagnostic and four total/two MSR record counts. The
corrected audit checks the relevant type-1/type-5 entries and reports all
entries. It no longer requires unrelated inline helpers to contribute none.
No second guest run or product change was needed.

An emitted exception table includes the compiled inline accessors, not just
the explicitly studied source sites. Inspect the actual entries and their
source operations before imposing a table-size expectation. This is a
fixture/toolchain fact; the current execution-evidence rule stays in
[AGENTS.md](../../AGENTS.md).
