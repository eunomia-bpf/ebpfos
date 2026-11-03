# Retained units in runtime components

## Question

Can the existing runtime component compiler consume retained per-function compiler products, keep private bodies inside each holder and preserve discovered entry bindings without repeating Source extraction or lowering?

## Setup

The complete Native9 transaction remains failed before publication on the standalone private target `entry_prepare`. Its body-loading receipt and original stderr remain in `results/link-rung1-cursor-runtime/`. The preceding private-call closure repair is documented separately in `../private-conventions/analysis.md`; it does not prove full holder publication.

The shared component linker already accepts a function/unit TSV and `--compiled-units`, preserves generated helpers and checks separately compiled interfaces. The existing `compile_components` function now accepts that intake through `units` and `linker`. It also accepts UNITS' standard `compilation.json` directly, deriving the same linker input table from each row's function and retained `lowered.bc` path. The generated table remains beside the prepared catalog. No source extraction, lowering replay or handwritten per-function map is needed. Every producer row enters that index: an earlier emission outcome does not decide a newly composed holder's emission; missing inputs still reach the existing linker and prevent a completed plan. It composes each catalog component from retained lowered products, then uses the same optional storage binding, entry driver, component packager, production backend and transaction preparation. Original-source intake retains its existing extractor/lowering path. No second compiler, component planner, publication mechanism or source-selection filter is introduced.

Inputs must precede native import packaging: an explicitly bound `.ksyms` import retains its existing native boundary in the shared linker. Component membership and entry bindings still come from the compiler catalog. This step adds neither independent entries for private members nor permission to publish incomplete holders. Missing units remain actual compiler input failures, with diagnostics and no completed transaction plan.

Existing host tests exercise retained private members in holders, ordinary outside imports, multiple entry programs in one component, renamed functions and a missing-unit failure. Deliberately nonexistent source intake commands establish that the retained path does not replay extraction/lowering. No host item is added. The direct-manifest extension of the same host transaction control retains an earlier-codegen-outcome row and verifies a missing manifest member fails at composition; this synthetic host metadata checks intake behavior, not a newly observed backend result.

The existing KVM private-import check first retains its prior private-call preparation controls, then composes the caller and private member from their prepackaging products through the new intake. Only the caller enters its runtime binding plan. Final emission uses the qualified v6 backend, not the stock compiler used for host preparation diagnostics. The existing exporter loads/JIT-exports the actual component on Native49, and a second KVM execution compares the linked and native object outputs. Kernel, backend and exporter paths/SHA256 values are in `results/link-rung1-retained-components/cache-member-inputs.json`; exact locked commands are retained beside it. Each guest has 2048 MiB; frontend and host tooling are LLVM 18.

A subsequent run of that same production KVM check supplies the retained products through the UNITS manifest rather than a manually constructed TSV. The exact environment and serialized host/KVM commands are in `results/link-unit-manifest-intake/`. Both the actual private callee and caller execute through the exported component and match the native control. This does not attempt live kernel publication.

## Results

| Check | Result | Evidence |
|---|---|---|
| Existing host component and exact-callable controls, extended with retained intake | Pass | `results/link-rung1-retained-components/host-status.json`, `host.log` |
| Production private component load/export on Native49 | Pass | `results/link-rung1-retained-components/kvm-cache-members/guest-import-closure/export/` |
| Linked private-member execution versus native in KVM | Pass | `results/link-rung1-retained-components/kvm-cache-members/guest-import-closure/execution/`, `kvm-cache-members-status.json` |
| Direct UNITS-manifest host transaction and missing-member control | Pass, 2.1885 s | `results/link-unit-manifest-intake/host-status.json` |
| Direct UNITS-manifest production Native49 load/export and native/linked execution | Pass, 14.4267 s | `results/link-unit-manifest-intake/kvm-status.json`, `kvm/guest-import-closure/` |
| Attempted L1 check using older LIVEAOT fixture | Fails before publication with incompatible callable prototype (-91) | `results/link-rung1-retained-components/kvm/` |
| Current AOT51 image diagnostic and metadata retry | Both fail before publication with ENOENT; later cold-lookup diagnosis is separate | `results/link-rung1-retained-components/kvm-current/`, `kvm-matching-lifetime/` |

The failed L1 attempts are preserved separately from the passing cache-member check. They used a prepared cached Linux `hex_to_bin` body and retained startup inputs. A current-image observer was built using the same configuration as Native49, without adding entry padding. The initial hypothesis that the resident startup helper was freed init text was false: actual ELF inspection shows `.text` and an AOT entry record. Refreshing Source-section metadata did not fix ENOENT. Those failure receipts alone establish no compiler or verifier cause. Subsequent hardware tracing and same-object final-link execution isolate a separate generic weak-symbol export bug; see [the diagnosis](../l1-weak-symbols/analysis.md). It remains a COMPILER repair, not a passing live-publication result.

## Limits and conclusion

The retained-unit intake is implemented and passes host and production KVM component execution checks. It reuses the shared linker rather than reconstructing cached functions in another pipeline. Its successful KVM result proves load/export and linked execution, not kernel entry-replacement publication or restoration.

