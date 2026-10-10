# Countdown proof cost depends on verification context

[Prototype](../../experiments/proto/loop-counter-direction/README.md), raw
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

Removing the separate counter initialization did not shorten BPF code:
LLVM emitted the countdown as a zero-test exit plus an unconditional
backedge. Each callee still occupied nine slots; each program 71 slots and
372 JIT bytes. More BPF instructions per iteration coexisted with less
aggregate static proof work and more global proof work. The recorded
whole-program statistics do not establish how often the callee was visited
or isolate the internal verifier mechanism.

Source-equivalent loop forms and equal machine-code sizes need separate
measurements in caller context and independent verification. Countdown is
not a universal verification optimization. No cycle benefit, general
equivalence proof or permission to truncate Linux iterations is established.
