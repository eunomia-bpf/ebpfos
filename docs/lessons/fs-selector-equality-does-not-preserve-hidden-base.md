# Equal FS selectors do not establish equal full segment state

The [native selector/base prototype](../../experiments/proto/fs-selector-base-restore/README.md)
executed 256 calls in a four-vCPU KVM guest, including 128 hard-timer calls.
Its analysis cites `results/px3-fs-selector-base-restore-20261010-01/`; the
adjacent [261-row CSV](../../experiments/proto/fs-selector-base-restore/measurements.csv)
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
context obligations in [design.md](../design.md); it adds no verifier rule.
No BPF admission or whole-kernel execution was tested.
