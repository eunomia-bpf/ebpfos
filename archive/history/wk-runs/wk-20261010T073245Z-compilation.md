# wk-20261010T073245Z: incomplete batch

Raw: `results/wk-20261010T073245Z/`. [CSV extract](wk-20261010T073245Z-compilation.csv).

The whole-image compiler run has no completed summary. Compilation evidence does not establish stock admission, closure-complete or a completed incremental rerun time. No entry execution is claimed.

Compilation subsequently completed: 13885/20965 originals and 226 auxiliary bodies. Versus `results/wk-20261010T035509Z`, compiled originals changed +10: 10 gained, 0 lost. The named gains/losses and actual cache operations are extracted beside this analysis; stock loads and closure results remain pending. The compiler-checkpoint script and compressed compilation-only table retain the calculation.

Raw logs and generated payloads remain until a completed or explicitly abandoned checkpoint is published.

This checkpoint independently cross-checks all 21,320 original/auxiliary row names against inventory and all 14,111 emitted BPF ELF objects/retained bitcode units. It validates gzip reads, BPF ELF architecture and bitcode headers; no compiler or KVM calls are made. The audit takes 96.463 seconds and reads 2,410,194,280 uncompressed object bytes. All canonical source/BTF/image input identities match the completed baseline. Multiple compiler artifacts changed, so the ten named compilation gains cannot be assigned to one rule.

The ten gains include `sha256_blocks_generic`, whose prior backend stack-limit compilation loss is restored. Independent body admission and closure are still pending; none of these compiled-only gains is counted as a new admission. Generated objects and units remain in use by the active batch and will be removed only after the completed load/report audit and its analysis/CSV publication. The newest two completed full raw runs remain alongside the active batch. Stock remains selected: U removed its wrong-null candidate rather than landing the typed-store rule. The [paired-run host controls](wk-20261010T073245Z-kernel-comparison-controls.md) record that separate observation.
