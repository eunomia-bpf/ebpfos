# SHA helper-inlining preparation and completed pressure trials

Recorded from `results/p-sha-inline-20261010/`. A C++ LLVM 18 host trial removes `noinline` and adds `alwaysinline` on local opcode computation helpers. The [initial backend outcomes](p-sha-inline-20261010.backend-outcomes.csv) retain outlined/inlined stack rejection and the original C caller's unsupported stack arguments. The [pre-frame objects](p-sha-inline-20261010.pre-frame-objects.csv) preserve allocations/spills before final frame insertion, without inventing an emitted frame or verifier result.

The producer subsequently adds a bounded private-frame cells trial and archives the run. Its [completed pressure analysis](p-sha-inline-20261010.tar.gz.md) and [final trial data](p-sha-inline-20261010.tar.gz.trial-outcomes.csv) resolve the preparation hold. Both candidate changes remain withheld; neither supplies emitted/admitted gain. Preparation availability is in the [index](INDEX.md); producer compression/removal supplies no DA freed-space credit. The [stack/vector lesson](../../lessons/assembly-stack-and-vectors.md) keeps the observed contrary outcomes.

Current assessment: completed host diagnostics only, with no new stock load, KVM comparison, product rule, original SHA execution or attributed WK gain. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
