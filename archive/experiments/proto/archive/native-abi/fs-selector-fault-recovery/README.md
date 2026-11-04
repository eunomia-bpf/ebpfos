# Failed FS-selector loads and recovery effects

Question: does the same faulting MOV-to-FS instruction preserve the full
FS base under ordinary recovery but clear it under Linux's clear-FS recovery?

Setup: one native module in a four-vCPU KVM guest, worker bound to CPU 1.
Two exception-table types × four installed bases × four attempted selectors
× eight trials × task/hard-timer context give 512 calls and 256 pinned hard
timers. Bases are zero, `0x89abcdef`, `0x0000000189abcdef` and a private mapped
kernel page. Selectors are zero, `__KERNEL_DS=24`, that selector with RPL 3
(`27`), and `0xfff8`. SGDT reports limit 127 in every case, establishing that
the last selector index is outside the table.

Each IRQ-disabled assembly window saves the actual worker selector/base,
installs the test base with selector zero, and executes MOV FS with either
`EX_TYPE_DEFAULT=1` or `EX_TYPE_CLEAR_FS=5`. Both fixups reach the same local
fault marker and continuation. Linux's actual native exception handler runs;
there is no replacement handler or verifier. Complete selector/base and flag
reads precede cleanup. The original selector is restored before its full
base, within the assembly block. Separate RDMSR snapshots check restoration.
GS stays untouched; the probe performs no memory access through FS. Timers
and the worker are joined before module removal.

Result, one real KVM initialization, guest exit 0:

| Cases | Ordinary recovery | Clear-FS recovery |
|---|---|---|
| Invalid selectors 27 / `0xfff8` | 128 recoveries retain the complete installed base | 128 recoveries return base zero |
| Same invalid-selector inputs paired across types | 96 of 128 pairs differ in base; final selector is zero in both | Zero-input pairs have equal final state despite faulting |
| Valid zero / kernel-data selectors | 128 calls succeed with base zero | 128 calls succeed with base zero |

All 512 full initial/restored bases, selector, flag and context checks pass.
Original/restored base and selector are zero in this worker. Task preemption
count is 1; hard entries have hard-IRQ mask 65,536 and counts 65,537/65,538.
Entry IRQ state is restored; window IRQs are disabled; page-fault-disable
counts remain zero. The guest reports `X86_BUG_NULL_SEG=0`. No build warnings,
guest warnings, BUGs, watchdog notices, timeouts or assertion failures occurred.
The exception vector/error code was not recorded; the measured fault marker
establishes that the registered recovery ran.

An initial **host audit** failed by assuming the module had exactly two
exception records. Actual emitted types are `[9, 1, 9, 5]`: the two additional
type-9 records come from inline RDMSR reads. The failed audit and executed
scripts are compressed in the raw directory. The corrected audit checks the
relevant types, retains the other records and verifies all 1,538 raw semantic
records against the CSV. No second guest was needed. The CSV includes this
host diagnostic and the four/two record counts.

Task/hard median fault windows are 1,740/2,140 ns with ordinary recovery and
1,760/2,190 ns with clear-FS recovery. Successful windows have medians
150/175 ns and 160/175 ns respectively. Fault-window maxima are 23,380/7,670 ns
ordinary and 2,420/2,620 ns clear-FS. These include base save/installation,
dispatch, snapshots, cleanup and clocks; they are not standalone instruction
costs or a compiled/native comparison. Largest timer wait is 586,690 ns,
including the requested 500,000 ns delay; outlier causes were not traced.

What it teaches: opcode and failed-write semantics do not describe the entire
source operation. Exception-table type selects additional machine-state
effects, even when the visible selector and continuation agree. The compiler
must preserve the original recovery contract. Frozen Linux
`b809cfaaf37b:arch/x86/mm/extable.c` and `arch/x86/include/asm/segment.h`, retained
in the raw source archive, implement the clear-FS handler and attach it to
`__loadsegment_fs()`. [Upstream handler source](https://github.com/torvalds/linux/blob/master/arch/x86/mm/extable.c)
also shows the explicit selector clear before continuation. This is native
AMD/KVM evidence, with no BPF program, admission, JIT, scheduler switch, user
entry or NMI protocol tested.

Raw: `results/px3-fs-selector-fault-recovery-20261010-01/` (16 compressed files,
retained). This README is its analysis; [measurements.csv](measurements.csv)
contains all 517 key rows, 103,208 bytes. The existing image is read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source are `b809cfaaf37b`; module/image
compiler GCC 13.3.0, image linker GNU ld 2.42; QEMU 8.2.2 with
`-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12. No canonical IR, BTF or image
was copied. No whole-image batch ran.

Reproduce from the repository root using a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/fs-selector-fault-recovery/run.py --out results/px3-fs-selector-fault-recovery-<new-run>
python3 archive/experiments/proto/archive/native-abi/fs-selector-fault-recovery/analyze.py --out results/px3-fs-selector-fault-recovery-<new-run>
```
