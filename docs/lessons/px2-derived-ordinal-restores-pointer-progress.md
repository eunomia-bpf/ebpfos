# A derived command ordinal became advancing pointer progress

The [derived-index prototype](../../experiments/proto/bpf-loop-derived-command-index/README.md)
compared two countdown source forms at guarded bounds 31, 32 and 33. A
control increments a separate unsigned command ordinal; its pair computes
`unsigned long step = records - left` each visit. Both consume the same
low-eight-bit command index, circular record visits and volatile recurrence
writes. One real KVM guest runs native variants separately and uses stock
verifier/JIT/budgets unchanged. Clang 18.1.3/LLVM 18 generate BPF v3 code;
the guest reports Linux 7.1.8 #10, built October 6, 2026.

The [saved code extract](../../experiments/proto/bpf-loop-derived-command-index/index-code.csv)
shows the derived subtraction and mask retained in optimized LLVM IR,
without a separate increasing ordinal PHI. LLVM uses the captured raw count
load for the subtraction, with the final eight-bit mask retaining the same
modular difference. The control has a promoted i64 increasing ordinal and
no command mask in optimized IR. Yet both BPF entries initialize an advancing
map pointer at the command array, read its byte each visit, increment the
pointer, decrement the remaining count, and test it against zero in 64 bits.
No explicit per-visit index subtraction survives BPF code generation.

Each paired ELF entry has 536 bytes, 67 slots/63 instructions, 11 conditional
branches and eight calls in the same order, with identical 12 relocation
records. Only eight bytes differ: two adjacent independent write pairs swap
order, at slots 10/11 and 21/22. This read-only comparison does not assert
loaded or JIT byte equality. Admitted programs use 659 translated slots and
3,872 JIT bytes, including a 328-byte entry; all 14 BPF frames are zero bytes.

[Stock admission statistics](../../experiments/proto/bpf-loop-derived-command-index/admission.csv)
match exactly within each pair: both bounds 31 and 32 admit with 359,921 and
658,361 processed instructions respectively; both bound-33 forms stop at
1,000,001 against the 1,000,000 limit, reporting `BPF program is too large`
and -7/E2BIG. Total/peak states and maximum states per instruction also
match. Stopped counters do not measure completion costs. The 2,080 admitted
BPF checks and 3,168 native checks match the independent oracle, including
empty sentinels. Only valid guarded counts are compared on execution;
rejected BPF forms are never executed. Successful logs lack detailed traces.

Different source arithmetic and optimized IR did not isolate subtraction
cost here: ordinary BPF code generation recovered pointer induction and
left measured admission and work unchanged. Inspect the emitted progress
before attributing a result to a source expression. This is no general
admission cutoff, pruning explanation, Linux lowering or WK gain; no cycles
or bounded-step re-entry costs were measured.

Raw: `results/proto-bpf-loop-derived-command-index-20261010/`, containing
compressed sources, compiler output, KVM serial/guest archive, full stock
logs, public code dumps and generated-work archive. The cited README
analyzes this run; adjacent CSVs retain its small key data. Compressed raw
remains and archived uncompressed work retires only after publication.
No whole-image batch, canonical input copy or product/kernel edit.
