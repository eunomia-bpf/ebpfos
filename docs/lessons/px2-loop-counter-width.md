# Narrow loop counters can reduce JIT size without reducing proof work

[Prototype](../../experiments/proto/loop-counter-width/README.md), raw
`results/proto-loop-counter-width-20261010/`, LLVM 18.1.3/O2/BPF v3 and stock
Linux 7.1.8 #10 in one-vCPU KVM.

For a recurrence with explicit count masking to 0–63, changing the local
bound and counter from unsigned 64-bit to unsigned 32-bit preserved both
64-bit scalar arguments, the result and the eight-branch caller bytecode.
LLVM retained the narrower IR counter; emitted and translated BPF retained
32-bit mask, tests, initialization and increment. Nine callee slots and 71
whole-program slots stayed unchanged; JIT size fell from 372 to 368 bytes.

All eight programs loaded and matched 32,768 native cases in KVM. The width
change left every measured verifier statistic unchanged: ascending static
679 processed instructions, 23 total/20 peak states; descending static
668, 20/18; globals 381, 11/11. Maximum states/instruction stayed four for
statics, three for globals. Global independent-function success remained.
Neither width approached the one-million processed-instruction limit.

Equal slot counts do not imply equal native code size; smaller native code
does not imply cheaper verification or faster execution. Counter narrowing
must preserve the actual operation's range and wrap behavior; this bounded
fixture establishes no permission to cap Linux loops or truncate general
kernel counters. No cycles, general equivalence proof, WK admission gain or
product compiler change is claimed.

The host report initially selected the first IR definition, which is the
entry function in static objects and the recurrence in global objects.
Selecting `recurrence` by name fixed the phi-width metadata using saved IR;
the original report and runner remain compressed beside the audited report.
Function order is not a reliable way to identify the callee being measured.
