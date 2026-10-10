# i-native-globals-20261004.tar.gz

Raw: `results/i-native-globals-20261004.tar.gz`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed Step 17 report](../toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-17-live-native-globals-and-valid-full-lto-btf-metadata) analyzes native globals lowered to typed extern declarations before dispatch and ABI packing. Immutable address-insignificant constants may use `.rodata`; unresolved symbols or debug types remain failures. This is a retired native/eBPF experiment, not today's compiled component model.

The historical report identifies pinned `f696333e3` IR, LLVM/Clang 18.1.3, `b691` passes, `a73` driver, `846a3c8d` ABI repair, corrected `bf5` map emitter and frozen libbpf `cc0b1e61`. Its matching-source metadata/scalar-registration image is `2b51c42eb9ffe0d32454196a5f6b2fbf32b6560d4a78ff4f4f3606baf0875e5c`, distinct from the original canonical image. The retained feature-vector preface independently records that image. Metadata came from **pahole v1.28 plus its encoder patch**, not unmodified upstream pahole. Later metadata documentation moved to v1.31; that later tool identity does not apply retroactively. The patch matched real ELF name, section, address and storage extent and removed duplicate DATASEC placement; it did not relax stock validation or its budgets.

The present compact archive retains input inventories, compiler/native-guest coverage, the native decision table, a classifier source and a libbpf archive. It contains no full control comparison, guest serial output, image, object set or invocation log. The earlier STATUS storage paragraph describes a larger historical archive; those absent members cannot be promised here or reconstructed. Reported setup failures, verbose-loader timeout, interrupted checkpoint resume and the typed-global load-only fixture are attributed to that committed report, rather than recovered as new raw observations.

The [outcome CSV](i-native-globals-20261004.tar.gz.outcomes-001.csv) preserves native compilation separately from native guest loads and their first diagnostics. Every emitted function has a matching guest row, and guest verdicts agree with the decision table; the [summary CSV](i-native-globals-20261004.tar.gz.summary-001.csv) records these joins and distributions. Compilation coverage retains `not_run` guest fields even for objects tested by the separate guest table. The frozen provider table is an older selection that cites the invalid map-export run; it is not this experiment's complete paired control. Differences from that provider table therefore cannot be credited to native-global lowering.

Step 17 reports no individual admission gains or losses in its matched full generic-dispatch pair: repairing native-data relocation exposed later permission, scalar, read-only, call-ABI and extern failures. The retained native decision table supports those later failures and admissions, while the missing control means this review cannot independently rebuild the paired delta. Earlier mixed-object loader selections use different compiler recipes/images and are separate baselines. No composed BusyBox execution was reported, and the diagnostic `jiffies_64` fixture loaded without executing its global read.

The [named address CSV](i-native-globals-20261004.tar.gz.addresses-001.csv) resolves the headerless symbol / hexadecimal-address input using the [historical C++ consumer](https://github.com/eunomia-bpf/ebpfos/blob/810dae371/tools/componentizer/indirect/pass.cpp#L586). The [input CSV](i-native-globals-20261004.tar.gz.inputs-001.csv) preserves requested roots, the captured feature-vector comments and records, bound-pair names, and operation / decimal image-local BTF IDs. These linker/metadata inputs supply neither admission nor pointer authority. Missing assembly-only or filtered native metadata stays unavailable.

The saved failures and the zero-gain conclusion remain scoped to that old compiler and image; native imports, arena isolation, coexistence and post-emission repairs are retired under the [current design](../../design.md). This review streamed retained text only, ran no compiler or guest and copied no IR, BTF, binary or image. Earlier extracts remain intact. The schema hold is resolved; retirement follows publication.

Supplemental address extracts: [i-native-globals-20261004.tar.gz.addresses-001.csv](i-native-globals-20261004.tar.gz.addresses-001.csv), [i-native-globals-20261004.tar.gz.addresses-002.csv](i-native-globals-20261004.tar.gz.addresses-002.csv), [i-native-globals-20261004.tar.gz.addresses-003.csv](i-native-globals-20261004.tar.gz.addresses-003.csv), [i-native-globals-20261004.tar.gz.addresses-004.csv](i-native-globals-20261004.tar.gz.addresses-004.csv).

Supplemental outcome extracts: [i-native-globals-20261004.tar.gz.outcomes-001.csv](i-native-globals-20261004.tar.gz.outcomes-001.csv).

Supplemental input and summary extracts: [i-native-globals-20261004.tar.gz.inputs-001.csv](i-native-globals-20261004.tar.gz.inputs-001.csv), [i-native-globals-20261004.tar.gz.summary-001.csv](i-native-globals-20261004.tar.gz.summary-001.csv).

Original extract: [i-native-globals-20261004.tar.gz.001.csv](i-native-globals-20261004.tar.gz.001.csv).

Reader inspection version: 9.
Table format revision: 2.
