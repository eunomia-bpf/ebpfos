# Narrow loop counters can reduce JIT size without reducing proof work

An integer-width change can shrink native JIT code while leaving both BPF size and verifier work unchanged. A compiler may narrow a local counter only after preserving the source range and wrap behavior; a bounded toy loop cannot justify truncating a general Linux counter. [Prototype](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## What happened

On 2026-10-10 commit `b83df6939e55d369513aee29b9976b6ad6e5fc7d` compared eight programs: ascending/reversed eight-branch masks, local unsigned 32/64-bit bound and counter, and static/global linkage. Every callee masked its count to 0–63; both arguments, recurrence and result stayed 64-bit. LLVM 18.1.3/O2/BPF v3 retained the i32 counter and 32-bit mask, tests, initialization, increment and comparison. Caller bytes matched across widths before relocations. Both widths used nine callee slots and 71 whole-program slots. [Sources and measurements](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

Stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM admitted all eight; all 32,768 native comparisons matched. Every verifier statistic stayed unchanged: ascending static 679 processed instructions and 23/20 total/peak states; descending static 668 and 20/18; globals 381 and 11/11. Maximum states per instruction stayed four for statics and three for globals. All four globals reported independent recurrence success. JIT size fell from 372 to 368 bytes; cycles and load time were unmeasured. `results/proto-loop-counter-width-20261010/` retains compressed source, IR, objects, translated code, verifier logs and native outputs. The initial IR-width report was separately [corrected from saved IR](ir-function-order-reporting.md).

## Root cause

The local range fits either width, so narrowing preserves this source loop. BPF slots and native instruction encodings are different measures; the JIT used four fewer bytes without changing the measured proof cost. The statistics do not establish why every verifier state remained equal, nor a general performance consequence. Those broader explanations would be inference. [Recorded comparison](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## Options and trade-offs

Keeping source widths avoids a new range argument. Narrowing a proven local range can reduce native size, but requires range and wrap checks and establishes no speedup here. Capping an unbounded Linux traversal would change its semantics even if it made the verifier terminate. Independent global proof boundaries reduced measured work relative to statics in both widths, but still require safe real interfaces. The design's source fidelity and stock admission requirements govern all these choices. [Design](../../docs/design.md), [caller-bound control](px2-global-loop-caller-bounds.md).

## Decision and rule location

No product pass, verifier rule, budget or WK gain resulted. `b83df693` records a bounded diagnostic under [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence); [the design](../../docs/design.md) retains the real Linux semantics and function safety obligations.

## Notice it early

For a width proposal, state the original range and wrap behavior, inspect optimized IR and translated code, and measure BPF slots, proof work, JIT bytes and runtime separately. Select the actual named function when inspecting IR. These checks distinguish the successful narrow fixture from an unsupported general narrowing rule. [Prototype](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## Related lessons

[Mask placement](px2-loop-mask-call-placement.md), [branch-bound proof work](px2-shared-call-loop-bounds.md), [IR function-order reporting](ir-function-order-reporting.md), [timed loop truncation](timed-loop-truncation.md).

<a id="px2-paired-counter-width"></a>

<a id="px2-paired-counter-width-narrowing-a-paired-loop-counter-saved-six-jit-bytes-with-unchanged-proof-work"></a>

# Narrowing a paired-loop counter saved six JIT bytes with unchanged proof work

A smaller source counter type can reduce native instruction size without reducing BPF slots or stock verifier work. Its range must justify narrowing the internal progress value while retaining the original arguments and full source work.

<a id="px2-paired-counter-width-what-happened"></a>

## What happened

On 2026-10-10 [2fc4c436](https://github.com/eunomia-bpf/ebpfos/commit/2fc4c436) recorded this control; this lane did not rerun it.

[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-counter-width/analysis.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-counter-width/results.csv), raw
`results/proto-paired-counter-width-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU KVM. No product compiler change
or WK admission gain.

A paired unsigned 64-bit recurrence with an odd tail was tested with
32/64-bit local countdown counters. Both function arguments, source count,
recurrence and odd-tail arithmetic remained 64-bit. The count was explicitly
masked to 0–63, so the paired counter begins at 0–31 and is decremented only
when nonzero. All eight programs loaded and matched 32,768 native cases,
including odd, nonzero even and zero counts and large raw inputs.

LLVM kept the i32 loop-carried counter. The BPF body replaced the counter's
move, right shift, mask, two zero tests and decrement with 32-bit forms.
The paired recurrence still folded to multiply 2770643475625 and add
1687669940693298, with two 64-bit constant loads and register arithmetic;
the odd tail retained the original 64-bit immediate operations.
Caller bytes stayed equal across widths before relocation, and loaded
callee bytes matched emitted bytes. Both widths used 19 callee slots and
81 whole-program slots; JIT size fell 414→408 bytes.

Every recorded verifier statistic stayed equal across widths. Ascending
static: 330 processed instructions, 22/22 total/peak states, maximum five
states/instruction. Descending static: 322, 19/19, maximum four. Independent
globals: 259, 11/11, maximum three with either mask assignment. No limit
was reached. These aggregate counts do not establish the exact pruning
reason; code size does not measure execution cycles.

<a id="px2-paired-counter-width-root-cause"></a>

## Root cause

This extends the [single-step width control](px2-loop-counter-width.md):
narrowing only the counter still reduced native code size around fused
64-bit arithmetic, saving six bytes here. Range and wrap behavior justify
this fixture's local narrowing; they do not justify truncating arbitrary
Linux work or narrowing a public scalar argument.

<a id="px2-paired-counter-width-options-and-trade-offs"></a>

## Options and trade-offs

Keeping the 64-bit internal counter directly retains the source width. Narrowing only the proven 0–31 paired countdown to 32 bits preserves this fixture's work and arguments, saves six JIT bytes and requires a range/wrap argument. Those bytes provide no measured cycle or load-time gain. Narrowing further to eight bits can add masks and lose useful verifier relations, as the separate byte-counter control demonstrates. Altering the public inputs or masking arbitrary Linux work would change source semantics. These options fit [Design P2/P3/P4](../../docs/design.md) only through faithful generic analysis; stock rules stayed unchanged and whole-image gain was not measured.

<a id="px2-paired-counter-width-decision-and-rule-location"></a>

## Decision and rule location

The [prototype and CSV](../../experiments/proto/archive/native-abi/paired-counter-width/analysis.md) retain width, code and proof-work observations. No product pass was adopted; [Design Measurement](../../docs/design.md) owns admission and performance claims. The local source range establishes fixture narrowing, not a new API contract.

<a id="px2-paired-counter-width-notice-it-early"></a>

## Notice it early

Check the actual loop-carried width after optimization, its nonzero decrement condition, and the widths of public arguments and recurrence arithmetic. Compare loaded bytes and all recorded verifier statistics, then measure cycles separately before calling a smaller JIT faster.

<a id="px2-paired-counter-width-related-lessons"></a>

## Related lessons

[Byte-counter admission loss](px2-paired-byte-counter.md), [single-step width](px2-loop-counter-width.md), [pairing recurrence steps](px2-loop-pairing.md), [source caller observations](source-caller-observations.md).
