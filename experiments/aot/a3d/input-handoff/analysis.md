# Durable AOT constant-pool handoff

Question: can an exported JIT body link after its compiler preparation directory retires?

The TEST handoff at `a8fa35d5ac` reached the production linker with a SECTION manifest whose constant sidecars named missing node scratch. No deletion cause or regression commit is established. This was an input handoff failure, not compiler rejection.

The existing export collector now retains each distinct sidecar beside its exported objects using the existing pin helper. Multiple bodies share the retained path; collecting again replaces prior inputs safely. No instruction, verifier rule or ordinary call path changes.

Setup: the saved SECTION relocatable full-image object still held the original compiler-created `.rodata.aot.*` sections. The command in [config.json](config.json) extracts those sections and their relocation sections with upstream LLVM objcopy. Their bytes and symbol bindings are copied, not reconstructed from instructions or inferred from native tables. A retained copy of the manifest points its data references to this durable data-only ELF. The original SECTION manifest is preserved. TESTCLEAN now uses that handoff.

| Check | Result |
| --- | --- |
| Existing collector/linker unit, repeated collection then producer-sidecar removal | Pass; linked executable returns the pool value |
| Existing real KVM source-pool check on SECTION export guest | Pass; upstream JIT export, preparation-directory removal, native/JIT linked execution agree |
| Initial IMAGE full-configuration function check | Pass; actual full production relink and saved native/AOT BusyBox boot comparison |
| TEST strengthened full-configuration function check | Pass; fresh production relink, Kbuild/objtool/BTF/compression and newly packaged AOT boot match native BusyBox |

The KVM fixture uses `/workspaces/SECTION-inputs/export-guest.bzImage`, the retained IMAGE upstream backend and exporter. The full check uses SECTION's original native object, BTF and decoder and its saved native/AOT images. [Results](results.csv) and config identify raw logs and guest outputs. An initial fixture attempt skipped for an unset backend variable; `constant-handoff-kvm.log` preserves that non-result, and the configured retry supplies execution evidence.

TEST subsequently strengthened the full-configuration check to run the production image builder and boot that invocation's output. Its `20261031T184149Z` run at `57186069ca5a` with shared drafts performs the actual `LD vmlinux.o`, objtool, modpost, BTF and compression stages. The resulting TEST image #282 passes paired BusyBox comparison against SECTION's native image using this durable manifest. [Config](config.json) retains the build inputs and raw output references. This result comes from TEST's real KVM run; IMAGE did not replay it.

Limits: the initial IMAGE check used saved images; the later TEST run supplies the newly packaged full-image evidence. These runs prove the sidecar recovery and retention mechanism and finite BusyBox parity for SECTION's existing full-configuration cohort. They do not establish complete source regeneration, coverage, or any ordered A3d rung completion. The per-rung production recipes are now wired in `976cfd69e1`; the actual matching rung 1 source compilation is running separately, with export and boot still pending.

Conclusion: exported sidecars now survive producer retirement, and the reported full-configuration missing-sidecar failure is repaired from retained compiler output through a fresh production build and real boot comparison.
