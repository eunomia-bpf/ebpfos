# Paired recurrence steps reduced proof work but enlarged code

Reducing the number of loop iterations can increase the number of machine instructions and change verifier state exploration. A paired recurrence must therefore be assessed for source equivalence, stock proof cost and code size separately.

## What happened

On 2026-10-10 [e25b45d0](https://github.com/eunomia-bpf/ebpfos/commit/e25b45d0) recorded this control.

[Prototype and analysis](../../experiments/proto/archive/loops/loop-pairing/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-pairing/results.csv), raw
`results/proto-loop-pairing-20261010/`. LLVM 18.1.3/O2/BPF v3, stock Linux
7.1.8 #10 in one-vCPU KVM; no product compiler change or WK gain.

An explicitly bounded 0–63-step unsigned recurrence was grouped into pairs
plus an odd final step. All eight programs loaded and matched 32,768 native
cases, covering odd, nonzero even and zero counts. Both scalar arguments
and the caller bytes before relocation stayed unchanged. Loaded callee
bytes matched emitted; static/global callee pairs matched.

Processed instructions fell from 509 to 330 for ascending static, 480 to
322 for descending static and 442 to 259 for globals with either mask
assignment. Total/peak states changed 24/20 to 22/22, 20/17 to 19/19 and
14/14 to 11/11 respectively. Maximum states/instruction stayed five/four
for the statics and fell four to three for globals. All four named globals
verified independently; no stock limit reached.

The paired callee instead grew from nine to nineteen BPF slots, the whole
program 71 to 81 and JIT text 372 to 414 bytes. LLVM composed two steps into
`x * 2770643475625 + 1687669940693298`, requiring two 64-bit constant loads
and register arithmetic; an odd tail retained the original immediate
operations. The experiment therefore includes arithmetic fusion and extra
tail control flow, rather than isolating loop-iteration count alone.

## Root cause

Smaller loop counts, smaller code and cheaper verification are separate
properties. This grouping reduced aggregate proof work while increasing
static peak states and code size. It establishes no execution speedup or
general lowering proof; applying grouping to a real Linux loop must retain
all observable effects, early exits and ordering. Here the recurrence is
pure and the complete source-defined step count was preserved.

## Options and trade-offs

The single-step loop directly expresses the source recurrence and has smaller code. Pairing and handling the odd tail preserves this pure recurrence and reduced stock proof work in every measured arrangement, but expanded instructions and increased one static peak-state count. Unrolling everything would trade more code for fewer loop edges and needs its own measurement. Grouping effectful Linux iterations would require proving that intermediate stores, faults, callbacks and exits retain their original observations; equality of this final scalar is insufficient. [Design P2/P3/P4](../../docs/design.md) allows faithful generic lowering, with actual admission and performance accounting rather than a toy-loop budget imposed on Linux.

## Decision and rule location

The [prototype](../../experiments/proto/archive/loops/loop-pairing/analysis.md) remains a control, with no product pass or new repository rule. [Design Measurement](../../docs/design.md) owns stock verdict and runtime-cost reporting. The cited CSV separates code size, processed instructions and state counts; no cycles or verification time were measured.

## Notice it early

Retain zero, odd and nonzero even counts, both source arguments, caller bytes and loaded callee bytes. Inspect optimized arithmetic as well as loop count so a fused recurrence is not described as iteration grouping alone. Compare independent globals with caller-dependent static verification before selecting a product transformation.

## Related lessons

[Odd-step placement](px2-paired-odd-placement.md), [counter direction](px2-loop-counter-direction.md), [repeated loop proof work](px2-repeated-loop-proof-work.md), [source caller observations](source-caller-observations.md).
