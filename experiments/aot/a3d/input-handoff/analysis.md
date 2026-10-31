# Durable AOT constant-pool handoff

Question: can an exported JIT body link after its compiler preparation directory retires?

The TEST handoff at `a8fa35d5ac` reached the production linker with a SECTION manifest whose constant sidecars named missing node scratch. No deletion cause or regression commit is established. This was an input handoff failure, not compiler rejection.

The existing export collector now retains each distinct sidecar beside its exported objects using the existing pin helper. Multiple bodies share the retained path; collecting again replaces prior inputs safely. No instruction, verifier rule or ordinary call path changes.

Setup: the saved SECTION relocatable full-image object still held the original compiler-created `.rodata.aot.*` sections. The command in [config.json](config.json) extracts those sections and their relocation sections with upstream LLVM objcopy. Their bytes and symbol bindings are copied, not reconstructed from instructions or inferred from native tables. A retained copy of the manifest points its data references to this durable data-only ELF. The original SECTION manifest is preserved. TESTCLEAN now uses that handoff.

| Check | Result |
| --- | --- |
| Existing collector/linker unit, repeated collection then producer-sidecar removal | Pass; linked executable returns the pool value |
| Existing real KVM source-pool check on SECTION export guest | Pass; upstream JIT export, preparation-directory removal, native/JIT linked execution agree |
| Reported full-configuration function check | Pass; actual full production relink and saved native/AOT BusyBox boot comparison |

The KVM fixture uses `/workspaces/SECTION-inputs/export-guest.bzImage`, the retained IMAGE upstream backend and exporter. The full check uses SECTION's original native object, BTF and decoder and its saved native/AOT images. [Results](results.csv) and config identify raw logs and guest outputs. An initial fixture attempt skipped for an unset backend variable; `constant-handoff-kvm.log` preserves that non-result, and the configured retry supplies execution evidence.

Limits: the full function check boots already packaged images; it does not package its newly linked object. This repairs durable linker input availability and proves the generic retention mechanism with an actual JIT execution fixture. It does not establish a newly rebuilt full-image boot, complete source regeneration, coverage, or any ordered A3d rung completion. Per-rung compile/load recipes and matching AOT images remain separate pending work.

Conclusion: exported sidecars now survive producer retirement, and the reported full-configuration missing-sidecar link failure is repaired from retained compiler output.
