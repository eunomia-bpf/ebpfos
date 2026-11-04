# FS selector and base restore order

Question: does restoring the visible FS selector restore its full base, and
can selector/base restoration be reordered or removed when selectors match?

Setup: one native module in a four-vCPU KVM guest. A worker bound to CPU 1
tests four sequences, four installed bases (zero, `0x89abcdef`,
`0x0000000189abcdef`, a private mapped kernel page), eight trials and two
contexts: 256 calls, including 128 pinned hard timers. Every window begins
with selector zero and the full selected base, verified by direct reads.
GS is untouched; there is no memory access through FS.

An IRQ-disabled assembly window saves the actual worker selector/base,
installs the test base with WRFSBASE, executes the sequence, and reads the
visible selector and full base before, during and after it. It then restores
the actual selector followed by the original base before returning to C.
Independent RDMSR snapshots check the original/restored base. Timer
cancellation and worker joining precede module removal.

Result, one real KVM initialization, guest exit 0:

| Mode | Sequence after installing test base | Calls | Final full base |
|---|---|---:|---|
| 0 | MOV FS, zero (already selected) | 64 | Zero; loses all 48 nonzero inputs |
| 1 | MOV FS, kernel-data selector; MOV FS, zero | 64 | Zero; loses all 48 nonzero inputs |
| 2 | Kernel-data selector; zero selector; WRFSBASE saved test base | 64 | Retains all 64 inputs |
| 3 | WRFSBASE saved test base; kernel-data selector; zero selector | 64 | Zero; loses all 48 nonzero inputs |

All 256 visible selector comparisons before/after are equal to zero,
including every lost base. The 192 nonnull intermediate loads select
`__KERNEL_DS=24` and produce base zero. The guest reports
`X86_BUG_NULL_SEG=0`; the null-load result is an observation for this guest,
not a universal result for other processors.

The independent analysis recomputes the ordered/reversed base results,
tallies the null-load observations and compares every CSV field with all
770 raw setup/case/state/tail/result records. All full original/restored
bases (zero in this worker), selectors, flags and context checks pass.
Task preemption count is 1; hard callbacks have hard-IRQ mask 65,536 and
counts 65,537/65,538. Window IRQs are disabled, entry IRQ state is restored,
and page-fault-disable counts remain zero. No build warnings, BUGs or
assertion failures occurred. One clock-watchdog remote-read timeout remains
in the raw log and CSV.

Measured task/hard median windows are 170/170 ns for mode 0, 180/190 ns for
mode 1, 190/210 ns for ordered restoration and 190/200 ns for reversed
restoration. All windows span 160–350 ns. They include save, initial base
installation, sequence dispatch, intermediate/final reads, flag snapshots,
cleanup and clocks; these are not standalone instruction costs or a
compiled/native comparison. The largest timer wait is 4,462,840 ns, including
the requested 500,000 ns delay; the cause of longer waits was not traced.

What it teaches: visible selector equality does not establish complete
segment-state equality. A same-selector write still has machine effects;
the compiler must retain descriptor/base effects and source ordering.
Restoring the selector before the full base avoids the demonstrated loss.
[Intel's FSGSBASE guidance](https://www.intel.com/content/www/us/en/developer/articles/technical/software-security-guidance/best-practices/guidance-enabling-fsgsbase.html)
requires treating selector and base separately. The frozen Linux
`arch/x86/kernel/process_64.c` retained in the raw source archive does so in
`save_fsgs()` and `x86_fsgsbase_load()`, with selector loads before base writes
and separate legacy null-segment handling. This control does not execute
the scheduler switch path, a user entry, NMI handling, or any BPF program,
verifier or JIT. It establishes no pointer authority from these scalar reads.

Raw: `results/px3-fs-selector-base-restore-20261010-01/` (12 compressed files,
retained). This README is its analysis; [measurements.csv](measurements.csv)
contains all 261 key rows, 48,339 bytes, including the watchdog notice.
The runner reads `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place:
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source are `b809cfaaf37b`; module/image
compiler GCC 13.3.0, image linker GNU ld 2.42; QEMU 8.2.2 with
`-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12. No canonical IR, BTF or image
was copied. No whole-image batch ran.

Reproduce from the repository root using a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/fs-selector-base-restore/run.py --out results/px3-fs-selector-base-restore-<new-run>
python3 archive/experiments/proto/archive/native-abi/fs-selector-base-restore/analyze.py --out results/px3-fs-selector-base-restore-<new-run>
```
