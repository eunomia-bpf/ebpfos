# Bounded synthetic entry: self-referential pointer stores (2026-10-03)

`p-entry-root` now accepts a pointer stored into another field of the same
bounded entry object. Its destination must resolve to the original argument;
the ordinary traversal still proves the destination's byte range. Stores to
another object remain unselected. The stock verifier decides the resulting
BPF program's safety. This changes the synthetic verifier probe, not the
source function or a live component route.

Full same-image BusyBox execution set: **1,021 selected; 130 BPF compiled,
34 stock-verifier admissions**. The exact control has **130 compiled, 31
admissions**: **+0 compiled, +3 admitted**, with no lost compilation or
admission. The changed rows are `sighand_ctor`, `shmem_init_inode` and
`init_once.15434`, each moving from `verifier_invalid_access` to admission.
The independent 63-function control/candidate is 55/7 versus 55/10.

Raw control: `results/r-busybox-root-default-20261003/candidate/` and
`results/m3-entry-root-trial-20261003/control-targeted/`. Raw candidate:
`results/m3-entry-root-self-pointer-20261003/full/` (coverage, pinned plugin
sources, two guest logs). Both guest batches reached `F_GUEST_END` through
`run-kvm.sh` with `-enable-kvm -smp 4`. The candidate's `root.cpp` is the
working-tree pass snapshot used for the trial, SHA-256
`3018a0dab6df4efb15c45a90e97a6b417f05259a5e080146b8145e104f215f3c`;
`inputs.json` records the pinned F/P/U revision `04fe5fdc` rather than this
trial pass source. Clang/LLVM 18.1.3; matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

These are synthetic-entry load admissions. No compiled source function was
substituted into the BusyBox call path. Arena compat isolation is not
verification.
