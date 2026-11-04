# Equal FS selectors do not establish equal full segment state

Visible selector equality can hide a changed segment base. Removing a
same-selector write or reordering selector/base restoration therefore needs
the complete machine-state contract, not just equal visible registers.

## What happened

On 2026-10-10 [004cd46bb](https://github.com/eunomia-bpf/ebpfos/commit/004cd46bb1872da73311187a07d8723fda910c36)
published these native controls. The [saved-run assessment](../history/data/px3-fs-selector-base-restore-20261010-01.md)
retains frozen `b809cfaaf37b` source/headers, GCC 13.3.0/GNU ld 2.42,
native Linux build #63, QEMU 8.2.2 and AMD EPYC 7R12.

The [native selector/base prototype](../../experiments/proto/archive/native-abi/fs-selector-base-restore/README.md)
executed 256 calls in a four-vCPU KVM guest, including 128 hard-timer calls.
Its analysis cites `results/px3-fs-selector-base-restore-20261010-01/`; the
adjacent [261-row CSV](../../experiments/proto/archive/native-abi/fs-selector-base-restore/measurements.csv)
retains full values, context checks, timings and a clock-watchdog notice.

Every call began with selector zero and an explicitly installed base. In
all 48 nonzero null-reload cases, MOV FS, zero erased that base while leaving
the selector equal to its original value. A kernel-data selector reload
followed by the zero selector also lost every nonzero base. Restoring
selectors first and then writing the full base preserved all 64 inputs;
reversing that order lost all 48 nonzero inputs. Final visible selectors
were zero in every case, so comparing them alone missed the loss.

The guest reports `X86_BUG_NULL_SEG=0`; the measured null-load behavior is
not asserted for other processors. Intermediate nonnull loads select
`__KERNEL_DS=24` and expose its zero base. Full original/restored values,
selectors, flags and context boundaries all pass independent checks. The
assembly window restores the actual worker state before returning to C.
There was no memory access through FS, scheduler switch or NMI test.

[Intel's FSGSBASE guidance](https://www.intel.com/content/www/us/en/developer/articles/technical/software-security-guidance/best-practices/guidance-enabling-fsgsbase.html)
describes managing selector and base separately. Frozen Linux source
`b809cfaaf37b:arch/x86/kernel/process_64.c`, retained in the raw source
archive, separately saves both and loads selectors before writing bases
in its FSGSBASE path; its legacy path also distinguishes null-segment
behavior. This source corroborates the state/order distinction, rather
than proving that the prototype executed Linux's switching path.

For lifting and context restoration, a selector write is a machine-state
operation, including its hidden descriptor/base effects. Equal visible
inputs do not justify removing it, and selector/base restores must keep
their source order. This follows the existing instruction-semantics and
context obligations in [design.md](../../docs/design.md); it adds no verifier rule.
No BPF admission or whole-kernel execution was tested.

## Root cause

A segment-selector load updates hidden descriptor/base state as well as
the visible selector. The paired restore orders and nonzero bases expose
the loss; zero-only tests would mask it. The measured guest's null-segment
behavior is bounded to its reported CPU condition. Inferring all processors
or Linux's full scheduler switch from this contained native window would
exceed the [complete state audit](../../experiments/proto/archive/native-abi/fs-selector-base-restore/README.md).

## Options and trade-offs

These compiler choices are inferred from the ordered controls. Treating
equal selector values as a removable assignment simplifies IR but loses
hidden effects. Modeling the selector load and base write separately, in
source order, preserves Linux's machine state with descriptor/CPU-condition
and restoration proof effort. Saving only the visible selector uses less
state but cannot restore the installed base; always replaying an invented
restore sequence can likewise change source behavior. A scalar base read
grants no stock pointer authority. [Design P1/P4/P7/P8](../../docs/design.md) requires
faithful KOperations and entry state; this control supplies no compiled
admission or product rule. Timing windows include save/install/read/cleanup
and clocks, so no standalone cost or optimized restore preference follows.

## Decision and rule location

The existing [instruction/context design](../../docs/design.md) owns complete state
and source ordering. The [native probe](../../experiments/proto/archive/native-abi/fs-selector-base-restore/probe.c)
records intermediate selectors/bases and restores actual state before C
resumes. It is a bounded oracle for future lifting, not a scheduler-switch,
user-entry or NMI protocol.

## Notice it early

Use nonzero high-bit bases and inspect both intermediate and final selector/base
values. Pair null reload, nonnull-then-null and opposite restore orders; retain
original/restored RDMSR checks and CPU null-segment status. The
[CSV](../../experiments/proto/archive/native-abi/fs-selector-base-restore/measurements.csv) keeps
the watchdog notice and untraced timing outliers rather than declaring bounds.

## Related lessons

[FS-base width and authority](fsbase-width-and-canonicality-do-not-grant-pointer-authority.md),
[selector fault recovery](fs-selector-fault-recovery-changes-hidden-base.md),
[active GS ownership](gs-and-nmi-entry-state.md#swapgs-active-base-state).
