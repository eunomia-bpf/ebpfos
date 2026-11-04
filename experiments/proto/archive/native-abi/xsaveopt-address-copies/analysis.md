# Equal saved bytes did not remove XSAVEOPT's address dependency

The question was whether changing the save destination relative to the last
restore address changes optimized writes when saved bytes and current vector
values are equal. It did in this AMD/KVM control: standard-history same-
address saves retained overwritten payload; different-address saves refreshed
selected words. The [adjacent CSV](measurements.csv) retains 389 rows /
497,640 bytes: 384 cases plus setup/result/CPU/exit and a watchdog notice.

## Run and setup

`results/px3-xsaveopt-address-copies-20261010-01/` retains one real KVM guest,
one module initialization, exit 0, 384 native task pairs / 768 studied saves,
and zero state/register/flag/context check failures. Fourteen gzip files
(total 15,756,424 bytes) contain executed sources, frozen build source,
commands/build/disassembly, module, configuration/image compiler, host
identity, QEMU command, console, guest logs, summary and independent audit.
Raw remains retained. Canonical IR, BTF and boot images were not copied.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42; frozen module headers came from
`b809cfaaf37b`. QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512` with
host Linux `6.8.0-124-generic`. The guest reported AuthenticAMD / AMD EPYC
7R12. CPUID supported XSAVEOPT/XSAVEC; supported mask and XCR0 were 7,
enabled size 832, AVX offset/size 576/256. No verifier, BPF program or JIT ran.

Five aligned, mapped 4 KiB pages hold original state, seed A (`initial`),
seed B (`twin`), fresh reference and before snapshot. A/B are independently
allocated pages, not virtual aliases. A CPU-1 kthread owns the task-side FPU
via `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
One IRQ-disabled assembly block captures original YMM0/MXCSR, saves original
state with XSAVE64 mask 7, restores initial state, loads known nonzero YMM0
words and MXCSR `0x3f80`, and saves seed A with XSAVE64 or XSAVEC64 mask 7.

It copies all 4 KiB of A to B, restores A or B with mask 7, records the seed
headers, then scalar-overwrites both pages' words at 160/168/576/584 with
filler. It compares all 512 eight-byte words using REPE CMPSQ, recording
`copies_equal`, copies the chosen destination to the before snapshot, and
captures YMM0/MXCSR. Fresh reference XSAVE64 and XSAVEOPT64 to A or B use
masks 2/4/7. Post-save values are captured; the valid original image is
restored before ordinary C resumes. No vector write or restore intervenes
after the seed restore and before the studied saves. No overwritten image
is restored again. Counts exclude 768 original/seed saves and 1,152 initial/
seed/original restores.

## Observed address effects

Mode bits encode compacted format (bit 0), restore from B (bit 1), and save
to B (bit 2). Each mode has 48 pairs: three save masks × two fillers
(`0x5a`/`0xa5`) × eight trials. Both seed pages compare equal over all 4 KiB
in every case. Every seed has XSTATE_BV=6; XCOMP_BV is 0 for standard or
bit63 plus 7 for compacted.

| Mode | Last restore | Save destination | XSAVEOPT changed bytes for masks 2/4/7 |
|---|---|---|---|
| 0 | Standard A | A | 0 / 0 / 0 |
| 1 | Compacted A | A | 16 / 16 / 32 |
| 2 | Standard B | A | 16 / 16 / 32 |
| 3 | Compacted B | A | 16 / 16 / 32 |
| 4 | Standard A | B | 16 / 16 / 32 |
| 5 | Compacted A | B | 16 / 16 / 32 |
| 6 | Standard B | B | 0 / 0 / 0 |
| 7 | Compacted B | B | 16 / 16 / 32 |

Every table entry covers 16 pairs. All 96 standard-history same-address
saves retain the complete before image, including all four overwritten
words. All 96 standard-history different-address saves refresh selected
words, whether moving from A to B or B to A. Their unselected words retain
filler. All 192 compacted-history saves refresh selected words at both
addresses. No header byte changes in any optimized save: XSTATE_BV stays 6
and XCOMP_BV stays unchanged. These deliberately altered images are not
restored; payload differences are separate from the passing original-state
checks.

All 192 matched destination-switch pairs (modes 0↔4, 1↔5, 2↔6, 3↔7) have
equal measured pre-save YMM0/MXCSR, seed headers, and reconstructed 832-byte
before images. The 96 standard pairs change their observed payload writes
when the destination switches; the 96 compacted pairs refresh both ways.
Byte comparisons cannot reveal writes reproducing existing bytes and do not
establish a complete physical write footprint.

Fresh reference XSAVE stores selected current words in all 384 pairs,
changing 264–265 filler bytes for masks 2/4 and 673 for mask 7. All studied
saves preserve reserved header bytes 528–575 and bytes beyond the 832-byte
state span; all record MXCSR `0x3f80`, including 256 AVX-only saves (128
reference/optimized pairs). Reference headers keep filler in XCOMP_BV and
unselected XSTATE_BV bits; they are never restore inputs.

Intel specifies the linear address as part of recorded restore history;
XSAVEOPT's modified-state optimization requires a matching destination and
recorded standard format. The observations agree with that dependency.
Unmodified tracking can be conservative, so omission on this processor is
not a guarantee on another implementation.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

This strengthens the earlier fresh-destination comparison by measuring equal
before images, swapping both restore and save addresses, and retaining the
same physical YMM0/MXCSR values. Within each case both pages are exact copies;
standard versus compacted seed-save opcodes and unused initial x87 bytes still
differ. Only AVX extends legacy state, with coincident format offsets at 576.
No larger-layout conversion, virtual-alias behavior, independently captured
state for every physical register, altered-image restore or fault atomicity
was established. Changing a Linux optimized save's destination cannot be
justified by image-byte equality alone.

## Checks, notices and timing

Prepared YMM0/MXCSR remain equal through both saves; restored/caller values
match captured originals. Both saves preserve full RAX/RDX/address inputs
and flags. CPU 1, task context, owned-FPU preemption count 513, IRQ-disabled
windows and returned IRQ/preemption/page-fault state checks pass. There was
no build warning, guest BUG/WARNING, failed attempt, log loss or transport
recovery. Executed sources remain unchanged.

CSV/raw retain `clocksource: Watchdog remote CPU 1 read timed out` at guest
2.716161 seconds, before setup at 2.915343; result is at 3.053283. This notice
adds no failure to the native checks. The paired window has minimum/median/
maximum 1,090/1,120/23,260 ns. The maximum is mode 2, mask 7, filler `0x5a`,
trial 1; checks pass and its cause is unestablished. No attribution to the
pre-probe watchdog follows. Timing includes original save, initial/seed
restores, seed preparation/save, 4 KiB seed copy, overwrites, 4 KiB comparison,
before copy, snapshots, both saves, original restore and clock overhead.
It is not an isolated opcode price or native/eBPF speed comparison.

The independent audit joins 19,584 raw case records (51/case), reconstructs
three 832-byte images from thirteen 64-byte chunks each, recalculates counts/
104-byte bitmaps, and matches every CSV scalar against raw. It checks matrix
coverage, headers, selected/unselected words, full-page equality verdicts,
matched before images, input/flag preservation, original restoration, exit
status and gzip integrity. The longest raw line is 424 characters. CSV keeps
words, headers, equality verdicts, change bitmaps/counts and timings; full
images remain compressed raw.

This extends the [existing restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
No product lowering, verifier extension, interrupt-side ownership or boot
result follows; source operations and their address history remain relevant.
