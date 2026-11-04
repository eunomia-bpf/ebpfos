# A replacement page did not reset XSAVEOPT reuse

Does changing the physical page behind the last restore's virtual address
force current-state writes? It did not in this AMD/KVM control: all 48
standard-format replacement cases without a vector reload retained overwritten
payload. Reloading equal values refreshed it. The [adjacent CSV](measurements.csv)
retains 391 rows / 535,367 bytes: 384 cases, five guest metadata/verdict rows
and two failed-build rows. Both attempts below are cited and remain retained.

## Attempts and environment

`results/px3-xsaveopt-page-replacement-20261010-01/` contains a rejected host
build, not execution evidence. GCC rejected a `%llu` logging argument of
`pteval_t` (`unsigned long`) under `-Werror=format`. Four gzip files totaling
15,162,609 bytes retain executed sources, frozen build source, commands and
build diagnostics. CSV retains the diagnostic and exit-2 build error. The only
source change before the successful attempt casts that PTE logging argument
to `u64`; no instruction sequence changed.

`results/px3-xsaveopt-page-replacement-20261010-02/` contains one real KVM
guest, one module initialization, exit 0, 384 native task pairs / 768 studied
saves, zero state/mapping/register/flag/context failures. Fourteen gzip files
totaling 15,776,843 bytes retain executed sources, frozen build source,
commands/build/disassembly, module, configuration/image compiler, host identity,
QEMU command, console, guest logs, summary and independent audit. Audit file
count 13 describes its inputs before its own output was written. Raw remains
retained; canonical IR, BTF and boot images were not copied.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42; frozen module headers came from
`b809cfaaf37b`. QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512` on
host Linux `6.8.0-124-generic`. Guest CPU: AuthenticAMD / AMD EPYC 7R12.
CPUID supported XSAVEOPT/XSAVEC; supported mask and XCR0 were 7, enabled
size 832, AVX offset/size 576/256. No verifier, BPF program or JIT ran.

## Mapping and instruction sequence

Five independent aligned 4 KiB pages hold original state, seed A, replacement
B, fresh reference and before snapshot. A writable vmap address initially maps
A: `18446643342768066560`. Every last seed restore and studied XSAVEOPT use
this same address. The 4 KiB PTE at `18446630233471889896` selects frame 8895
(A) or 8892 (B), with PTE values `9223372036891210083` and
`9223372036891197795`. All 384 active PTE values equal their selected values;
all restored PTE values equal the original. End-of-page markers are
`0x1111111111111111` on A and `0x2222222222222222` on B, independently read
through the vmap address after the flush. Every marker selects the expected page.

A CPU-1 kthread owns the task-side FPU using
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)`, with preemption disabled.
One IRQ-disabled assembly block captures original YMM0/MXCSR, saves original
state with XSAVE64 mask 7, restores initial state, loads four known nonzero
YMM0 words and MXCSR `0x3f80`, and seeds A using XSAVE64 or XSAVEC64 mask 7.
It copies all 4 KiB to B with REP MOVSQ and changes B's final marker. A and B
therefore have different final markers, not identical whole-page contents.

It restores the valid seed through the fixed vmap address (still mapping A),
mask 7, then scalar-overwrites four words at 160/168/576/584 in both direct
page mappings without modifying vector registers. It writes the original PTE
or B's PTE, executes MFENCE then INVLPG, records the selected PTE and mapped
marker, and optionally reloads the same four YMM0 words. Same-page controls
perform the same PTE write and flush. It snapshots the selected page's 4 KiB,
captures YMM0/MXCSR, then pairs fresh reference XSAVE64 with XSAVEOPT64 through
the fixed address, masks 2/4/7. It captures post-save state, restores the valid
original image, writes the original PTE, uses MFENCE/INVLPG, and captures
restored state before ordinary C resumes. No overwritten image is restored.

Untimed C compares the unselected physical page's first 832 bytes with the
before snapshot and verifies the restored PTE. Optimized output is read from
the selected direct physical page, since the vmap address already maps A again.
No other task accesses this private mapping during the window; this experiment
does not test remote TLB shootdown. Counts exclude 768 original/seed saves and
1,152 initial/seed/original restores. There are 768 PTE writes and 768 INVLPGs
inside the 384 windows.

## Observed saved bytes

