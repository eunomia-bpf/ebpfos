# Countdown proof cost depends on verification context

Changing an equivalent loop from counting up to counting down can help caller-context verification while costing more independent-global work. Equal code size does not settle that choice. The bounded prototype measures both contexts rather than prescribing a Linux loop rewrite. [Evidence](../../experiments/proto/archive/loops/loop-counter-direction/analysis.md).

## What happened

On 2026-10-10 commit `eed4da38` records the paired direction experiment and saved evidence.

[Prototype](../../experiments/proto/archive/loops/loop-counter-direction/analysis.md), raw
`results/proto-loop-counter-direction-20261010/`, LLVM 18.1.3/O2/BPF v3,
stock Linux 7.1.8 #10 in one-vCPU KVM. No product compiler rule or WK gain.

An explicitly bounded 0–63-step recurrence counted upward or downward.
Both used the same two 64-bit scalar arguments, eight-branch caller and
64-bit recurrence. All eight static/global × mask assignment × direction
programs loaded and matched 32,768 native cases in KVM. Caller bytes matched
across directions before relocation; loaded callee bytes matched emitted.

Counting down reduced ascending static processed instructions from 679 to
509 and descending static from 668 to 480. Global work instead increased
from 381 to 442 with either mask assignment; all globals retained named
independent success. Ascending static total/peak states changed 23/20 to
24/20, descending 20/18 to 20/17; globals changed 11/11 to 14/14.
Maximum states/instruction changed 4 to 5 for ascending static, stayed 4
for descending static and rose 3 to 4 for globals. No stock limit reached.

## Root cause

Removing the separate counter initialization did not shorten BPF code:
LLVM emitted the countdown as a zero-test exit plus an unconditional
backedge. Each callee still occupied nine slots; each program 71 slots and
372 JIT bytes. More BPF instructions per iteration coexisted with less
aggregate static proof work and more global proof work. The recorded
whole-program statistics do not establish how often the callee was visited
or isolate the internal verifier mechanism.

## Options and trade-offs

Keeping the upward form avoids a rewrite; counting down changes the emitted control flow and has opposite measured proof-work effects in the two contexts. Choosing from source syntax alone is cheap but unsupported. Comparing both forms costs compiler and KVM controls, preserves this fixture's arithmetic and keeps stock limits unchanged. The design requires source-equivalent lowering and actual measurements; these size/proof counts supply no runtime-performance comparison. [Design](../../docs/design.md), [prototype](../../experiments/proto/archive/loops/loop-counter-direction/analysis.md).

Source-equivalent loop forms and equal machine-code sizes need separate
measurements in caller context and independent verification. Countdown is
not a universal verification optimization. No cycle benefit, general
equivalence proof or permission to truncate Linux iterations is established.

## Decision and rule location

No product rule resulted. The [prototype](../../experiments/proto/archive/loops/loop-counter-direction/analysis.md) retains the controls; [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence) and the [design](../../docs/design.md) own the semantic and measurement obligations. The precise internal verifier explanation remains unestablished by whole-program statistics.

## Notice it early

Inspect the actual exit/backedge and compare independent-global work against caller-context work before calling a loop form cheaper. Keep slots, processed instructions, states and native timing separate, as in `eed4da38`.

## Related lessons

[Loop mask placement](px2-loop-mask-call-placement.md), [counter width](px2-loop-counter-width.md), [global loop bounds](px2-global-loop-caller-bounds.md), [helper import shadowing](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md).