The complete runtime problem remains open. Full Native9 still fails before publication, and the additional AOT51 L1 diagnostics also failed. Applying complete compiler-derived holder bindings to the full retained body set, then proving output equality and restoration, is still required. No failed test is described as passing, and no full runtime retry or higher-rung runtime result is claimed.

## Temporary LINK qualification on repaired Native2, 2026-11-03

The same agent now owns the operator-authorized generic repairs and measurement. The retained-manifest host control passes (98.91501835547388 seconds). The existing private-callee retained-intake KVM control also passes against repaired Native2 (116.46302569843829 seconds): the holder is compiled from the supplied manifest and loaded/exported/executed through the production path. Exact current linker/driver/packager artifacts are recorded in results/link-nums-runtime-repair/catalog/tools.json; their build cache is the existing shared test toolchain. No Source extraction/lowering is replayed by this intake.

Full catalog discovery uses all three captured modules, including the namespaced non-LTO startup modules, and the qualified DWARF-lifetime reader. Standard LLVM linking initially rejected their different Code Model flags. Only that flag is normalized on disposable startup analysis copies to the actual main-module value2; function attributes, assembly, debug info and other flags remain intact. Native capture and retained lowered units are unchanged and own execution. Exact source/copy paths and old/new values: results/link-nums-runtime-repair/catalog/analysis-inputs.json. A first Python module invocation exited0 without producing a catalog and was not accepted; the corrected existing tools/rt.py components discover entrypoint is active. Previous invocation and merge receipts remain archived.

The full repaired Source retry is independent and active after the shared cache disk-full repair. Neither these focused controls nor a catalog establish full runtime publication, output equality or restoration. The new full runtime will use the existing direct compilation.json intake and every compiler-derived holder, without the historical missing-file filter or standalone private-target suppression.

## Catalog serialization memory repair, 2026-11-03

The owned diagnostic caused shared-container memory pressure and an automatic OOM restart at05:10:39 UTC; all running jobs in that container were interrupted. No manual Workspace/Pod/node restart was issued. The incident and recovery boundary are recorded in spark-manage47f76637, incident-logs/2026-11-03-ebpfos-catalog-memory-pressure.md. Root temporary caches were lost; retained native inputs, all21236 lowered units, receipts and the existing venv survived. Owned Source/AOT preparation resumed through the original function recipe, preserving interrupted receipts. Other lanes were notified through functions.md; no interrupted job is relabeled a mechanism verdict.

Phase tracing completed DWARF inventory, table/storage lookup and holder closures before the runaway catalog JSON construction. The compiler emitted a separate inverse component_assignments object for every holder/member relationship, though repository search finds no consumer. That redundant diagnostic is removed; every component, member, source function, private member and binding remains. Consumed closure sets move into per-iteration ownership and are released on every exit path. No holder is merged, omitted or selected by a new filter.

The existing Components writer now serializes JSON/gzip incrementally to files, and both component-preparation catalog writes use that method. Discovery stages reader stdout through an automatically closed temporary file rather than buffering the native result alongside the reader; catalog open reads text directly. JSON decoding still materializes the complete document and is not an incremental parser. No cap, queue, wrapper, tier rule, denominator or measurement command was added or changed.

Three existing host controls pass (120.2478458834812 seconds); the existing private-callback holder KVM case passes on repaired Native2 (15.727636753581464 seconds), preserving both function holders and the operations holder. Actual complete Native2 inventory round trips through JSON and gzip without field changes. The discovery API exactly matches the direct reader on the existing holders fixture and propagates a failing reader. Commands, terminal receipts and comparisons: results/link-nums-runtime-repair/catalog-memory/.

A separate graph-only diagnostic finishes at4289120 KiB peak child RSS. It stops before catalog JSON construction and supplies allocation scale only, with diagnostic_only explicitly set. It is not full catalog, publication, workload equality or restoration acceptance. The full serialization and runtime checks remain required. The same agent repaired and measures these mechanisms.

The first full serialization retry was stopped with SIGTERM at06:49:44 UTC after reader RSS again grew to12.2GiB. Its failure receipt and process state remain in catalog-memory/full-reader-stop.json; it is a resource interruption, not a compiler/verifier refusal. The inverse-array removal alone was insufficient. The same existing C++ producer now emits each complete component through LLVM JSON OStream before constructing the next, retaining all membership and binding fields and the same JSON schema. It no longer accumulates a whole-catalog C++ JSON array alongside the remaining graph.

Three existing host controls pass in49.896991s; the existing holder KVM test passes on repaired Native2 in11.659511s. The previous and streamed producers return exactly equal parsed JSON on the original holder fixture. Commands and receipts are in results/link-nums-runtime-repair/catalog-stream/. Full serialization and runtime acceptance remain pending. The same agent repairs and measures.

The complete repaired Native2 catalog now passes in810.777196 seconds. Peak child RSS is10108668 KiB across discovery, parsing and serialization; the native reader plateaued near4.1GiB during streamed output. The completed catalog is3089285538 bytes. This is full catalog acceptance, not full runtime publication or a coverage result. The standard retained-unit component compilation has started from the complete catalog and every producer row; no holder/member selection was added. The same agent repaired and measures.
