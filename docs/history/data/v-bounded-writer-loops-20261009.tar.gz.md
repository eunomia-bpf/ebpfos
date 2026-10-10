# Bounded writer loops: historical evidence

Raw: `results/v-bounded-writer-loops-20261009.tar.gz`. Original CSV pages: [v-bounded-writer-loops-20261009.tar.gz.001.csv](v-bounded-writer-loops-20261009.tar.gz.001.csv), [v-bounded-writer-loops-20261009.tar.gz.002.csv](v-bounded-writer-loops-20261009.tar.gz.002.csv), [v-bounded-writer-loops-20261009.tar.gz.003.csv](v-bounded-writer-loops-20261009.tar.gz.003.csv).
[Source/schema evidence](v-bounded-writer-loops-20261009.tar.gz.schema.csv) preserves the actual writers,
commands, saved delta and previous analysis's technical observations.
[Named contract tables](v-bounded-writer-loops-20261009.tar.gz.contracts.csv) preserve every before/after entry.
[Lane round history](../2026-10-10-v-verifier-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Bounded source writer loops | Unmeasured; no rule admission credit | Separate saved native/eBPF KVM boots for `v_loop_byte_outputs`: 4,096 pairs, zero differences; six-word observations also report zero differences. |

Baseline BPF loading rejects R0 nullable-memory access. Non-null proof
controls retain the LLVM error requiring a statically proven non-null object.
An initial comparison imposed unusable 1 GiB bitmap requirements; the final
rule excludes large symbolic loop domains. Source linking types and
executable bytes remain unchanged. Core execution, pointer-result admission
and WK delta remain unmeasured. The historical differential image digest is
`7ed994436eae`; source/compiler identities and exact commands remain in CSV.
No BusyBox run or whole-image runtime coverage follows.

## Contract table meaning

Saved `contracts.cpp` emits function name, zero-based LLVM argument index
and terminal debug-type size in bytes, after stripping `DIDerivedType`
wrappers and selecting nonnull-memory arguments. This third value is not
`writableByteExtent`, allocation extent or lifetime. The global-root script
changes definitions to external linkage and `dso_local` for isolated-root
compiler diagnostics; it performs no stock loads. Independent comparison
of the saved before/after global tables agrees with the recorded delta.
No current image was prepared or compiled for this comparison.

The other saved tables match historical `e3a8a9736` ownership declarations
and `1f8543dc9` fixture operation/decimal BTF IDs, as defined by the
[consuming source](v-global-address-words-20261009.tar.gz.schema.csv).
Fixture IDs belong to their historical fixture image. Prior positional data
and repetition-count/first-last-coordinate limitations remain recorded;
artifact classifications stay build diagnostics.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `0ec7274f`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
