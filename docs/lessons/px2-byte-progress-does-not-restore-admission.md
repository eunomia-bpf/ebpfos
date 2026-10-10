# Byte packing does not restore private-step admission

A four-byte packed return with explicit byte extraction need not recover the
admissions lost by an eight-byte packed return. Bounded scalar values surviving
selected paths are separate from completing verifier exploration.

The [byte-progress prototype](../../experiments/proto/bpf-private-continuation-byte-progress/README.md)
pairs wide and byte encodings at step sizes 1/4/16/40. Both carry private pointer,
end, cursor and index into a static step and retain the same 24-byte state,
state/result stores, early completion and direct call ceilings 255/64/16/7.
The wide result uses 32-bit halves; the byte result uses cursor in bits 0–7
and index in bits 8–15, extracted with masks. Both values remain 0–255 in
this fixture; compressing general two-word state is not justified. LLVM
18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM guest, budgets unchanged.

All eight loads exhaust work at 1,000,001 processed instructions. Wide controls
reproduce the previous counters. Byte total states are 25,532/29,702/30,076/
32,573 and peak states 597/616/545/523 for sizes 1/4/16/40. A smaller stopped
prefix counter does not supply an eventual-work delta. All failures occur
during contextual step/dispatcher checking before independent global recurrence
validation, with no memory rejection. First packing/unpacking excerpts retain
exact cursor/index 1/255, 4/252, 16/240 or 40/216 in the next step for both
encodings. These are verifier paths, not execution observations or an explanation
of all exploration.

LLVM and BTF retain four arguments, static linkage and eight- versus four-byte
results. Byte BPF entries grow 41→43 slots, while steps shrink 40→39 or 60→59.
Local frames remain entry 24 bytes and step 8/24; record dispatcher bytes remain
identical within pairs. Byte native entries shrink 148→145 bytes and steps
118→116 or 176→174. Width, packing shifts, extraction masks and emitted caller
value flow change together, so this isolates no single verifier mechanism.

All 32,768 native final comparisons match across counts 0–255, two recurrence
cohorts, two target distributions and four command patterns. No BPF program
admits or executes, and no JIT size or timing is measured. The report and
14 adjacent CSVs cite compressed raw at
`results/proto-bpf-private-continuation-byte-progress-20261010/`.

Measure complete caller/callee representations rather than assuming that a
narrow result and explicit field masks make private continuation verification
cheap. This native comparison does not establish BPF equivalence, Linux
volatile read history, faults, concurrency, lock/IRQ/RCU safety, independent
pointer authority, a compiler rule or WK gain. [Design Execution and Verification](../design.md)
retain those obligations. Moving index reads into the caller with cursor-only
returns is a separate control for argument transport without result packing.

Related: [wide packed progress](px2-packed-progress-loses-small-step-admission.md),
[carried cursor](px2-carried-cursor-reduces-work-with-larger-code.md).
