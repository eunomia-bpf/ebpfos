# MULX overlapping inputs and destinations

**Question.** Does MULX use both original inputs when a destination overwrites
one of them? Which product half survives when both destinations name the
same register, and what happens to arithmetic flags?

**Setup.** A native module executes 32- and 64-bit register-source MULX.
RDX supplies the implicit multiplicand; R10 supplies the explicit source.
R8 and R9 start with distinct nonzero patterns. Eight operand pairs are
`(0,mask)`, `(mask,1)`, `(mask,mask)`, `(sign,1)`, `(sign,2)`,
`(sign-1,2)`, `(3,5)` and `(sign-1,sign-1)`, with `mask=2^width-1`
and `sign=2^(width-1)`. Narrow inputs have distinct nonzero upper bits.
Two flag seeds, `0x895` and `0x40`, exercise both states of each of the
six arithmetic flags. ADD/SAHF seed them through RAX inside each ASM block;
fixed input registers are bound after the clock call. Disassembly retains
all sixteen forms. In AT&T syntax the operands are source, low destination,
high destination.

| Form | Low destination | High destination | Overlap studied |
|---|---|---|---|
| 0 | R8 | R9 | Separate outputs |
| 1 | R8 | R8 | Both outputs |
| 2 | RDX | R9 | Low overwrites implicit input |
| 3 | R8 | RDX | High overwrites implicit input |
| 4 | R10 | R9 | Low overwrites explicit source |
| 5 | R8 | R10 | High overwrites explicit source |
| 6 | R10 | R10 | Both outputs overwrite source |
| 7 | RDX | RDX | Both outputs overwrite implicit input |

A CPU-1-bound worker runs every combination in a preemption-disabled task
and a pinned 500-microsecond hard timer. Native C computes an unsigned
128-bit product before execution, then checks all four complete registers,
all six flags and context. Independent Python uses unbounded multiplication
of the original inputs and computes each final register separately, giving
the high destination priority where the destinations coincide.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, BMI2 and SAHF support. This is native execution;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 512 calls / 256 actual hard timers with zero
value, flag, context or timeout failures. All 384 calls with a destination
overlapping an input match the original-input product. All 192 calls with
identical destinations retain the high half; 168 have distinct low and high
halves and therefore distinguish that choice. For example, 64-bit `3*5`
leaves zero rather than 15 in the shared destination.

All 416 destination-register writes in the 32-bit calls clear the upper
32 bits. All 608 other-register observations in those calls retain the
complete initial register. All six arithmetic flags retain their seeds in
every call, including CF and OF. This contrasts with the measured
[MUL/IMUL flag writes](../multiply-full-product-sign/analysis.md).

All calls stay on CPU 1 with page-fault count zero and matching before/after
context. Task preempt count is 1. Timer counts are 65,537 (141 calls) or
65,538 (115); every timer has `in_hardirq()`=65,536 and IRQs disabled.
Elapsed medians are 40 ns for each width in both contexts, including clocks,
dispatch, flag seed/capture and result stores. These are not instruction
cycles or a native/BPF comparison. The maximum is 260 ns. Timer-wait median
is 528,060 ns (514,350–3,813,510), including the programmed 500,000 ns;
the long wait remains in the CSV.

There are no build warnings, guest BUG/WARNING, watchdog notices or extraction
errors. The original guest archive passes its gzip checksum. Independent
analysis recomputes all 512 products and final registers, verifies flags and
context, and matches all 514 raw semantic records field-for-field with the CSV.

**What it teaches.** Lifting must obtain the full product from the original
register values before committing either destination. Identical destinations
keep the high half. A replacement also needs the 32-bit write footprint and
must preserve arithmetic flags. These observations agree with the documented
[MULX contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=158).
Memory operands, a source equal to RDX, other register assignments, interleaved
carry chains, other processors and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-mulx-overlapping-registers-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original guest archive,
commands, configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 516 data rows, 175,011 bytes.
[Lesson](../../../../../archive/lessons/mulx-input-snapshot-and-high-destination.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/mulx-overlapping-registers/run.py \
  --out results/px3-mulx-overlapping-registers-<new-run>
python3 experiments/proto/archive/native-abi/mulx-overlapping-registers/analyze.py \
  --out results/px3-mulx-overlapping-registers-<new-run>
```
