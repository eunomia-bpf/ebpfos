# Parallel bit extract/deposit round trips are projections

**Question.** Are PEXT and PDEP inverses for arbitrary masks, and which
input bits, flags and full register bits survive their two round-trip orders?

**Setup.** A native module runs four controls at 32/64 bits: PEXT, PDEP,
PEXT→PDEP and PDEP→PEXT. Each starts from the original source and mask
with a fresh arithmetic flag seed, `0x895` or `0x40`. Six sources are zero,
one, all ones, the sign bit, alternating bits and `0x0123456789abcdef`
truncated to the width. Eight masks are zero, bit zero, the sign bit, the
low byte, alternating bits, the lower half, the upper half and all bits.
Narrow sources/masks and the initial destination carry nonzero upper bits.
Disassembly retains all eight single/two-instruction forms, twelve bit
instructions total. Round trips use the intermediate destination as the
second instruction's source; the original source/mask registers are separate.

A CPU-1-bound worker runs every input in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C builds packed/scattered values
one selected bit at a time and checks four full results, all six arithmetic
flags, complete source/mask registers and context. Independent Python
constructs an ordered list of mask positions, checks both compositions and
their projection formulas. Metadata, values and flag/timing records are
split to avoid the measured [printk record limit](../bextr-start-length-domain/analysis.md).

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, BMI2 and SAHF. No LLVM replacement,
BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 384 inputs, each with four controls
(1,536 executed sequences), including 192 actual hard timers. All results,
six-flag, source/mask, context and timeout checks pass. Let `x` and `m`
denote the low-width source and mask, and `p=popcount(m)`.

| Round-trip order | Measured final value | Cases losing original low-width bits |
|---|---|---:|
| PEXT→PDEP | `x & m` | 224 of 384 |
| PDEP→PEXT | `x & ((1<<p)-1)` | 232 of 384 |

The low-bit mask has all 64 bits set when `p=64`; the implementation never
shifts a 64-bit integer by 64. With a 64-bit sign-only mask, source 1
returns zero through extract→deposit but one through deposit→extract.
The sign-bit source gives the reverse: its sign bit survives the first
order while the second returns zero. All 48 full-mask cases retain the
entire low-width source in both orders. All 48 zero-mask cases return zero
in all four controls.

All six arithmetic flags preserve their seeds in every sequence. Across
the controls, 332 zero results have ZF clear and 436 nonzero results have
ZF set. A flag value therefore need not describe these instructions'
result. All 768 narrow destination writes zero-extend; all 1,536 source
and 1,536 mask observations retain their complete inputs.

All inputs stay on CPU 1 with page-fault count zero and matching before/after
context. Task preempt count is 1. Timer counts are 65,537 (94 inputs) or
65,538 (98); every timer has `in_hardirq()`=65,536 and IRQs disabled.
Task elapsed medians are 50 ns for each single instruction and 70 ns for
each round trip. Timer medians are 60 ns for PEXT, 50 ns for PDEP and
70 ns for both round trips. These include clocks, dispatch, flag seed/capture
and stores, not instruction cycles or a native/BPF comparison. The unexplained
7,670 ns timer-PEXT maximum remains in the CSV. Timer-wait median is
528,530 ns (517,510–557,710), including the programmed 500,000 ns.

There are no build warnings, guest BUG/WARNING, watchdog notices, timeouts
or extraction errors. All 1,154 raw semantic records match the joined CSV;
the maximum message is 598 characters. The original archive passes its gzip
checksum. Independent analysis recomputes all 1,536 values, checks preserved
flags and full input registers, and verifies both projection identities.

**What it teaches.** A sparse mask selects positions for extraction and
positions for deposition, but deposition consumes only its bit count's
worth of low source bits. Cancelling a round trip requires the appropriate
input-bit restriction; value projections also need to preserve the original
flags. The documented [PEXT](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=274)
and [PDEP](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=272)
contracts agree. Memory operands, outputs overlapping the original inputs,
other processors and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-parallel-bit-roundtrips-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original archive, commands,
configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 388 data rows, 172,042 bytes.
[Lesson](../../../../../archive/lessons/parallel-bit-roundtrips-are-projections.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/parallel-bit-roundtrips/run.py --out results/px3-parallel-bit-roundtrips-<new-run>
python3 experiments/proto/archive/native-abi/parallel-bit-roundtrips/analyze.py --out results/px3-parallel-bit-roundtrips-<new-run>
```
