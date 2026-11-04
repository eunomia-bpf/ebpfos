# Folding carry preserves the value but can lose arithmetic flags

**Question.** Can a compiler replace `ADC a,b` or `SBB a,b` with ordinary
ADD/SUB using `(b + incoming_CF) mod 2^width`, preserving observable state?

**Setup.** A native module compares both forms at 8/16/32/64 bits. Each
pair starts with the same destination and flags, but the ordinary operation
receives the folded source. Ten destination/source pairs exercise full-width,
sign and nibble boundaries: `(0,mask)`, `(mask,mask)`, `(sign,mask)`,
`(0,sign-1)`, `(sign-1,sign-1)`, `(sign,sign-1)`, `(0,15)`, `(15,15)`,
`(mask,0)` and `(sign,0)`. Here `sign=2^(width-1)`, `mask=2^width-1`.
Two flag seeds, `0x895` and `0x40`, give incoming CF 1 and 0. ADD/SAHF
seed all six arithmetic flags; PUSH/POP capture them around each instruction.
Distinct source/destination upper patterns expose full-register writeback.
Disassembly retains all four widths of ADC/SBB and ADD/SUB.

A CPU-1-bound worker runs every pair in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C checks both complete values,
all six defined flags, both unchanged sources and context restoration.
The separate Python analysis uses unbounded unsigned and signed arithmetic
to check the two native instructions independently, without the C flag formulas.

GCC 13.3.0 uses frozen `b809cfaaf37b` headers. The existing image is read in
place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built
2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 runs
real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native instruction
execution; LLVM lowering and BPF compilation/admission/JIT are unmeasured.

**Result.** One guest completes 320 paired cases / 160 actual hard timers,
executing 640 studied instructions. All result, flag, source and context
checks pass. Every pair returns the same complete destination, but 128 pairs
have different defined flags. Every CF=0 pair agrees in all six flags.

| Differing arithmetic state | Paired cases | Trigger in this input set |
|---|---:|---|
| CF and AF (`0x11`) | 48 | All-ones source plus CF=1 wraps to zero |
| OF and AF (`0x810`) | 48 | Source sign-1 plus CF=1 crosses the sign boundary |
| AF alone (`0x10`) | 32 | Source 15 plus CF=1 crosses the nibble boundary |
| No difference | 192 | Includes all 160 CF=0 controls |

For byte inputs `a=0,b=255,CF=1`, both ADC and SBB produce low value zero
with arithmetic flags `0x55`. Folded ADD/SUB use source zero and produce
the same value with flags `0x44`, losing carry/borrow and auxiliary carry.
For `a=0,b=127,CF=1`, ADC produces `0x80` and flags `0x890`; folded ADD
has flags `0x80`. SBB produces `0x80` and flags `0x91`; folded SUB has
flags `0x881`. Equal values do not preserve signed overflow either.
SF/ZF/PF agree in all pairs. All 80 pairs at width 32 clear the upper half
in both instructions; narrow forms preserve the destination's higher bits.

All calls remain on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1. Timer preempt counts are
65,537 (84 pairs) or 65,538 (76); every timer has `in_hardirq()`=65,536
and IRQs disabled. Elapsed medians include clocks, seed/capture and dispatch;
these nanoseconds establish no instruction-cycle or native/BPF comparison.

| Context | ADC / folded ADD | SBB / folded SUB |
|---|---:|---:|
| Task | 30 / 30 ns | 30 / 30 ns |
| Hard timer | 40 / 40 ns | 30 / 30 ns |

The maximum is 340 ns for folded ADD. Timer-wait median is 527,565 ns
(514,040–3,850,540), including the programmed 500,000 ns. One
`clocksource: Watchdog remote CPU 1 read timed out` notice precedes the
probe's setup and remains in the CSV; its cause was not traced. There are
no build warnings, guest BUG/WARNING, timeouts or extraction errors. The
original guest archive passes its gzip checksum. Independent analysis
matches all 322 raw semantic records and recomputes all 640 values/flags.

**What it teaches.** Carry is an input to the arithmetic flag calculation,
not just an operand increment. A compiler must retain the original operands,
incoming carry and width when producing outgoing CF/AF/OF; result-derived
SF/ZF/PF alone are insufficient. The instruction contracts define these
flags for [ADC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=128)
and [SBB](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=592).
Memory/immediate operands, aliased registers, complete multiword chains,
other processors and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-carry-folded-operand-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original guest archive,
commands, configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 325 data rows, 99,853 bytes.
[Lesson](../../../../../archive/lessons/carry-folding-loses-arithmetic-flags.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/carry-folded-operand/run.py \
  --out results/px3-carry-folded-operand-<new-run>
python3 experiments/proto/archive/native-abi/carry-folded-operand/analyze.py \
  --out results/px3-carry-folded-operand-<new-run>
```
