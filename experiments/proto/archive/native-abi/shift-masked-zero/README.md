# Masked-zero shifts: full register and flags

**Question.** Is a register shift whose count masks to zero a complete
no-op, or must a compiler preserve effects beyond the unchanged low value?

**Setup.** A native module executes CL-count SHL, SHR and SAR at 32 and
64 bits. Counts are 0, 1, 31, 32, 33, 63, 64, 65 and 255; low inputs are
zero, one, the top bit and all bits set. Every 32-bit destination starts with
upper half `0xdecafbad`. Four trials alternate arithmetic flags `0x895`
(OF/SF/AF/PF/CF set) and `0x40` (ZF set). ADD on AL sets/clears OF, then
SAHF supplies the other five arithmetic flags; PUSH/POP capture them before
and after the single shift. The retained disassembly shows all six fixed
CL-count forms. No C expression substitutes for the instruction under test.

The worker is bound to CPU 1 before startup. Each combination runs in a
preemption-disabled task with IRQs enabled and from a pinned 500-microsecond
hard timer with IRQs disabled. The oracle checks masked counts, low results,
defined flags and before/after context. At zero count the 32-bit upper half
is classified as retained or cleared rather than assumed in the verdict.
For nonzero counts, AF and multi-bit OF are recorded but excluded from
comparison because they are undefined; one-bit OF is checked.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
uses real KVM, `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, and SAHF support. This is native execution;
no BPF compilation, verifier admission or BPF JIT was exercised.

**Result.** All 1,728 cases / 864 actual hard timers complete with zero
value, defined-flag or context errors and no timeouts. The low value remains
unchanged for every effective-zero count, but the full destination differs
between operand sizes. Each table row contains all three operations, four
inputs, four trials and both contexts.

| Width | Raw CL | Effective count | Cases | Full destination | Six arithmetic flags |
|---|---:|---:|---:|---|---|
| 32 | 0 | 0 | 96 | Upper half cleared | Preserve initial flags |
| 32 | 32 | 0 | 96 | Upper half cleared | Preserve initial flags |
| 32 | 64 | 0 | 96 | Upper half cleared | Preserve initial flags |
| 64 | 0 | 0 | 96 | Entire input retained | Preserve initial flags |
| 64 | 64 | 0 | 96 | Entire input retained | Preserve initial flags |

For example, 32-bit SHL of `0xdecafbad00000001` by raw count 32 returns
`0x0000000000000001`, retaining either seeded arithmetic pattern. Skipping
the instruction would retain `0xdecafbad00000001`. Flags are preserved even
when their seeded SF/ZF disagree with the returned value's sign/zero status.

The other 1,248 cases match the masked-count value and defined CF/SF/ZF/PF.
All 480 effective-one cases also match defined OF: SHL uses the new sign
bit XOR carry, SHR uses the original sign bit, and SAR clears OF. For
example, raw count 33 means one bit at width 32 but 33 bits at width 64;
raw 255 means 31/63 respectively. SAR fills from the operand's own sign,
then a 32-bit result is zero-extended to the complete register. Counts greater
than one do not supply a defined OF, even if a particular observed bit repeats.

Every operation stays on CPU 1 with explicit page-fault count zero and
matching before/after context. Task preempt count is 1; hard-timer counts
are 65,537 (472 calls) / 65,538 (392), with `in_hardirq()`=65,536. Elapsed
medians below are nanoseconds including seed/capture instructions and clock
reads, not single-instruction cycles or a native/BPF speed comparison.

| Context | SHL | SHR | SAR |
|---|---:|---:|---:|
| Task | 40 | 30 | 40 |
| Hard timer | 50 | 50 | 50 |

All samples, including the 180 ns operation maximum, remain in the CSV.
Timer-wait median is 528,385 ns (513,120–895,140), including the programmed
500,000 ns. The complete original archive passes its gzip checksum. There
are no build warnings, guest BUG/WARNING, watchdog notices or extraction
failures. Independent Python analysis iterates one bit at a time to recompute
all 1,728 results and defined flags, checks complete input coverage and
context, and matches all 1,730 raw setup/case/result records field-for-field.

**What it teaches.** Count normalization, low-value calculation, full-register
writeback and flag effects are distinct compiler obligations. An effective-zero
32-bit shift cannot be represented by skipping the full-register write, nor
by recalculating flags from the result. The [Intel shift reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=585)
(pp. 4-583–585) specifies the 5/6-bit masks, zero-count flag preservation
and defined one-bit OF; this AMD guest agrees on those properties. The full
register observations cover these CL forms on this processor. Immediate,
8/16-bit, memory, double-shift and BMI2 forms remain unmeasured, as do other
processors and any compiler replacement or stock verifier bounds.

**Evidence.** This README analyzes `results/px3-shift-masked-zero-20261010-01/`,
which retains compressed console, complete guest archive, build log,
module/disassembly, frozen headers, config/compiler facts, commands and
audit summary. [Adjacent CSV](measurements.csv): 1,732 data rows, 333,786 bytes.
[Lesson](../../../../../archive/lessons/shift-zero-flags-versus-full-register.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/shift-masked-zero/run.py \
  --out results/px3-shift-masked-zero-<new-run>
```
