# v-bitfield-array-check-20261010

Raw: `results/v-bitfield-array-check-20261010/`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed packed-bitfield report](../../../experiments/v-verifier/BITFIELD-ARRAY-CHECK-20261010.md) checks the existing fixed-record array rule from `2601114b9`; it introduces no new compiler rule. LLVM 18.1.3/BPF v3 prepares actual `vt_do_kdgkbmode`, `vt_do_kdgkbmeta` and `vt_get_kbd_mode_bit` bodies against the in-place canonical inputs with unchanged stock verifier semantics and limits.

The [stock CSV](v-bitfield-array-check-20261010.stock.csv) keeps frozen baseline and current load records separate. Baselines reject unbounded offsets; current readers load with complete storage-byte loads and source bitfield masks/shifts. The actual Linux entries were not executed. The separate generic record-array comparison reports matching native/eBPF outputs across modes and flags, while host checks retain exclusions, idempotence and unchanged native lowering. These are bounded source/fixture checks, with no full-image or WK admission delta inferred.

The original extract preserves compiler arguments, prepared-unit selection, host summaries and generic comparisons. The experiment CSV supplies the named scoped results. This result remains evidence for the existing rule's tested storage domains; pointer, write and per-CPU contracts are unchanged. This saved-data review ran no compiler or guest and copied no canonical input.

CSV extracts: [v-bitfield-array-check-20261010.001.csv](v-bitfield-array-check-20261010.001.csv), [v-bitfield-array-check-20261010.stock.csv](v-bitfield-array-check-20261010.stock.csv), [BITFIELD-ARRAY-CHECK-20261010.csv](../../../experiments/v-verifier/BITFIELD-ARRAY-CHECK-20261010.csv).

Reader inspection version: 9.
Table format revision: 2.