Mode bits encode compacted seed (bit 0), remap to B (bit 1), and equal-value
YMM0 reload after the mapping write (bit 2). Each mode has 48 pairs: three
save masks × two fillers (`0x5a`/`0xa5`) × eight trials. Before headers have
XSTATE_BV=6 and XCOMP_BV=0 (standard) or bit63 plus 7 (compacted). Four
saved vector words contain filler. These are before-save measurements, not
independent header captures immediately after restoring the valid seed.

| Mode | Restore format | Save page | Equal reload | XSAVEOPT changed bytes, masks 2/4/7 |
|---|---|---|---|---|
| 0 | Standard | A | No | 0 / 0 / 0 |
| 1 | Compacted | A | No | 16 / 16 / 32 |
| 2 | Standard | B | No | 0 / 0 / 0 |
| 3 | Compacted | B | No | 16 / 16 / 32 |
| 4 | Standard | A | Yes | 16 / 16 / 32 |
| 5 | Compacted | A | Yes | 16 / 16 / 32 |
| 6 | Standard | B | Yes | 16 / 16 / 32 |
| 7 | Compacted | B | Yes | 16 / 16 / 32 |

Each entry covers 16 pairs. All 96 standard no-reload cases keep the entire
832-byte before image and four overwritten words, including all 48 actual
page replacements. All 96 standard equal-reload and 192 compacted-history
cases refresh selected words; unselected words retain filler. The unselected
physical page's first 832 bytes remain equal to the before snapshot in every
case. Optimized headers stay unchanged: XSTATE_BV=6 and original XCOMP_BV.
The deliberately corrupted images are not restored; their restore behavior
is untested and separate from the passing original-state restoration checks.

All 192 matched reload/no-reload pairs retain equal measured pre-save
YMM0/MXCSR and reconstructed 832-byte before images. All 192 matched A/B
mapping pairs also retain equal measured pre-save YMM0/MXCSR. Fresh reference
XSAVE writes selected current words in all 384 pairs, changing 264–265 filler
bytes for masks 2/4, 673 for mask 7. Both saves retain reserved header bytes
528–575 and bytes beyond the 832-byte state span. MXCSR is `0x3f80`, including
all 256 AVX-only saves. Fresh reference XCOMP_BV and unselected XSTATE_BV bits
retain filler; reference images are never restore inputs. Byte comparisons
cannot detect stores that reproduce existing bytes or prove a complete write
footprint.

Intel records the linear address and restore format for modified-state reuse;
matching standard history can permit omitted writes. This measurement shows
that page replacement plus INVLPG did not prevent those omissions here.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)
The compiler must preserve source save/restore history and memory effects;
page replacement alone cannot justify treating an optimized save as a fresh
copy of register state. Tracking may be conservative on other implementations.

## Checks and timing limits

All prepared YMM0/MXCSR values remain unchanged across the paired saves;
restored/caller values match captured originals. Both saves preserve full
RAX/RDX/address inputs and flags. CPU 1, task context, owned-FPU preemption
count 513, IRQ-disabled windows and returned IRQ/preemption/page-fault state
checks pass. The successful build has no warnings; the guest has no BUG,
WARNING or clock watchdog notice, log loss or transport recovery. Setup/result
occur at guest 2.752210/2.885492 seconds. Executed sources remain unchanged
from attempt 02; attempt 01 retains the pre-cast source.

Paired windows have minimum/median/maximum 890/930/2,290 ns. The maximum is
mode 0, mask 2, filler `0x5a`, trial 0; all checks pass and its cause is
unestablished. Timing includes original save/restores, seed preparation/save,
4 KiB copy, scalar overwrites, two mapping writes/flushes, marker capture,
optional reload, 4 KiB snapshot, both studied saves, original restoration,
register snapshots and clock overhead. Unselected-page comparisons are outside
that interval. This is not an isolated remap/opcode price or native/eBPF comparison.

The independent audit joins 19,968 raw case records (52/case), reconstructs
three 832-byte images from thirteen 64-byte chunks each, recalculates counts/
104-byte bitmaps, and matches every CSV case scalar against raw. It checks
matrix coverage, distinct frames, selected PTE/frame/marker, restored PTE,
unchanged unselected-page verdicts, headers, selected/unselected words, matched
before images, inputs/flags, original restoration, exit and gzip integrity.
The longest raw line is 425 characters. CSV retains frame numbers, PTEs,
markers, addresses, words, headers, verdicts, bitmaps/counts and timings;
full images remain compressed raw.

This extends the [existing restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Only AVX extends legacy state, and compacted/standard AVX offsets coincide.
There is no larger-layout, context-switch, remote-TLB, altered-image restore,
fault atomicity, interrupt-side ownership, stock admission or boot result.
