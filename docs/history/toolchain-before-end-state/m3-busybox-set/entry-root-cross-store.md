# Bounded synthetic entry: cross-argument pointer store (2026-10-03)

The entry-root analysis now selects arguments to a fixed point. A pointer
stored into another argument can be selected only after that destination
argument has independently passed the existing bounded byte-range walk.
This covers source patterns that put an input object's address in a separate
output slot without accepting an arbitrary pointer escape. The stock
verifier still checks the generated BPF.

The complete matching-image BusyBox execution set moved from **130 BPF
objects / 34 stock-verifier admissions** to **130 / 35** out of 1,021
functions (**+0 compiled, +1 admitted**). `find_submount` is the only changed
row: its synthetic null input produced `verifier_invalid_access` in control;
both arguments receive independently bounded map values in the candidate,
and the guest verifier admits the entry. No compiled or admitted row was lost.

Raw control: `results/m3-entry-root-self-pointer-20261003/full/`. Raw
candidate: `results/m3-entry-cross-root-20261003/full/` (coverage, pinned
plugin sources and two guest logs). Both KVM batches reached `F_GUEST_END`;
`run-kvm.sh` uses `-enable-kvm -smp 4`. The candidate's `root.cpp` is the
working-tree pass snapshot used in this trial, SHA-256
`e9b565b5eafb11040834d575d58d6033e0c68472cdc53ad6174fbf3f8091575f`.
`inputs.json` records the pinned F/P/U revision `04fe5fdc`; the pass snapshot
is identified by the source hash above. Clang/LLVM 18.1.3; matching image
SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

This is synthetic-entry load admission, not a live BusyBox replacement.
Arena compat isolation is not verification.
