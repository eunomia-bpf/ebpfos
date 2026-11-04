# Compacted restore changed XSAVEOPT's same-address writes

The question was whether a compacted restore changes subsequent XSAVEOPT
writes to that same buffer. In this AMD/KVM control, all 48 overwritten-slot
cases after a standard restore kept their filler, while all 48 after a
compacted restore wrote the selected current vector words. All 144 matched
format pairs had the same measured pre-save YMM0 and MXCSR. The
[adjacent CSV](measurements.csv) contains 293 rows, 362,530 bytes.

## Run and setup

`results/px3-xsaveopt-restore-format-20261010-01/` contains one real KVM guest,
one module initialization, exit 0, 288 pairs / 576 studied saves, and zero
state/register/flag/context check failures. Fourteen gzip files retain executed
sources, frozen build source, commands/build/disassembly, module,
configuration/image compiler, host description, QEMU command, console,
guest logs, summary and independent audit. Raw remains retained. No canonical
IR, BTF or boot image was copied; the existing image was read in place.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42. Module headers were frozen at
`b809cfaaf37b`; QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512`.
Host Linux was `6.8.0-124-generic`; the guest identified AuthenticAMD / AMD
EPYC 7R12. CPUID advertised XSAVEOPT and XSAVEC, XCR0 and supported mask were
7, enabled state size was 832 and AVX offset/size was 576/256. This was native
Linux execution, without a BPF load, verifier call or JIT.

Four aligned, fully mapped 4 KiB pages held original state, a reused seed,
a fresh reference destination, and the seed's before snapshot. The source's
`optimized` pointer aliases the seed; it allocates no extra destination.
A kthread bound to CPU 1 owns the task-side FPU through
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
Within one IRQ-disabled assembly block, it saves original state, restores
initial state from a valid zero-header seed, loads four known nonzero YMM0
words and MXCSR `0x3f80`, then saves that seed with mask 7 using XSAVE64 or
XSAVEC64. It restores the valid seed with XRSTOR64 mask 7, applies the selected
memory/register control, copies the seed to its before snapshot, runs reference
XSAVE64 and XSAVEOPT64, captures state, and restores the valid original image
before ordinary C resumes. No altered seed is restored afterward.

The reference save precedes the optimized save with no intervening vector
write or restore. x87 and all other vector registers start in initial state.
Both formats have XSTATE_BV=6, while XCOMP_BV is 0 for standard and bit63|7 for
compacted. The seed-save opcode and unused initial x87 bytes differ by format;
the matched measured YMM0/MXCSR values are identical. The test does not claim
that the two seed images are byte-identical or that every physical register
was independently captured. Original physical YMM0/MXCSR values were measured,
not assumed. Counts exclude 576 original/seed saves and 864 setup/original
restores. No exception table, fault injection or XCR0 change was needed.

## Controls and observed data

Modes 0/2/4 use standard seeds; modes 1/3/5 use compacted seeds. Each mode has
three request masks (2=SSE, 4=AVX, 7=full), two fillers (`0x5a`, `0xa5`) and
eight trials: 48 pairs/mode, 16/mask. Scalar overwrites change exactly the two
saved XMM0 words at 160/168 and the two saved YMM0 upper words at 576/584;
physical register values and header fields are retained. Reload controls
execute VMOVDQU with the original YMM0 value after those stores.

| Mode | Last restore | Memory/register control | XSAVEOPT changed bytes, mask 2/4/7 | Selected slots |
|---|---|---|---|---|
| 0 | Standard | Four saved words overwritten, no register write | 0 / 0 / 0 | Retain filler in all 48 |
| 1 | Compacted | Four saved words overwritten, no register write | 16 / 16 / 32 | Match current registers in all 48 |
| 2 | Standard | Intact seed, no register write | 0 / 0 / 0 | Match current registers |
| 3 | Compacted | Intact seed, no register write | 0 / 0 / 0 | Match current registers |
| 4 | Standard | Four saved words overwritten, equal-value reload | 16 / 16 / 32 | Match current registers in all 48 |
| 5 | Compacted | Four saved words overwritten, equal-value reload | 16 / 16 / 32 | Match current registers in all 48 |

All 48 mode-0 cases retained the complete before image despite present SSE/
AVX bits, giving 64 selected component-slot mismatches against physical
registers: 16 SSE-only, 16 AVX-only and 32 in full-mask cases. This is the
measured answer rather than a hidden state-check failure. In mode 1, the
same 64 selected component slots were updated. There were 48 differing matched
overwritten-format pairs. Equal-value reload updated selected slots in all
96 controls across both formats. Unselected overwritten slots retained filler.

All 96 intact cases had unchanged images. This alone cannot distinguish
omitted writes from writes reproducing the existing bytes; the overwritten
slots expose the meaningful difference. Counts compare XSAVEOPT's after image
to its before snapshot, and reference XSAVE to its destination filler. They
are observed byte changes, not a complete physical write footprint. The
reference saves stored selected current words in all 288 cases; filler-byte
changes were 264–265 for mask 2/4 and 673 for mask 7.

XSAVEOPT retained the entire XCOMP_BV in all 288 cases, including bit63|7 in
all 144 compacted-seed cases. It retained XSTATE_BV=6, reserved header bytes
528–575, and bytes outside the 832-byte state span. Every save stored MXCSR
`0x3f80`, including all 192 AVX-only studied saves (96 reference, 96 optimized).
The reference's unselected XSTATE_BV bits and XCOMP_BV retained filler. Those
fresh diagnostic headers were never restore inputs.

Intel specifies that XSAVEOPT's modified-state reuse requires the last
restore's format field to be zero; a compacted restore disables that reuse.
XSAVEOPT writes standard-format payload without replacing XCOMP_BV, and
tracking may conservatively treat unchanged components as modified. These
semantics agree with the observed overwritten-slot difference; the intact
zero-change cases alone would not show it. [Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

There is only one enabled extended component here, AVX, and its standard and
compacted offsets both equal 576. The retained compacted header therefore
was not tested against a layout with differing component offsets. Altered
images were never restored after the studied save. This does not establish
that XSAVEOPT safely converts arbitrary compacted images into standard ones.

## Checks, timing and limits

All 288 cases retained prepared YMM0/MXCSR through both saves and restored/
caller values matched their captured originals. Both opcodes retained full
RAX/RDX/address inputs and flags. CPU 1, task context, owned-FPU preemption
count 513, IRQ-disabled windows, and returned preemption/IRQ/page-fault state
checks passed. The build had no warnings; no guest BUG/WARNING, archive
recovery or record loss was observed. Executed sources remain unchanged.

A clocksource watchdog notice named CPU 1 at guest time 2.654962, during the
probe, between setup (2.634546) and result (2.758892). CSV/raw retain it.
The complete paired window had minimum/median/maximum 540/560/20,130 ns.
The maximum was mode 5, mask 7, filler `0x5a`, trial 2; its state/context
checks passed. No cause is established for that outlier or attribution to the
watchdog. Timing includes original save, initial/seed restores, seed load/save,
a 4 KiB before copy, state snapshots, both studied saves, original restore and
clock overhead. These are not isolated opcode costs or a reliable format-speed
ranking; there is no native/eBPF performance comparison.

The independent audit reconstructs three 832-byte images from thirteen
64-byte chunks each, recomputes changed-byte counts/104-byte bitmaps, matches
all extracted scalar fields to raw, and checks matrix completeness, headers,
register values, original restoration, flags and exit status. It joins 14,688
semantic case records (51 per case) and checks gzip integrity. The longest
raw line was 395 characters. CSV holds 288 cases, setup/result/CPU/exit and
the watchdog notice; full images remain compressed raw. A separate readback
matched measured YMM0/MXCSR in all 144 paired standard/compacted cases.

This adds the last restore's format to the existing compiler/OS lesson about
optimized-save history and preserving the reused image. It introduces no
product transformation, verifier extension or new JIT. The result does not
establish fault atomicity, interrupt-side FPU ownership, supervisor state,
larger layouts, or eBPF bootstrap. The
[existing lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history)
is extended rather than adding a duplicate.
