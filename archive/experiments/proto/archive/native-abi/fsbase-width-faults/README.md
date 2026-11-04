# FS-base widths and fault results

Question: can a segment-base KOperation treat its 32-bit and 64-bit forms
as the same address operation, and does successful installation establish
that the address is mapped?

Setup: one native module in a four-vCPU KVM guest, with a worker bound to
CPU 1. Each of six input values is written with WRFSBASE r32 and r64,
eight times in task context and eight from a pinned hard timer: 192 calls,
96 timers. Inputs are zero, `0x89abcdef`, `0x0000000189abcdef`, a private
mapped page, its unmapped guard page, and `0x0100000089abcdef` (noncanonical
at both 48 and 57 address bits). The page-table inspection establishes the
mapped/guard distinction; the probe never accesses memory through FS.

An IRQ-disabled assembly window saves the original FS base, installs
`0x12345000`, attempts the selected write with native exception-table
recovery, reads the base with both RDFSBASE widths into registers initialized
to `0xdecafbad12345678`, and restores the original base before returning to
C. Separate RDMSR observations check the original/restored value. GS stays
untouched. Timer cancellation and worker joining precede module removal.

Result, one real KVM initialization, guest exit 0:

| Observation | Calls | Result |
|---|---:|---|
| All 32-bit writes | 96 | Install the low 32 input bits, zeroing the upper base bits; 64 calls actually lose nonzero upper bits |
| 64-bit writes of canonical inputs | 80 | Preserve the complete input; this includes 16 writes of the unmapped guard address |
| 64-bit noncanonical writes | 16 | Exception-table recovery; both subsequent reads retain the installed baseline |
| All 32-bit reads | 192 | Clear the destination upper half; 48 differ from the paired full read |
| All restore, selector, flags and context checks | 192 | Pass; original/restored base and selector are zero in this worker |

The independent analysis recomputes all complete base/read values and
compares every CSV field against all 578 raw setup/case/state/tail/result
records. Task preemption count is 1; hard callbacks have hard-IRQ mask
65,536 and counts 65,537/65,538. Entry IRQ state is restored, window IRQs
are disabled, and page-fault-disable counts remain zero. No build warnings,
BUGs or assertion failures occurred. One clock-watchdog remote-read timeout
is retained in the CSV and raw log.

Successful measured windows have median 90 ns in either context. Faulting
windows have task/hard medians 3,815/4,445 ns and maxima 130,150/19,800 ns.
These include save, baseline installation, dispatch, paired reads, flag
snapshots, restoration and clocks; they are not standalone instruction
costs or a compiled/native comparison. The largest timer wait is 3,311,610 ns,
including the requested 500,000 ns delay. The cause of timing outliers was
not traced.

What it teaches: base reads return address bits, without object authority.
Canonicality and operand width are separate from mapping and lifetime.
The compiler must retain the actual write width and the failed-write state
transition. A pointer use needs its own typed base and bounds; a successful
base write cannot supply those facts. Intel documents the
[write width, unchanged flags and noncanonical exception](https://cdrdv2-public.intel.com/874247/334569-090-sdm-vol-2d.pdf#page=9)
and the [read width](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=532).
The 16 recoveries agree with the documented #GP contract; this control does
not record the exception vector. It runs native AMD/KVM instructions, with
no BPF program, verifier, JIT, GS ownership test, NMI protocol or user entry.

Raw: `results/px3-fsbase-width-faults-20261010-01/` (12 compressed files,
retained). This README is its analysis; [measurements.csv](measurements.csv)
contains all 197 key rows, 41,019 bytes, including the watchdog notice.
The runner reads `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place:
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers are `b809cfaaf37b`; module/image
compiler GCC 13.3.0, image linker GNU ld 2.42; QEMU 8.2.2 with
`-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12. No canonical IR, BTF or image
was copied. No whole-image batch ran.

Reproduce from the repository root using a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/fsbase-width-faults/run.py --out results/px3-fsbase-width-faults-<new-run>
python3 archive/experiments/proto/archive/native-abi/fsbase-width-faults/analyze.py --out results/px3-fsbase-width-faults-<new-run>
```
