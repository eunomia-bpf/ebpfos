# Editing a saved header did not reset XSAVEOPT's reuse

The question was whether the current saved header can override the history
established by an earlier restore. It did not in this AMD/KVM control:
changing XCOMP_BV after restore did not reverse the measured payload reuse,
and clearing XSTATE_BV could cause presence bits to be set again without
refreshing payload. The [adjacent CSV](measurements.csv) has 292 rows,
365,388 bytes: 288 cases plus setup/result/CPU/exit.

## Run and setup

`results/px3-xsaveopt-header-edits-20261010-01/` contains one real KVM guest,
one module initialization, exit 0, 288 pairs / 576 studied saves, and zero
state/register/flag/context failures. Fourteen gzip files retain executed
sources, frozen build source, commands/build/disassembly, module,
configuration/image compiler, host description, QEMU command, console, guest
logs, summary and independent audit. Raw remains retained; the existing image
was read in place without copying canonical IR, BTF or boot images.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42. Module headers were frozen at
`b809cfaaf37b`. QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512`;
host Linux was `6.8.0-124-generic`. The guest identified AuthenticAMD / AMD
EPYC 7R12. CPUID advertised XSAVEOPT/XSAVEC; supported mask/XCR0 were 7,
enabled size 832, AVX offset/size 576/256. No BPF program, verifier or JIT ran.

Four aligned, fully mapped 4 KiB pages hold original state, a reused seed,
a fresh reference destination and a before snapshot. The `optimized` pointer
aliases the seed. A CPU-1 kthread owns the task-side FPU through
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
One IRQ-disabled assembly block saves original state, restores initial state
from a valid seed, loads four known nonzero YMM0 words and MXCSR `0x3f80`,
saves the seed using XSAVE64 or XSAVEC64 with mask 7, and restores that valid
seed using XRSTOR64 mask 7. The image's XSTATE_BV/XCOMP_BV are recorded
immediately afterward, before any diagnostic mutation.

It then overwrites the two saved XMM0 words at 160/168 and two saved YMM0
upper words at 576/584 with filler using scalar stores, applies the chosen
header edit, and copies the image to its before snapshot. It pairs fresh
reference XSAVE64 with XSAVEOPT64 back to the seed, captures state and
restores the valid original image before ordinary C resumes. No vector write
or restore intervenes between the seed restore and the studied saves. No
altered seed is restored again; no exception table or fault injection is
needed. Counts exclude 576 original/seed saves and 864 setup/original restores.
Original physical YMM0/MXCSR values are measured rather than assumed.

## Header edits and observed bytes

Even modes restore standard images (seed XCOMP_BV=0); odd modes restore
compacted images (seed XCOMP_BV=bit63|7). Every seed had XSTATE_BV=6 at restore,
with equal known YMM0/MXCSR values. Each mode uses masks 2/4/7, fillers
`0x5a`/`0xa5`, and eight trials: 48 pairs/mode, 16/mask. All saved vector slots
are overwritten in every mode; physical registers remain unchanged.

| Mode | Last valid restore | Header edit afterward | XSAVEOPT changed bytes for masks 2/4/7 | Payload outcome |
|---|---|---|---|---|
| 0 | Standard | None | 0 / 0 / 0 | All four words keep filler |
| 1 | Compacted | None | 16 / 16 / 32 | Selected words match registers |
| 2 | Standard | Set XCOMP_BV to bit63\|7 | 0 / 0 / 0 | All four words keep filler |
| 3 | Compacted | Clear XCOMP_BV to 0 | 16 / 16 / 32 | Selected words match registers |
| 4 | Standard | Clear XSTATE_BV to 0 | 1 / 1 / 1 | Presence bits updated; all four words keep filler |
| 5 | Compacted | Clear XSTATE_BV to 0 | 17 / 17 / 33 | Presence bits and selected words updated |

Mode 2's 48 cases retained the complete before image even though its current
format field was compacted. Mode 3's 48 cases wrote selected values despite
its current format field being standard. Their header edits did not reverse
the corresponding unedited mode-0/1 controls. All 192 matched control/edit
pairs (0↔2, 1↔3, 0↔4, 1↔5) had equal measured pre-save YMM0/MXCSR and equal
recorded seed headers at restore.

Clearing presence bits before the save produced XSTATE_BV=2/4/6 for masks
2/4/7 in all 96 mode-4/5 cases. In every mode-4 case, only byte 512 differed
from the before image: the header marked selected active state present again,
but its payload still held filler rather than current register values.
Mode 5 updated the same one header byte and selected vector words. These
are observed saved-image mismatches, not hidden register-check failures.
The altered images were not restored to measure what they would load.

All 144 standard-history cases retained their overwritten vector words,
while all 144 compacted-history cases refreshed selected words. Unselected
words kept filler. Reference XSAVE stored selected current words in all 288
cases, changing 264–265 filler bytes for mask 2/4 and 673 for mask 7.
Changed-byte counts compare XSAVEOPT with its before image and reference
XSAVE with its initial filler. They cannot detect writes that reproduce a
before value and are not a complete physical write footprint.

XSAVEOPT retained the current XCOMP_BV in every case, including the edited
fields in modes 2/3. It retained unselected XSTATE_BV bits and every reserved
header byte (528–575), and all bytes outside the 832-byte state span. All
studied saves stored MXCSR `0x3f80`, including all 192 AVX-only saves (96
reference, 96 optimized). Fresh reference headers retained filler in
unselected XSTATE_BV bits and XCOMP_BV; they were never restore inputs.

Intel describes XRSTOR recording execution/format information for later
modified-state optimization; XSAVEOPT's reuse condition uses that recorded
format, while its header update sets selected XSTATE_BV bits from current
state and leaves XCOMP_BV unchanged. The observed edits agree with this
separation between processor history and current memory metadata. Tracking
may conservatively save unchanged components on another implementation.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

Only AVX is enabled beyond legacy state, so standard and compacted AVX offsets
both equal 576. This is not a larger-layout conversion test. Standard and
compacted seed-save opcodes and unused initial x87 payload differ; the
comparison records matched YMM0/MXCSR and seed headers, not byte-identical
seeds or an independent capture of every physical register.

## Checks, timing and limits

Every case retained prepared YMM0/MXCSR through both saves, then restored/
caller values matched captured originals. Both saves retained full
RAX/RDX/address inputs and flags. CPU 1, task context, owned-FPU preemption
count 513, IRQ-disabled windows and returned preemption/IRQ/page-fault state
checks passed. No build warning, guest BUG/WARNING, watchdog notice, failed
attempt, transport recovery or missing record was observed. Executed sources
remain unchanged.

The complete paired window had minimum/median/maximum 540/560/3,140 ns.
The maximum was mode 1, mask 7, filler `0xa5`, trial 6; its state/context
checks passed, and no cause is established for it. Timing includes original
save, initial/seed restores, seed preparation/save, header/slot edits, a 4 KiB
before copy, snapshots, both saves, original restore and clock overhead.
It is not an isolated instruction price or native/eBPF comparison.

The independent audit joins 14,688 raw case records (51/case), reconstructs
reference/optimized/before images from thirteen 64-byte chunks each, recomputes
changed-byte counts/104-byte bitmaps, and matches every extracted scalar to
raw records. It checks complete matrix coverage, seed/edited/final headers,
known register/slot values, original restoration, flags, exit status and gzip
integrity. The longest raw line was 393 characters. CSV retains key words,
headers, counts, bitmaps and timing; full images remain compressed raw.

This extends the [existing restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history):
current header contents cannot establish refreshed payload or replace the
processor's history. No product transformation, verifier extension, new JIT,
interrupt-side ownership, fault atomicity, supervisor state, larger-layout
conversion or eBPF bootstrap was established.
