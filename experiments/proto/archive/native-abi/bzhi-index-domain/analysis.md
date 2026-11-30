# BZHI's index differs from a masked shift count

**Question.** Can BZHI be replaced by a variable-shift mask followed by AND
without changing the result or defined arithmetic flags?

**Setup.** A native module compares register-source BZHI with the actual
sequence `MOV -1; SHLX count; NOT; AND source` at 32/64 bits. Each receives
fresh inputs and arithmetic flag seeds `0x895` and `0x40`. Sources are zero,
all ones, the sign bit, sign-minus-one, alternating bits and one. Twelve
raw indices are `0, 1, width-1, width, width+1, 127, 255, 256, 257,
256+width, 511, 512`; nonzero upper register bits accompany every index
and narrow source. The destination starts with a nonzero upper-half pattern.
Disassembly retains both BZHI widths and both complete expanded sequences.

A CPU-1-bound worker runs every pair in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C checks each result against its
own instruction rule, both complete source/index registers, defined flags
and context. Independent Python selects individual source bits by position
rather than reusing C's shift-mask calculation. It also compares index pairs
with equal low bytes. `flag_mask=0x8c1` covers BZHI's CF/ZF/SF/OF;
`folded_flag_mask=0x8c5` adds AND's defined PF. BZHI AF/PF and AND AF are
undefined observations and supply no assertion. `flag_difference` compares
only the four common defined flags.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, BMI2 and SAHF support. No LLVM replacement,
BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 576 pairs: 576 BZHI executions and 576
expanded sequences, including 288 actual hard timers. All instruction-rule,
defined-flag, source/index and context checks pass.

| Effective BZHI index | Pairs | Result and common defined flags |
|---|---:|---|
| Below operand width | 288 | Both controls agree |
| At or above operand width | 288 | 184 results differ; all 288 flag sets differ |
| Equal result despite an out-of-width index | 104 | BZHI sets CF; AND clears it |

BZHI uses the index's low eight bits. At or above the operand width it
returns the entire source value and sets CF. SHLX instead masks its count
to five/six bits, so the expanded mask wraps. At width 32, source 1 and
index 32 yield BZHI result 1, CF=1, versus expanded result 0, CF=0.
Index 33 leaves result 1 in both controls but CF still differs.
Index 256 acts like zero; 257 like one; 256+width like width; 511 like 255;
and 512 like zero. All 240 matched low-byte index pairs agree in BZHI
result and defined flags. Both controls clear OF and derive SF/ZF from
their respective results. All 576 narrow destination writes zero-extend;
all 1,152 source and 1,152 index observations retain their complete inputs.

All pairs stay on CPU 1 with page-fault count zero and matching before/after
context. Task preempt count is 1. Timer counts are 65,537 (153 pairs) or
65,538 (135); every timer has `in_hardirq()`=65,536 and IRQs disabled.
Elapsed medians are 30 ns in task context and 40 ns in timer context for
both controls, including clocks, dispatch, flag seed/capture and stores.
They are not instruction cycles or a native/BPF comparison. The unexplained
19,090 ns task-sequence maximum remains in the CSV. Timer-wait median is
529,115 ns (515,030–1,042,590), including the programmed 500,000 ns.

There are no build warnings, guest BUG/WARNING, watchdog notices, timeouts
or extraction errors. Independent analysis checks all 1,152 results and
defined flag sets, all 240 low-byte pairs, and matches all 578 raw semantic
records field-for-field with the CSV. The original archive passes its gzip
checksum.

**What it teaches.** A lowering must truncate the index to eight bits,
handle indices at/above the width without shift-count wrapping, and model
CF independently of whether any source bit was removed. Equal destinations
do not imply equal flags. The documented
[BZHI contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=223)
matches these observations. Memory/aliased operands, other processors and
compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-bzhi-index-domain-20261010-01/`. Compressed raw retains build
inputs/logs, module/disassembly, console, original guest archive, commands,
configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 580 data rows, 188,500 bytes.
[Lesson](../../../../../archive/lessons/bzhi-index-does-not-wrap-at-register-width.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/bzhi-index-domain/run.py \
  --out results/px3-bzhi-index-domain-<new-run>
python3 experiments/proto/archive/native-abi/bzhi-index-domain/analyze.py \
  --out results/px3-bzhi-index-domain-<new-run>
```
