# proto-bpf-loop-record-pointer-argument-20261010

Recorded from `results/proto-bpf-loop-record-pointer-argument-20261010/`. Storage, age and raw availability are in the [inventory](INDEX.md).

This stock KVM fixture changes the bound-40, four-visit, remainder-last record selector's argument from a masked integer index to `const volatile Input *`. It compares static/global noinline selectors, retaining the command pointer, recurrence bodies, source order and overflow flags. Clang/LLVM 18.1.3 emits BPF v3; the canonical guest is stock Linux 7.1.8 #10 with unchanged verifier/JIT/budgets.

The [admission CSV](proto-bpf-loop-record-pointer-argument-20261010.admission.csv) shows static pointer dispatch admitted and global pointer dispatch stopped at the processed-instruction limit. The rejected global's peak-state counter is lower than the admitted static control, so that counter does not establish a stopping cause. Static admission executes and matches the independent oracle; both native variants run separately and match on the saved inputs, final observations and unchanged input/count/commands. Rejected global BPF never executes and has no loaded/JIT size. No timing was requested.

Current assessment: the argument contract matters alongside linkage. The earlier [integer-argument static/global record](proto-bpf-loop-four-static-dispatch-20261010.md) admitted both and used less work for the global selector; those results cannot be carried over to the pointer version. These source/contract changes support a bounded counterexample to assuming global factoring always saves verification work, without identifying a precise pruning mechanism, generic Linux lowering, WK gain, full-source equivalence or kernel boot. This data review ran no compiler or guest.

Earlier observation extracts: [proto-bpf-loop-record-pointer-argument-20261010.001.csv](proto-bpf-loop-record-pointer-argument-20261010.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
