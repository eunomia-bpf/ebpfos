# XSAVEOPT distinguished virtual aliases of the same page

Does changing only the virtual address change optimized-save writes when
restore and save access one physical page? Yes in this AMD/KVM control:
standard same-address saves retained overwritten payload; saves through the
other mapping refreshed selected words. The [adjacent CSV](measurements.csv)
retains 389 rows / 499,635 bytes: 384 cases plus setup/result/CPU/exit and a
watchdog notice.

## Run and mappings

`results/px3-xsaveopt-virtual-aliases-20261010-01/` retains one real KVM guest,
one module initialization, exit 0, 384 native task pairs / 768 studied saves,
and zero state/register/flag/context check failures. Fourteen gzip files
(total 15,760,281 bytes) contain executed sources, frozen build source,
commands/build/disassembly, module, configuration/image compiler, host
identity, QEMU command, console, guest logs, summary and independent audit.
Raw remains retained. Canonical IR, BTF and boot images were not copied.

Guest Linux was `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`
(2026-10-03), GCC 13.3.0 / GNU ld 2.42; frozen module headers came from
`b809cfaaf37b`. QEMU 8.2.2 used `-enable-kvm -cpu host -smp 4 -m 512` with
host Linux `6.8.0-124-generic`. The guest reported AuthenticAMD / AMD EPYC
7R12. CPUID supported XSAVEOPT/XSAVEC; supported mask and XCR0 were 7,
enabled size 832, AVX offset/size 576/256. No verifier, BPF program or JIT ran.

Four independent aligned, mapped 4 KiB pages hold original state, the seed,
fresh reference and before snapshot. The seed's direct mapping A (`initial`)
is `18446618895850569728`; writable `vmap` mapping B (`twin`) is
`18446645026395279360`. `virt_to_page(A)` and `vmalloc_to_page(B)` identify
the same page, with measured direct/mapped PFNs both 8936. There is no second
seed allocation or seed copy. B is unmapped after the worker stops, before
the underlying page is freed. No mappings change during the experiment.

## Sequence and observed bytes

A CPU-1 kthread owns the task-side FPU via
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` with preemption disabled.
One IRQ-disabled assembly block captures original YMM0/MXCSR, saves original
state with XSAVE64 mask 7, restores initial state, loads four known nonzero
YMM0 words and MXCSR `0x3f80`, and saves the seed at A using XSAVE64 or
XSAVEC64 mask 7. It restores the valid seed through A or B with mask 7 and
records its headers.

It scalar-overwrites four words at 160/168/576/584 through both mappings,
without writing vector registers, and compares all 512 eight-byte words
through A/B using REPE CMPSQ. It snapshots the chosen destination, captures
YMM0/MXCSR, then pairs fresh reference XSAVE64 with XSAVEOPT64 through A or
B, masks 2/4/7. It captures post-save values and restores the valid original
image before ordinary C resumes. No vector write or restore intervenes after
the seed restore and before the studied saves. An untimed C `memcmp` checks
A/B equality afterward. No overwritten image is restored. Counts exclude
768 original/seed saves and 1,152 initial/seed/original restores.

Mode bits encode compacted format (bit 0), restore through B (bit 1), and
save through B (bit 2). Each mode has 48 pairs: three save masks × two fillers
(`0x5a`/`0xa5`) × eight trials. Every seed has XSTATE_BV=6; XCOMP_BV is 0
for standard or bit63 plus 7 for compacted. Both mappings compare equal over
all 4 KiB before and after every pair.

| Mode | Last restore | Save mapping | XSAVEOPT changed bytes for masks 2/4/7 |
|---|---|---|---|
| 0 | Standard A | A | 0 / 0 / 0 |
| 1 | Compacted A | A | 16 / 16 / 32 |
| 2 | Standard B | A | 16 / 16 / 32 |
| 3 | Compacted B | A | 16 / 16 / 32 |
| 4 | Standard A | B | 16 / 16 / 32 |
| 5 | Compacted A | B | 16 / 16 / 32 |
| 6 | Standard B | B | 0 / 0 / 0 |
| 7 | Compacted B | B | 16 / 16 / 32 |

Each entry covers 16 pairs. All 96 standard same-address saves retain the
complete before image and all four overwritten words. All 96 standard
other-address saves refresh selected words, in both A→B and B→A directions;
unselected words keep filler. All 192 compacted-history cases refresh selected
words. No optimized header byte changes: XSTATE_BV stays 6 and XCOMP_BV is
retained. These deliberately altered image mismatches are separate from the
passing original-state checks; restored behavior of those images is untested.

All 192 matched address-switch pairs (modes 0↔4, 1↔5, 2↔6, 3↔7) retain
equal measured pre-save YMM0/MXCSR, seed headers and reconstructed 832-byte
before images. Only the 96 standard pairs change payload writes when the
address changes. Fresh reference XSAVE stores selected current words in all
384 pairs, changing 264–265 filler bytes for masks 2/4 and 673 for mask 7.
All studied images retain reserved header bytes 528–575 and bytes beyond the
832-byte state span; MXCSR is `0x3f80`, including all 256 AVX-only saves.
Reference headers retain filler in XCOMP_BV and unselected XSTATE_BV bits;
they are never restore inputs. Byte comparisons cannot detect writes that
reproduce existing bytes or establish a complete physical write footprint.

Intel includes the linear address in restore history and requires the save
address to match for modified-state reuse, together with recorded standard
format. This control distinguishes that address from physical-page identity.
Tracking can be conservative on another implementation, so the omissions
observed here are not a universal guarantee.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

Physical alias equality cannot justify replacing the source address of this
machine operation. The result extends the earlier independent-copy control,
without a product lowering or verifier rule. Standard/compacted seed opcodes
and unused initial x87 bytes differ; only AVX extends legacy state, with
coincident format offsets at 576. No independent capture of every physical
register, larger layout, remapping, altered-image restore or fault atomicity
was established.

## Checks, notices and timing

Prepared YMM0/MXCSR remain equal through both saves; restored/caller values
match captured originals. Both saves preserve full RAX/RDX/address inputs
and flags. CPU 1, task context, owned-FPU preemption count 513, IRQ-disabled
windows and returned IRQ/preemption/page-fault state checks pass. There was
no build warning, guest BUG/WARNING, failed attempt, log loss or transport
recovery. Executed sources remain unchanged.

CSV/raw retain `clocksource: Watchdog remote CPU 1 read timed out` at guest
2.261913 seconds, before setup at 2.333606; result is at 2.467305. The paired
window has minimum/median/maximum 1,050/1,100/1,900 ns. The maximum is the
first case: mode 0, mask 2, filler `0x5a`, trial 0; checks pass and its cause
is unestablished. No connection to the pre-probe watchdog is established.
Timing includes original save, initial/seed restores, seed preparation/save,
overwrites, the before comparison and 4 KiB snapshot, register snapshots,
both saves, original restore and clock overhead. The after comparison is
outside that interval. This is not an isolated opcode price, alias cost or
native/eBPF speed comparison.

The independent audit joins 19,584 raw case records (51/case), reconstructs
three 832-byte images from thirteen 64-byte chunks each, recalculates counts/
104-byte bitmaps, and matches every CSV scalar against raw. It checks matrix
coverage, physical-page equality, headers, selected/unselected words, before/
after alias-equality verdicts, matched before images, input/flag preservation,
original restoration, exit status and gzip integrity. The longest raw line
is 457 characters. CSV keeps PFNs, addresses, words, headers, equality
verdicts, change bitmaps/counts and timings; full images remain compressed raw.

This extends the [existing restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
No interrupt-side ownership, stock admission or boot result was established.
