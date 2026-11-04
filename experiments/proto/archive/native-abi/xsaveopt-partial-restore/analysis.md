# A partial restore changed XSAVEOPT's component writes

Does a partial restore change optimized-save memory effects despite equal
current vector values and a reused destination? Yes in this AMD/KVM control:
standard restore selected which active components later retained overwritten
payload, while components excluded by that restore were refreshed. The
[adjacent CSV](measurements.csv) retains 484 rows / 610,101 bytes: 480 cases
plus setup/result/CPU/exit.

## Run and setup

`results/px3-xsaveopt-partial-restore-20261010-01/` retains one real KVM guest,
one module initialization, exit 0, 480 native task pairs / 960 studied saves,
and zero state/register/flag/context check failures. Fourteen gzip files
(total 15,855,109 bytes) contain executed sources, frozen build source,
commands/build/disassembly, module, configuration/image compiler, host
identity, QEMU command, console, guest logs, summary and independent audit.
Raw remains retained. Canonical IR, BTF and boot images were not copied.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42; frozen module headers came from
`b809cfaaf37b`. QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512` with
host Linux `6.8.0-124-generic`. The guest reported AuthenticAMD / AMD EPYC
7R12. CPUID supported XSAVEOPT/XSAVEC; supported mask and XCR0 were 7,
enabled size 832, AVX offset/size 576/256. No verifier, BPF program or JIT ran.

Four aligned, mapped 4 KiB pages hold original state, seed, fresh reference
and before snapshot. XSAVEOPT reuses the seed address. A CPU-1 kthread owns
the task-side FPU via `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with
preemption disabled. A closed IRQ-disabled assembly block captures original
YMM0/MXCSR, saves original state with XSAVE64 mask 7, restores initial state,
loads known nonzero YMM0 values and MXCSR `0x3f80`, and saves the seed with
XSAVE64 (even modes) or XSAVEC64 (odd modes), mask 7.

It restores that valid seed with mask 0/2/4/6/7, records its headers, then
scalar-overwrites four saved vector words at 160/168/576/584 with filler.
The header is not edited. It copies the seed to the before snapshot, measures
YMM0/MXCSR, saves a fresh reference with XSAVE64, and saves back to the seed
with XSAVEOPT64, using masks 2/4/7. Finally it captures post-save values and
restores the valid original image before ordinary C resumes. No vector write
or restore intervenes after the partial restore and before the studied saves.
The overwritten seed is never restored again. Counts exclude 960 original/
seed saves and 1,440 initial/seed/original restore instructions, including
zero-mask restores.

## Observed memory effects

Ten modes combine two formats and five restore masks; each has 48 pairs:
three save masks × two fillers (`0x5a`/`0xa5`) × eight trials. Every seed has
XSTATE_BV=6; XCOMP_BV is 0 for standard or bit63 plus 7 for compacted. All
432 comparisons of modes 1–9 with mode 0 at matched save mask/filler/trial
have equal measured pre-save YMM0/MXCSR. All vector slots begin overwritten.

| Last restore mask | Standard-history changed bytes for save masks 2/4/7 | Compacted-history changed bytes for save masks 2/4/7 |
|---|---|---|
| 0: none | 16 / 16 / 32 | 16 / 16 / 32 |
| 2: SSE | 0 / 16 / 16 | 16 / 16 / 32 |
| 4: AVX | 16 / 0 / 16 | 16 / 16 / 32 |
| 6: SSE+AVX | 0 / 0 / 0 | 16 / 16 / 32 |
| 7: all enabled | 0 / 0 / 0 | 16 / 16 / 32 |

Each table entry covers 16 pairs. For standard history, all 192 selected
vector-component instances also selected by restore retain both overwritten
words. All 128 selected component instances excluded by restore store both
current words. Thus a zero-mask restore leads to refreshed selected payload
in all 48 standard pairs despite physically equal values. In all 32
standard-history full-save pairs after SSE-only or AVX-only restore, one
component matches current registers while the other retains filler; their
XSTATE_BV still marks both present. Original-state checks remain separate
and pass: these are deliberate diagnostic image mismatches.

All 240 compacted-history pairs refresh selected payload: 320 selected
component instances, including those restored. Unselected words retain filler
in both formats. Reference XSAVE stores selected current words in all 480
pairs, changing 264–265 filler bytes for mask 2/4 and 673 for mask 7.
All 128 standard-history pairs with zero changed bytes retain the complete
before image. Across other optimized images, observed changes occur only in
the overwritten selected vector words. Byte comparisons cannot detect writes
that reproduce existing bytes, and are not a physical write-footprint proof.

XSAVEOPT keeps XSTATE_BV=6, retains XCOMP_BV, all reserved header bytes
528–575, and every byte beyond the 832-byte state span. Every studied save
stores MXCSR `0x3f80`, including 320 AVX-only saves (160 reference/optimized
pairs). Reference headers retain filler in XCOMP_BV and unselected XSTATE_BV
bits; these diagnostic destinations are never restored.

Intel specifies that XRSTOR marks unselected components modified, while
selected components may be tracked unmodified. XSAVEOPT can omit unmodified
payload when its destination and execution context match recorded standard
restore history; conservative tracking may still cause stores elsewhere.
The measured partial-mask distinction agrees with that component-specific
tracking, without establishing an omission guarantee on other processors.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

The last restore mask is therefore part of the relevant machine history.
Treating any restore as making every component unchanged would lose this
observed difference. Only AVX extends legacy state here; standard/compacted
AVX offsets coincide at 576. Seed opcodes and unused initial x87 payload
differ by format. Matched YMM0/MXCSR does not imply byte-identical seeds or
an independent capture of every physical register. Altered-image restoration,
larger-layout conversion and fault atomicity were not tested.

## Checks and timing

Prepared YMM0/MXCSR remain equal through both saves; restored/caller values
match captured originals in every case. Full RAX/RDX/address inputs and
flags are retained by both saves. CPU 1, task context, owned-FPU preemption
count 513, IRQ-disabled windows and returned IRQ/preemption/page-fault state
checks pass. No build warning, guest BUG/WARNING, watchdog notice, failed
attempt, log loss or transport recovery was observed. Executed sources are
unchanged. Setup/result guest timestamps are 2.034036/2.202172 seconds.

The complete paired window has minimum/median/maximum 500/530/1,590 ns. Its
maximum is the first case (mode 0, restore mask 0, save mask 2, filler `0x5a`,
trial 0); checks pass, and no cause is established. This includes original
save, initial/seed restores, seed preparation/save, overwrites, a 4 KiB copy,
register snapshots, both saves, original restore and clock overhead. It is
not an isolated opcode cost, speed ranking or native/eBPF comparison.

The independent audit joins 24,480 raw case records (51/case), reconstructs
three 832-byte images from thirteen 64-byte chunks each, recalculates counts/
104-byte bitmaps, and matches every CSV scalar against raw. It checks matrix
coverage, headers, selected/unselected words, register/flag preservation,
original restoration, exit status and gzip integrity. The longest raw line
is 397 characters. The CSV keeps words, headers, change bitmaps/counts and
per-case timings; full images remain compressed raw.

This extends the [existing restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
No product lowering, verifier extension, interrupt-side ownership or boot
result follows; a compiler must preserve the source operation and history.
