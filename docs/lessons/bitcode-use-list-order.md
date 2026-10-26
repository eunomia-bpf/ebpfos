# Metadata-only bitcode writing changed generated instructions

The [scope experiment and CSV](../../experiments/p-verifier-scope-20261026/analysis.md)
re-emitted 1,798 compiled units after adding D metadata. With ordinary bitcode
writing, 51 objects differed from the archived compiler's objects: 46 only in
BTF, but five also in instruction sections. Rebuilding each of those five
original inputs with the exact archived code generator reproduced its original
object. LLVM instruction equality alone was insufficient to establish equal
backend inputs.

`WriteBitcodeToFile(..., true)` preserves LLVM use-list order. After that change,
all 16,540 original compiled units retained identical instruction sections;
16,537 complete objects matched, with three BTF-only differences remaining.
The original five differing objects, transformed bitcode, commands and counts
remain under `results/p-verifier-scope-20261026/D-initial/`. This is compiler
evidence, not a new verifier verdict or a proof that the three BTF variants
will load. [Compiled-object CSV](../../experiments/p-verifier-scope-20261026/step2-codegen.csv).

Use-list order affects later compiler choices even when a pass changes only
descriptive metadata. Preserving it avoids that observed source of unrelated
code changes; comparing actual emitted objects still exposes remaining BTF
changes. [AGENTS.md](../../AGENTS.md) owns evidence and whole-image acceptance;
this lesson adds no new repository rule.

The [October26 E writer continuation/CSVs](../../experiments/u-imports/loop-order-20261026/analysis.md) checks the serialized source image as well as the in-memory edit. The preceding E artifact and the explicitly preserving writer both retain all 20,965 detailed LLVM hashes and ordinary SSA use orders, including both frozen lists; no regression is attributed to that cohort. A noncanonical-order fixture does lose its explicit ordering through the old writer while keeping its structural hash, and the preserving writer retains it. Five complete regenerated E objects match the previously KVM-tested objects. These are source/object diagnostics without a new verifier run, whole-image object comparison or admission gain. The old artifact, fixture and raw before/after records remain under `results/u-loop-order-20261026/`.
