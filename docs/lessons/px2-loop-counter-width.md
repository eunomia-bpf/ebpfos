# Narrow loop counters can reduce JIT size without reducing proof work

An integer-width change can shrink native JIT code while leaving both BPF size and verifier work unchanged. A compiler may narrow a local counter only after preserving the source range and wrap behavior; a bounded toy loop cannot justify truncating a general Linux counter. [Prototype](../../experiments/proto/archive/loops/loop-counter-width/README.md).

## What happened

On 2026-10-10 commit `b83df6939e55d369513aee29b9976b6ad6e5fc7d` compared eight programs: ascending/reversed eight-branch masks, local unsigned 32/64-bit bound and counter, and static/global linkage. Every callee masked its count to 0–63; both arguments, recurrence and result stayed 64-bit. LLVM 18.1.3/O2/BPF v3 retained the i32 counter and 32-bit mask, tests, initialization, increment and comparison. Caller bytes matched across widths before relocations. Both widths used nine callee slots and 71 whole-program slots. [Sources and measurements](../../experiments/proto/archive/loops/loop-counter-width/README.md).

Stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM admitted all eight; all 32,768 native comparisons matched. Every verifier statistic stayed unchanged: ascending static 679 processed instructions and 23/20 total/peak states; descending static 668 and 20/18; globals 381 and 11/11. Maximum states per instruction stayed four for statics and three for globals. All four globals reported independent recurrence success. JIT size fell from 372 to 368 bytes; cycles and load time were unmeasured. `results/proto-loop-counter-width-20261010/` retains compressed source, IR, objects, translated code, verifier logs and native outputs. The initial IR-width report was separately [corrected from saved IR](ir-function-order-reporting.md).

## Root cause

The local range fits either width, so narrowing preserves this source loop. BPF slots and native instruction encodings are different measures; the JIT used four fewer bytes without changing the measured proof cost. The statistics do not establish why every verifier state remained equal, nor a general performance consequence. Those broader explanations would be inference. [Recorded comparison](../../experiments/proto/archive/loops/loop-counter-width/README.md).

## Options and trade-offs

Keeping source widths avoids a new range argument. Narrowing a proven local range can reduce native size, but requires range and wrap checks and establishes no speedup here. Capping an unbounded Linux traversal would change its semantics even if it made the verifier terminate. Independent global proof boundaries reduced measured work relative to statics in both widths, but still require safe real interfaces. The design's source fidelity and stock admission requirements govern all these choices. [Design](../design.md), [caller-bound control](px2-global-loop-caller-bounds.md).

## Decision and rule location

No product pass, verifier rule, budget or WK gain resulted. `b83df693` records a bounded diagnostic under [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence); [the design](../design.md) retains the real Linux semantics and function safety obligations.

## Notice it early

For a width proposal, state the original range and wrap behavior, inspect optimized IR and translated code, and measure BPF slots, proof work, JIT bytes and runtime separately. Select the actual named function when inspecting IR. These checks distinguish the successful narrow fixture from an unsupported general narrowing rule. [Prototype](../../experiments/proto/archive/loops/loop-counter-width/README.md).

## Related lessons

[Mask placement](px2-loop-mask-call-placement.md), [branch-bound proof work](px2-shared-call-loop-bounds.md), [IR function-order reporting](ir-function-order-reporting.md), [timed loop truncation](timed-loop-truncation.md).
