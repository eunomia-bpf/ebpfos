# A PTE value's integer type must match its print format

A diagnostic format needs the actual C argument type, even when two integer
types have equal width. A failed probe build must remain separate from the
later guest observations its corrected successor collects.

## What happened

On 2026-10-10 [c39641927](https://github.com/eunomia-bpf/ebpfos/commit/c39641927354ac8273c485d601e74a8f714ac4b6)
published the initial failure and corrected native PTE control. The
[failed-build analysis and diagnostic CSV](../history/data/px3-pte-access-dirty-rearm-20261010-01.md)
retain GCC 13.3.0, frozen `b809cfaaf37b` headers, the exact format diagnostic
and cascading make failures, with no KVM invocation in the first attempt.

The first [PTE A/D prototype](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/analysis.md)
build stopped before KVM: `%llu` expected `unsigned long long`, but
`pte_val(original)` had type `pteval_t`, an `unsigned long` in the frozen
x86-64 `arch/x86/include/asm/pgtable_64_types.h`. Equal integer width does
not make the C types interchangeable for format checking. Casting only
the printed value to `unsigned long long` fixes the diagnostic without
changing the PTE operation. No warning flag was disabled.

The README analyzes `results/px3-pte-access-dirty-rearm-20261010-01/`
and the subsequent `...20261010-02/` KVM run. Its adjacent
[CSV](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/measurements.csv)
retains the original diagnostic and failed make command; compressed raw
retains original source and frozen headers. The first build supplies no
execution result, and this type fact adds no compiler/verifier rule.

## Root cause

The format checked `unsigned long long`, while the frozen headers supplied
`unsigned long`. Width equality did not satisfy C format type checking, and
warnings-as-errors stopped the module before execution. The
[original diagnostic](../history/data/px3-pte-access-dirty-rearm-20261010-01.build-attempt.csv)
establishes the cause without attributing it to the PTE operation or verifier.

## Options and trade-offs

The choices are inferred from the diagnostic and repaired source. Casting
the displayed value to the format's type is a small presentation-only repair
and leaves native PTE operations unchanged. Matching the actual typedef with
an appropriate format could also work, but requires checking the configured
headers rather than assuming widths determine variadic types. Suppressing the
warning is less effort initially but hides a real diagnostic contract error;
changing the PTE's representation broadens scope unnecessarily. None changes
stock acceptance or runtime performance. Accurate host/guest separation and
source-faithful observations fit [Design Measurement and P4](../../docs/design.md);
no product compiler lowering or new admission follows from a successful build.

## Decision and rule location

The display-only cast lives in the
[prototype probe](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/probe.c).
[AGENTS.md Execution evidence](../../AGENTS.md) owns honest outcome reporting;
the later run's PTE facts live in their own lesson rather than being credited
to the failed build.

## Notice it early

Read the configured typedef and the first compiler diagnostic before the
cascading make errors. Keep original source, command and exit status alongside
the corrected build; record whether KVM ever started. The
[paired attempt assessment](../history/data/px3-pte-access-dirty-rearm-20261010-02.md)
preserves that boundary.

## Related lessons

[PTE accessed/dirty state](cleared-pte-bits-do-not-reset-cached-translation.md),
[physical call ABI](bpf-call-abi.md),
[prototype module toolchain](prototype-module-toolchain.md).


## Optimized-save page-replacement recurrence

The [first page-replacement attempt](../history/data/px3-xsaveopt-page-replacement-20261010-01.md) repeats this format/type mismatch with pte_val(READ_ONCE(*ptep)). [Failed-build extract](../history/data/px3-xsaveopt-page-replacement-20261010-01.failed-build.csv) retains the native GCC diagnostic and no-guest outcome. The successor casts only that printed argument to u64, matching `%llu` in these headers; [the second run](../history/data/px3-xsaveopt-page-replacement-20261010-02.md) separately supplies actual KVM saved-state observations. No warning or PTE instruction is changed.
