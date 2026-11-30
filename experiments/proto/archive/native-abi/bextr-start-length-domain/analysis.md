# BEXTR start and length versus a wrapped shift

**Question.** Can register-source BEXTR be replaced by SHRX followed by
BZHI while retaining its value and defined arithmetic flags?

**Setup.** A native module executes both controls at 32/64 bits on four
sources: zero, all ones, the sign bit and alternating bits. Fourteen
`(start,length)` pairs are `(0,0)`, `(0,1)`, `(0,width)`, `(0,width+1)`,
`(0,255)`, `(1,width)`, `(width-1,1)`, `(width-1,2)`, `(width,1)`,
`(width,width)`, `(width+1,1)`, `(255,255)`, `(127,0)` and `(255,0)`.
BEXTR's low two control bytes encode start and length. Two distinct upper
control patterns keep those bytes identical; separate full registers provide
start and length to the expanded sequence. Narrow sources and the initial
destination have nonzero upper bits. Both flag seeds, `0x895` and `0x40`,
are armed independently for each control. Disassembly retains both BEXTR
widths and both actual SHRX→BZHI sequences.

A CPU-1-bound worker runs each pair in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C checks each instruction rule,
all complete input registers and context. Independent Python selects source
bit positions rather than reusing C's shifts. BEXTR's checked arithmetic
mask is `0x841` (CF/ZF/OF); BZHI's is `0x8c1` (also SF). AF/SF/PF for
BEXTR and AF/PF for BZHI are undefined observations. The paired difference
compares only their common defined flags.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, BMI1/BMI2 and SAHF. No LLVM replacement,
BPF compilation, verifier admission or BPF JIT ran.

**Result.** Each of two guests completes 896 pairs / 448 hard timers.
The initial run's single long printk record loses suffix fields in all
896 cases, despite retaining every case and a zero-failure end record.
Independent audit catches the incomplete records. Its complete value/flag
prefixes support recomputed semantic totals, but no timing or individual
error-column claim. Final reporting splits each case into two shorter
records, joined by the case coordinates. All final register, defined-flag,
context and timeout checks pass.

| Measured condition | Pairs per run | Observation |
|---|---:|---|
| Start reaches/exceeds width | 384 | BEXTR always returns zero; 144 expanded results are nonzero |
| Valid start, length exceeds remaining source bits | 256 | BEXTR extracts only available bits; expanded values agree |
| Zero length | 192 | Both return zero, including invalid-start controls |
| Equal low control bytes, different upper bits | 448 matched pairs | Both values and each control's defined flags agree |

The first three rows overlap. Across all 896 pairs, 144 values and 432
common flag sets differ; 288 retain equal values despite different flags.
At width 32, all-ones source with `(start,length)=(32,1)` gives BEXTR zero
but expanded result one. With `(0,32)`, both return all ones, yet BEXTR
clears CF and BZHI sets it. All 896 narrow destination writes zero-extend;
every full source/control/start/length register observation retains its input.

Final calls stay on CPU 1 with page-fault count zero and matching before/after
context. Task preempt count is 1. Timer counts are 65,537 (253 pairs) or
65,538 (195); every timer has `in_hardirq()`=65,536 and IRQs disabled.
Elapsed medians are 30 ns for both task controls, and 40/30 ns for timer
BEXTR/expanded controls. They include clocks, dispatch, flag seed/capture
and stores, not instruction cycles or a native/BPF comparison. The unexplained
20,480 ns timer-BEXTR maximum remains in the CSV. Timer-wait median is
528,025 ns (512,420–613,050), including the programmed 500,000 ns.

Neither run has build warnings, guest BUG/WARNING, watchdog notices or
archive failures. Both original archives pass gzip checksums. Independent
analysis checks each run's 1,792 observed values/defined flag sets and 448
upper-control pairs. It matches 898 initial prefix records and all 1,794
final split records to the CSV. The initial missing fields remain blank
or as their retained numeric prefixes; none supply a timing assertion.

**What it teaches.** BEXTR uses two control bytes, returns zero for an
out-of-width start and clips extraction to available source bits. SHRX's
masked start can resurrect bits. Even with equal values, BZHI's CF rule
differs from BEXTR's cleared CF. The documented
[BEXTR contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=182)
matches these observations. Memory/aliased operands, other processors and
compiled replacements remain unmeasured.

**Evidence.** This README analyzes both
`results/px3-bextr-start-length-domain-20261010-01/` and
`results/px3-bextr-start-length-domain-20261010-02/`. Compressed raw retains
build inputs/logs, modules/disassembly, consoles, original archives, commands,
configuration/compiler facts and audits. Initial source/runner/audit source,
audit-failure note and printk-limit source excerpts are also retained.
[Adjacent CSV](measurements.csv): 1,801 data rows, 824,724 bytes.
Lessons: [instruction semantics](../../../../../archive/lessons/bextr-start-clipping-and-cleared-carry.md)
and [printk record truncation](../../../../../archive/lessons/printk-record-limit-truncates-case-fields.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/bextr-start-length-domain/run.py --out results/px3-bextr-start-length-domain-<new-run>
python3 experiments/proto/archive/native-abi/bextr-start-length-domain/analyze.py --out results/px3-bextr-start-length-domain-<new-run>
```
