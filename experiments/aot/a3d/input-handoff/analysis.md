# Complete and durable AOT input handoff

Question: can exported JIT inputs survive preparation retirement, and can a failed batch export leave a partial image manifest available to the linker?

The TEST handoff at `a8fa35d5ac` reached the production linker with a SECTION manifest whose constant sidecars named missing node scratch. No deletion cause or regression commit is established. This was an input handoff failure, not compiler rejection.

The existing export collector now retains each distinct sidecar beside its exported objects using the existing pin helper. Multiple bodies share the retained path; collecting again replaces prior inputs safely. No instruction, verifier rule or ordinary call path changes.

The subsequent matching rung 1 run exposed another handoff failure: the outer batch exporter published its successful prefix as `manifest.json` even after another export guest failed. The existing producer now removes the previous aggregate at invocation start and atomically publishes the aggregate only after all its guests succeed. Individual batch inputs, objects, manifests and failure diagnostics remain available for resume. No compiler or JIT decision changes. The boot check can therefore consume the producer's completed manifest without treating a failed export as permission to leave compiled bodies native.

Setup: the saved SECTION relocatable full-image object still held the original compiler-created `.rodata.aot.*` sections. The command in [config.json](config.json) extracts those sections and their relocation sections with upstream LLVM objcopy. Their bytes and symbol bindings are copied, not reconstructed from instructions or inferred from native tables. A retained copy of the manifest points its data references to this durable data-only ELF. The original SECTION manifest is preserved. TESTCLEAN now uses that handoff.

| Check | Result |
| --- | --- |
| Existing collector/linker unit, repeated collection then producer-sidecar removal | Pass; linked executable returns the pool value |
| Existing real KVM source-pool check on SECTION export guest | Pass; upstream JIT export, preparation-directory removal, native/JIT linked execution agree |
| Initial IMAGE full-configuration function check | Pass; actual full production relink and saved native/AOT BusyBox boot comparison |
| TEST strengthened full-configuration function check | Pass; fresh production relink, Kbuild/objtool/BTF/compression and newly packaged AOT boot match native BusyBox |
| Aggregate publication unit | Pass; a failed later batch removes the old aggregate and retains the successful batch; repaired collection publishes the result |
| Aggregate export KVM | Pass; source function address passes the production batch exporter, links symbolically, and agrees with native execution |

The KVM fixture uses `/workspaces/SECTION-inputs/export-guest.bzImage`, the retained IMAGE upstream backend and exporter. The full check uses SECTION's original native object, BTF and decoder and its saved native/AOT images. [Results](results.csv) and config identify raw logs and guest outputs. An initial fixture attempt skipped for an unset backend variable; `constant-handoff-kvm.log` preserves that non-result, and the configured retry supplies execution evidence.

TEST subsequently strengthened the full-configuration check to run the production image builder and boot that invocation's output. Its `20261031T184149Z` run at `57186069ca5a` with shared drafts performs the actual `LD vmlinux.o`, objtool, modpost, BTF and compression stages. The resulting TEST image #282 passes paired BusyBox comparison against SECTION's native image using this durable manifest. [Config](config.json) retains the build inputs and raw output references. This result comes from TEST's real KVM run; IMAGE did not replay it.

The aggregate publication control uses the existing collector test with real BPF compiler inputs and retained x86 ELF exports. Its failed second guest status is a host fixture, not a claimed KVM failure injection. The existing native-function-address KVM case now invokes `tools.aot.census_export` and executes its linked output against the native fixture in a second real guest. It uses matching native32 `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched/native.bzImage`, `/workspaces/IMAGE-inputs/exporter-pools/image_export`, and the same cohort's config. Raw export and execution output is retained under `results/rung1-minimal/complete-export-publication-kvm/`. No host test node was added.

Limits: the initial IMAGE check used saved images; the later TEST run supplies the newly packaged full-image evidence. These runs prove the sidecar recovery and retention mechanism and finite BusyBox parity for SECTION's existing full-configuration cohort. They do not establish complete source regeneration, coverage, or any ordered A3d rung completion. The matching rung 1 source compilation and preparation completed, but its real export still fails; the retained self-function-address failures were sent to COMPILER. Its running exporter imported the old publication code and must not supply a completed image. Ordered rung 1 link and boot remain pending. The focused aggregate KVM check proves only its source fixture, not the complete rung.

Conclusion: exported sidecars survive producer retirement, and failed batch exports no longer publish partial image inputs. The reported full-configuration missing-sidecar failure is repaired through a fresh production build and real boot comparison; ordered rung boot remains open.
