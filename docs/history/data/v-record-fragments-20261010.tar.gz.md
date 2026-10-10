# Integer record layout and register fragments

Recorded from `results/v-record-fragments-20261010.tar.gz`; the earlier [directory snapshot](v-record-fragments-20261010.md) captured preparation only. C++ LLVM lowering preserves logical source descriptions while handling complete integer result/argument fragments and trailing allocation padding. Clang/LLVM 18.1.3 targets BPF v3. The saved source state identifies local candidate files and references canonical October 6 IR/BTF plus prepared WK input, rather than asserting every file equals the recorded baseline revision.

The [outcome extract](v-record-fragments-20261010.tar.gz.outcomes.csv) retains each attempt separately. The first generic KVM fixture rejects nested-stack-array pointer OR; an aggregate-emission attempt misses converted debug slices; an early negative generator asserts after Clang removes its expected entry store. Final host controls preserve native return ABI, idempotence, logical link type and complete integer register values while rejecting escaping, pointer/float, incomplete or mismatched descriptions. Host pairing and separate-unit linking remain diagnostics.

The completed generic-expressions fixture compares separately run native and BPF KVM output with no observed differences. Native uses canonical Linux, while BPF execution uses the existing #108 test-run-capable image. A separate canonical stock load accepts the generic object's exports. These distinct images/operations cannot be collapsed into canonical stock fixture execution. The original observation CSVs in the [index](INDEX.md) retain guest identities, diagnostics and per-case values.

The real Linux bodies `arg_merge_offsets` and `__arg_track_join` move from aggregate-emission failure to objects, but scoped canonical admission remains absent: one rejects loop analysis and the other cannot open with its real callee missing from the single-body object. Those bodies do not execute. Their missing-callee outcome does not substitute for WK callee linking, and the containing whole-image admission delta remains pending in the owner [report](../../../experiments/v-verifier/INTEGER-RECORD-FRAGMENTS-20261010.md).

Current assessment: bounded integer-record ABI and fixture evidence, preserving private allocation extent and precise debug fragments without adding a source-object memory contract. Nested stack-array lowering remains unresolved. Canonical stock admission, test-run fixture execution and Linux load-only failures retain separate scopes; no new whole-kernel admission or boot is inferred. Existing [debug-fragment lesson](../../lessons/debug-fragment-whole-variable.md) records the distinction between slices and whole-source descriptions.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
