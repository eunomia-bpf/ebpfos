# Copy nullability

Raw: `results/v-copy-nullability-20261012/`; [key CSV](COPY-NULLABILITY-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Carry U’s checked non-null facts alongside buffer size/read-only and register roles | WK containing check pending | 2,048/2,048 separate-native pairs; 26 role controls plus actual source call |
| Retain the terminating nullable trusted-argument diagnostic | 0; reporting repair only | Two host diagnostic controls; exact real-KVM receipt replay, no new execution |

The actual nofault receipt from `wk-hubs-20261012T121333212466Z`, reused by [WK’s current scope/CSV](../../docs/history/wk-runs/wk-hubs-20261012T152042543474Z.md), rejects instruction 36: `Possibly NULL pointer passed to trusted arg0`. Its 20,094-byte log is not saturated (8,388,608-byte capacity). Source is `rdonly_mem_or_null`; the task-counter store already passed. The parser now reports pointer provenance instead of `no_diagnostic`, with unchanged verdict. This older image `5685a9928bbe` has no checked MOV-window consumer; the separate `b50432c09d3a` candidate reaches jump complexity after those consumers. U owns nullability inference and field phases; V applies the resulting checked contracts without fabricating non-null copy inputs or losing zero-length NULL behavior. The later user-copy runtime-clamp refusal remains separate.

The generic copy ABI now retains compatible `arg:nonnull` tags and uses U’s `sourceNonnullAt` facts when cloning real register bodies. Separate variants keep nullable callers from inheriting a stronger contract. Optimizer-only hints supply no fact; scalar user addresses acquire no pointer contract. U’s complete-source analysis infers two buffers in the existing copy control with object callers, and zero with its valid zero-length NULL callers; both preserve size pairs and instructions. Candidate `537ff7025036` matches separate native Linux for all four widths, overlap, misalignment and zero size. No original hub execution or hardware-fault claim. Core interfaces and field phases remain open under U’s rule; no fabricated annotation was added.

WK’s [first U-image attempt/CSV](../../docs/history/wk-runs/wk-hubs-20261012T155748862582Z.md) stopped before measurement because its default companion libbpf path was absent. Retry uses the retained build-tool archive through `EBPFOS_LIBBPF_ARCHIVE`: seven consumed source/header files match kernel `c51102437`, and the archive exports the L1 field-access API. No SDK rebuild or canonical input copy; the archive remains part of WK’s hashed recipe. Raw preparation receipt: `sdk-readback.json.gz`; failed controller output: `wk-scoped.log.gz`. Scoped retry is pending.
