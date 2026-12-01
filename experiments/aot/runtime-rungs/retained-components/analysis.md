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

The same agent now owns the maintainer-authorized generic repairs and measurement. The retained-manifest host control passes (98.91501835547388 seconds). The existing private-callee retained-intake KVM control also passes against repaired Native2 (116.46302569843829 seconds): the holder is compiled from the supplied manifest and loaded/exported/executed through the production path. Exact current linker/driver/packager artifacts are recorded in results/link-nums-runtime-repair/catalog/tools.json; their build cache is the existing shared test toolchain. No Source extraction/lowering is replayed by this intake.

Full catalog discovery uses all three captured modules, including the namespaced non-LTO startup modules, and the qualified DWARF-lifetime reader. Standard LLVM linking initially rejected their different Code Model flags. Only that flag is normalized on disposable startup analysis copies to the actual main-module value2; function attributes, assembly, debug info and other flags remain intact. Native capture and retained lowered units are unchanged and own execution. Exact source/copy paths and old/new values: results/link-nums-runtime-repair/catalog/analysis-inputs.json. A first Python module invocation exited0 without producing a catalog and was not accepted; the corrected existing tools/rt.py components discover entrypoint is active. Previous invocation and merge receipts remain archived.

The full repaired Source retry is independent and active after the shared cache disk-full repair. Neither these focused controls nor a catalog establish full runtime publication, output equality or restoration. The new full runtime will use the existing direct compilation.json intake and every compiler-derived holder, without the historical missing-file filter or standalone private-target suppression.

## Catalog serialization memory repair, 2026-11-03

The owned diagnostic caused shared-container memory pressure and an automatic OOM restart at05:10:39 UTC; all running jobs in that container were interrupted. No manual Workspace/Pod/node restart was issued. The incident and recovery boundary are recorded in spark-manage47f76637, incident-logs/2026-11-03-ebpfos-catalog-memory-pressure.md. Root temporary caches were lost; retained native inputs, all21236 lowered units, receipts and the existing venv survived. Owned Source/AOT preparation resumed through the original function recipe, preserving interrupted receipts. Other workstreams were notified through functions.md; no interrupted job is relabeled a mechanism verdict.

Phase tracing completed DWARF inventory, table/storage lookup and holder closures before the runaway catalog JSON construction. The compiler emitted a separate inverse component_assignments object for every holder/member relationship, though repository search finds no consumer. That redundant diagnostic is removed; every component, member, source function, private member and binding remains. Consumed closure sets move into per-iteration ownership and are released on every exit path. No holder is merged, omitted or selected by a new filter.

The existing Components writer now serializes JSON/gzip incrementally to files, and both component-preparation catalog writes use that method. Discovery stages reader stdout through an automatically closed temporary file rather than buffering the native result alongside the reader; catalog open reads text directly. JSON decoding still materializes the complete document and is not an incremental parser. No cap, queue, wrapper, tier rule, denominator or measurement command was added or changed.

Three existing host controls pass (120.2478458834812 seconds); the existing private-callback holder KVM case passes on repaired Native2 (15.727636753581464 seconds), preserving both function holders and the operations holder. Actual complete Native2 inventory round trips through JSON and gzip without field changes. The discovery API exactly matches the direct reader on the existing holders fixture and propagates a failing reader. Commands, terminal receipts and comparisons: results/link-nums-runtime-repair/catalog-memory/.

A separate graph-only diagnostic finishes at4289120 KiB peak child RSS. It stops before catalog JSON construction and supplies allocation scale only, with diagnostic_only explicitly set. It is not full catalog, publication, workload equality or restoration acceptance. The full serialization and runtime checks remain required. The same agent repaired and measures these mechanisms.

The first full serialization retry was stopped with SIGTERM at06:49:44 UTC after reader RSS again grew to12.2GiB. Its failure receipt and process state remain in catalog-memory/full-reader-stop.json; it is a resource interruption, not a compiler/verifier refusal. The inverse-array removal alone was insufficient. The same existing C++ producer now emits each complete component through LLVM JSON OStream before constructing the next, retaining all membership and binding fields and the same JSON schema. It no longer accumulates a whole-catalog C++ JSON array alongside the remaining graph.

Three existing host controls pass in49.896991s; the existing holder KVM test passes on repaired Native2 in11.659511s. The previous and streamed producers return exactly equal parsed JSON on the original holder fixture. Commands and receipts are in results/link-nums-runtime-repair/catalog-stream/. Full serialization and runtime acceptance remain pending. The same agent repairs and measures.

The complete repaired Native2 catalog now passes in810.777196 seconds. Peak child RSS is10108668 KiB across discovery, parsing and serialization; the native reader plateaued near4.1GiB during streamed output. The completed catalog is3089285538 bytes. This is full catalog acceptance, not full runtime publication or a coverage result. The standard retained-unit component compilation has started from the complete catalog and every producer row; no holder/member selection was added. The same agent repaired and measures.

A separate finite global Native2 entry diagnostic finishes with the replacement body loaded in the trusted tier but L1 publication returning-2. The transaction explicitly records published=false and restored=false. Actual original entry bytes are8d87d1ffff008d4fc6ba2f00000029fa, with no reserved entry NOP; this configuration has FUNCTION_TRACER, CGROUPS and EBPFOS_PTVIEW disabled. This is the existing source-probe worker check invoked for the native global-entry arm, using only its unchanged hex replacement version to isolate publication. It is not a full-runtime or AOT verdict and establishes no whole-image zero. The complete catalog/holder route remains under test. Evidence: results/link-nums-runtime-repair/native-entry-control/{status.json,failure.log,runtime-entry/run/transaction.json.gz}. The same agent repairs and measures.

## Runtime-only binding intake, 2026-11-03

The operator assigned AOT live replacement to LIVE and kept this agent as temporary LINK owner for the complete runtime transaction. A fresh matching Native1/Source capture uses the already retained /workspaces/LIVEAOT-inputs/kernel.config unchanged. CGROUPS, PTVIEW and AUTOBIND are enabled; FUNCTION_TRACER is disabled. This is a separate runtime configuration, not a relabeling of canonical Native49/AOT51. Kernel revision, shared drafts, build commands and terminal receipts are retained in results/link-nums-runtime-repair/runtime-native/.

A finite unchanged hex-body control loads but returns-95 before publication: it has neither a native instruction binding nor a data holder. Its completed guest marker does not make the transaction pass. The existing per-view kernel policy instead supplies real syscall-table and operations-holder bindings. The catalog now discovers actual native syscall slots through --task-view, following the kernel's existing management-syscall reservation and ambiguous-target policy. A syscall data binding does not make its ordinary native text patchable: direct callers and other callback holders keep their private Source copies. No compiler output is refused or assigned Native by this discovery.

The initial plain llvm-link preparation fails because the captured kernel and early-boot modules have different native Code Model flags. The failure remains at runtime-catalog/source-link-status.json and source-link.log. The existing reader now accepts additional original modules with --source-module. Its analysis-only LLVM merge retains the primary Code Model as an override; it emits no merged compiler IR and changes no retained input or code-generation setting. Other module flags and LLVM linking diagnostics remain effective.

The focused host control passes with independently compiled, different-code-model Source inputs and a private cross-module callee. The existing private-callback holder KVM test passes on runtime Native1, preserving its original holder assertions and checking real syscall slots, repeated targets, management reservation and private caller copies. Pytest reports57.59 seconds; the terminal receipt includes waiting on the existing shared test lock. Exact commands and raw output are in results/link-nums-runtime-repair/syscall-bindings/.

A 3,089,285,538-byte duplicate catalog from the deliberately interrupted older component compilation was retired after finding no open reader or active command. Its primary catalog remains. Receipt: /workspaces/nums-inputs/receipts/runtime-duplicate-catalog-retirement.json. Current passing inputs, analysis and small receipts remain retained under the single own build root.

Full Source compilation remains active. Full mixed-module discovery is prepared but waits whenever node memory is below the maintainer's12GB start requirement. These focused checks establish catalog intake only; no complete runtime publication/restoration, six-number result or AOT live-replacement pass is claimed. Under the maintainer's explicit exception, the same agent repairs the mechanisms and will run the measurement; no independent implementation/measurement claim is made.

The production workload runner now consumes the producer's explicit file manifest, including measurement's already expanded image/ inputs, without replacing that selection with a directory scan. Transaction objects stay in the linked arm; producer member/operations sidecars accompany the plan. The existing cgroup option is forwarded to image-link. An explicitly empty manifest remains empty. The three existing host tests pass; their cycle control covers directory, manifest, expanded and empty-manifest inputs.

A focused execution control packages the unchanged __x64_sys_getuid body from the matching runtime Source product through the shared driver, native component packager, backend and image-plan producer. Both native and linked KVM guests complete and their uid workload output matches. The production per-view transaction records nonzero program/target BTF IDs, kernel_rule publication=true and restored=true, with returncode0. The receipt and comparison are in syscall-bindings/runner-kvm/; runner-receipt-check.json retains the checked receipt path. This qualifies the runner repair and an actual Linux-source syscall binding, not the complete configured runtime set. Full runtime and its standard --resume measurement remain pending. The same agent repaired the mechanisms and will measure the completed runtime stage under the maintainer's explicit exception.

Operator-directed storage cleanup at 2026-11-03T10:19UTC reclaimed 266821632 allocated bytes: 129994752 from superseded trial binaries and a redundant uncompressed inventory validation output, plus 136826880 from losslessly compressing two historical diagnostic logs. The current runtime reader, compressed validation, current config/script references, active Source job products and all canonical/other-workstream inputs remain. The large older compiled/prepared directories are still named by current recipes and were preserved. Exact file sizes, allocated blocks, compressed replacements and absence of active readers are recorded in /workspaces/nums-inputs/receipts/storage-cleanup-20261103-trials.json. The first live volume check already showed 84% used before this cleanup; free-space gains from other workstreams are not attributed to this agent.

The prepared full-discovery command initially invoked the library module directly and exited0 without a catalog. That is an invocation error, not successful discovery or a compiler/verifier verdict. The original command/status are preserved, and runtime-catalog/discover-entrypoint-correction.json records correction to the existing tools/rt.py components discover entrypoint. The corrected full command has now started after a fresh 16GB-available check. No full-runtime measurement follows from command startup.

The actual full reader then reproduces the Code Model conflict despite the initial primary-only override. The earlier fixture's primary module had an implicit default and no Code Model flag, so it did not exercise two conflicting flag records. That gap is corrected in the existing fixture: primary and additional modules explicitly use small and large models, and ordinary llvm-link must first demonstrate the conflict. The reader now normalizes each additional module's in-memory analysis value to the accumulated primary value before linking. Retained Source files and all compiler/backend settings remain unchanged. The strengthened host control passes, and the existing Native1 holder KVM case passes in 25.66 seconds. Commands/status/output: syscall-bindings/{host-model-value,kvm-model-value}*. The actual full failed receipt is preserved under runtime-catalog/discover-previous-001; the corrected full retry is active. No full runtime or measurement acceptance is inferred.

During the corrected full catalog attempt, node available memory fell to 5 GB while the native producer was active. The same agent stopped only its identified catalog reader with SIGTERM before the previously observed roughly 10 GB JSON materialization. Source compilation and other workstreams remained running. This is a controlled resource interruption, not a compiler/verifier rejection; runtime-catalog/identifier-memory-interruption.json names the exact process, parent, command and memory snapshot.

The existing catalog discovery/open decoder now coalesces repeated immutable strings as each JSON object is decoded. Every holder, member, field and schema value remains present; there is no selection, admission rule, new dependency or parallel parser. The host control matches direct-reader output, API discovery, JSON and gzip exactly. The existing Native1 holder KVM test passes in 37.29 seconds and checks the decoded production catalog.

Reading the complete retained 3,089,285,538-byte Native2 catalog with the corrected loader passes in 258.482125 seconds at 6,042,112 KiB peak RSS. The earlier full discovery pipeline peaked at 10,108,668 KiB; the paths and run conditions differ, so this is not a controlled performance A/B. The new full-read memory receipt is syscall-bindings/full-shared-strings-memory-result.json. This is memory/intake qualification, not runtime execution or a coverage result. The complete matching Native1 catalog retry and Source completion are still required before the full transaction and its --resume measurement.

The matching Native1 full Source pipeline completes with exit 0 in 7111.913644 seconds. This is pipeline completion, not a coverage claim or an assertion that every group can be emitted. Full discovery across all three retained Source modules also completes with exit 0 in 1507.275524 seconds, publishing a 3,316,176,497-byte catalog. Peak child RSS for the complete discovery/read/write path is 6,489,856 KiB. Actual terminal receipts are runtime-source/compile-source-status.json and runtime-catalog/discover-status.json; discover-memory-result.json records memory.

The existing complete retained-unit component compiler is now active from /workspaces/nums-inputs/runtime-components.json into /workspaces/nums-inputs/build/runtime-components. It uses the matching Native1 image, completed Source products, full catalog and existing shared tools, with default scheduling. The fresh start check reported 19 GB available. No holder/member filter, new Native cause, tier change or separate compiler was introduced. Publication, workload parity and restoration remain required, followed by standard measure --resume. The same agent repairs and will measure.

The complete matching runtime workload recipe is retained at /workspaces/nums-inputs/runtime-run.json, with preparation receipt runtime-components/workload-recipe.json. It consumes the complete producer manifest, retains the prior full-runtime BusyBox/virtio console/block workloads and resource settings, and applies the already focused-KVM-qualified Native1 loader, cgroup setup and CPU arguments. It is prepared, not executed: the existing full component compiler must first finish. No full publication, restoration or runtime measurement result is inferred. The same agent repairs and will measure under the maintainer exception.

The matching runtime measurement inputs and receipt-reuse plan are prepared at /workspaces/nums-inputs/runtime-native1-measure.json and runtime-components/measurement-resume-plan.json. The planned KVM command exactly matches the existing measurement runtime argv; the existing test lock is acquired outside that recorded command. Measurement is not executed before the full runtime passes. A fresh standard compilation checkpoint will retain this cohort separately, followed by its saved runtime configuration and --resume using the actual passed command/status receipts. No metric, tier, denominator, command implementation or earlier canonical record changes. The same agent repairs and will measure.

The prepared Native1 measurement recipe initially named the compiler raw graph TSVs, which lack the source column. No measurement was executed from those inputs. The reference is corrected to source-aware inventories emitted by the existing tools.aot.rung split producer, built through the same compile_pass helper and run on all three retained Native1 Source modules with its documented empty selection file. This extracts metadata without recompiling or selecting bodies. The produced function names exactly match the original inventories; their native-entry mappings are empty, so none is lost. Source paths match the declared repository/kernel root. Build and all three inventory commands complete successfully. Exact commands/status, the rejected references, correction and identity comparison are retained under results/link-nums-runtime-repair/runtime-measure-inventory/. The producer waited inside the turn when shared available memory fell below12GB. Runtime compilation inputs and the active composition remain unchanged. This is measurement-input preparation, not full KVM or six-number acceptance; the same agent repairs and will measure.

The full composition remained active beyond three hours, so its route was reviewed while preserving the original process. CPU, input reads and log phases continue to advance; no compiler failure is inferred from duration. A constant-memory jq stream over the existing catalogue confirms substantial repeated private-closure work across holders, including large unbound groups. The topology diagnostic is compiler-work bookkeeping, not the C-definition denominator or any of the six coverage numbers, and does not locate a sampled CPU hotspot. Raw command/status and result: results/link-nums-runtime-repair/runtime-components/catalog-topology-{command,status,result}.json; the JSONL log retains the streamed records. Native1 entries inspected in the captured ELF are unpadded, consistent with CONFORM-027/3c80d5f058; adding entry padding is not a repair route. No holder filter, compiler policy or measurement implementation changed. Full runtime publication, parity, restoration and standard measurement remain pending. The same agent repairs and will measure.

The retained full composition now has a real terminal failure: component3 refuses mt_destroy_walk with an ABI mismatch. The original attempt exits1 after14122.576257 seconds; its worker for component4 was stopped only after the qualified repair, because the parent was already unwinding that failed attempt. This is not a timeout verdict. Original logs/descriptions are retained in runtime-components/failed-compose-20261103/ and compile-previous-000/compile-status.json; failed-attempt-worker-retirement.json records the exact stopped process.

The actual pair has equal physical types and matching logical Source graphs, including identical opaque declaration nodes. Its declaration retains zeroext on an i1 input while the compiled definition normalizes that input. The existing import adaptation rejected every extension repair when a logical pointer was opaque. The generic repair permits only the existing narrow-input normalization with an unchanged physical signature and the strict identical-forward-declaration graph proof. It changes no pointer transport, pointee layout, return contract, native boundary, holder selection or tier.

The actual retained pair reproduces the old failure and passes with the repaired linker. The existing function-units host check now exercises compiled execution and refusal of a different opaque declaration; it passes. The existing in-place private-callee KVM check is strengthened with the same opaque/scalar distinction and passes in11.66 seconds (outer receipt12.024165 seconds), including real export and native/linked execution equality. No host or KVM test node is added. Its first fixture attempt lacked the required BPF data layout and failed code generation before guest launch; that diagnostic remains in opaque-abi/kvm-fixture-layout-failure/. All exact commands and terminal receipts are under runtime-components/opaque-abi/.

The finite eight-unit phase timing completes in9.196316 seconds and is dominated by preparation on that small input. It does not identify the later full-component hotspot, and no speculative performance rule is introduced. Completed diagnostic binaries/trial IR with no running reader were retired, reclaiming3911680 allocated bytes; diagnostic-cleanup-20261103.json records the paths and sizes. All matching runtime inputs and current passing records remain. Full composition must now retry with the qualified generic linker before publication, parity, restoration and standard measure --resume. The same agent repaired and will measure; runtime numbers remain pending.

The qualified complete retry is active from the same runtime-components.json after a fresh20GB-available check; only its linker reference changes to the tested immutable build. The completed Source and full catalog are reused unchanged. Exact before/after recipe, owner and start memory: runtime-components/scalar-repair-retry.json and retry-owner.json. The old terminal command/status/log are archived under compile-previous-000; they are not the new attempt verdict. Full publication/restoration and six-number measurement remain pending. MEASURE runs the one command.

The existing host negative is strengthened to retain the same opaque type spelling while giving its provider a distinct declaration node. It refuses; the positive still executes and logs the actual scalar normalization. This distinguishes retained identity from name matching. The focused host check passes in19.337982 seconds; its raw refusal is opaque-abi/host/opaque-refusal.log. The production code and positive KVM fixture are unchanged from the completed KVM pass. The earlier host receipt is preserved at host-previous-006/host-status.json.

Cleanup accounting correction: the initial3911680-byte total followed two internal fixture symlinks and counted their target blocks twice. Excluding those references gives3903488 allocated regular-file bytes retired from node /var/tmp scratch. Workspace PVC reclamation this turn is0bytes; the preserved small diagnostic sources were copied there. The original receipt remains, and diagnostic-cleanup-20261103-correction.json records the excluded paths and corrected sum. Current config/script-named inputs remain retained.

## Reuse LLVM's incremental module linker, 2026-11-03

The retained complete retry remains active after the1800.002944-second follow-up, without a new pipeline-bug receipt. Its repeated composition work is investigated without changing the input set or interrupting it for duration. A finite copy_process/kernel_clone control passes in2.296777 seconds. A32-unit O0/O2 comparison emits identical bitcode and call graphs, but reversing order reverses the wall-time advantage while user CPU stays near2.4 seconds. Compiler optimization flags remain unchanged.

Phase timing over128 actual members identifies unit preparation and LLVM linking, rather than Source-type checking, as the substantial costs. The static LLVM linkModules convenience method constructs a Linker/IRMover on every input; IRMover's constructor traverses destination types and metadata. Sources: [LLVM18 LinkModules.cpp](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-18.1.3/llvm/lib/Linker/LinkModules.cpp) and [IRMover.cpp](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-18.1.3/llvm/lib/Linker/IRMover.cpp).

The existing assembler now keeps one standard LLVM Linker for a multi-unit composition, constructed lazily at its first join. Every unit still passes the same preparation, ABI/Source-type, shared-state and LLVM verification checks in the same order, followed by linkInModule with default flags. Membership, holder boundaries, compiler flags, Native decisions and measurement semantics remain unchanged. LLVM owns the retained maps; no project code cache or parallel compiler is added.

Before/after tools use the same preprocessed translation units at O0. Initial link-phase wall time changes from44.318957 to0.511763 seconds; total initial times include different preparation/cache costs and are not an isolated speedup claim. Reverse-order whole-control times are34.946865 seconds before and12.424025 after. User CPU is27.808463 versus7.198905 seconds; peak child RSS is486028 versus486556 KiB. The bitcode and call graph are byte-identical, including the reverse run. The exact production artifact also passes and emits identical bitcode/calls. This is a finite compiler diagnostic, not full-runtime performance or coverage.

The existing function-units host check passes in7.753773 seconds. The existing Native1 private-callee KVM check passes in44.91 seconds (outer receipt48.153082), including actual export and native/linked execution equality. No test node is added. Exact snapshots, commands, phase logs, resources and equality are under results/link-nums-runtime-repair/runtime-components/large-type-control/. The same agent repaired the mechanism and will measure after the full runtime marker, publication/parity and restoration pass; no complete runtime or six-number result is claimed here.

The qualified repair is applied to the complete composition. The earlier active attempt is intentionally replaced after5588.691137 seconds, with returncode-15; it had no new pipeline failure and is not relabeled a compiler/verifier refusal or timeout. Its diagnostics and exact stopped parent/children remain in before-incremental/ and incremental-replacement.json. The old terminal receipt is compile-previous-001/compile-status.json. The new attempt changes only the qualified assembler reference, reusing the same Native1 image, full Source products, full catalog and default scheduling. It starts after16GB available. Exact recipe/owner: incremental-retry.json and incremental-retry-owner.json.

Completed diagnostic builds and the superseded attempt scratch are retired after confirming no running reader. Node scratch reclamation is114249728 allocated regular-file bytes; Workspace PVC reclamation is0bytes. Frozen preprocessed source variants are retained losslessly in large-type-control/compiler-source-snapshots.tar.gz (3794535 bytes), with small call graphs, analysis and receipts. Accounting uses lstat on regular files only. The current full attempt scratch and every current input remain. Full runtime publication/parity/restoration and standard same-agent measurement are still pending.

## Retain earlier inlining evidence, 2026-11-03

The incremental full composition finishes with an actual packaging failure, exit1 after1877.277445seconds. Both component3 and4 report missing member body __alloc_pages_cpuset_fallback; their composition logs show the existing pointer-result inliner removed it. This is not a guest timeout or verifier refusal. Unique per-component logs, pipeline-bug records and the terminal command/status are retained under runtime-components/failed-package-20261103/.

The generic pointer-result pass now records actual callee-to-caller edges when standard LLVM inlining removes a private definition. The existing packager follows those edges only to bodies retained in its object. Missing members with no retained caller proof still refuse, and entry definitions cannot be substituted by this receipt. No body is selected or excluded, no native cause is introduced, and no runtime check, entry padding, tier or measurement rule changes.

The prior immutable compiler reproduces the erased-body/missing-receipt defect in the existing function-units host case. The repaired case passes compiled host execution and real packaging; removing the receipt reproduces the packaging refusal. Its opaque-declaration identity negative remains. The existing Native1 in-place private-callee KVM case also passes real export and native/linked execution equality in30.57seconds. It uses the same fixture with a stack-derived pointer result. No host or KVM test node is added. Exact commands, statuses and qualified compiler/packager paths are under runtime-components/inline-members/.

Full runtime composition will retry from the same completed Source/catalog and matching Native1 input set using both qualified tools. RT_COMPONENT_COMPLETE, complete workload parity and publication/restoration receipts remain required before standard measure --resume. The same agent repaired and will measure under the maintainer exception; canonical Native49/AOT51 is separate, and LIVE owns AOT replacement.

The first receipt-repair retry terminates at driver launch, exit1 after291.043500seconds: the old recipe's da16465... driver binary is absent from /var/tmp. There is no Source/backend/verifier verdict. Exact command, terminal status and per-component FileNotFoundError receipts are retained in runtime-components/missing-driver-20261103/.

The focused KVM rebuilt and used the current immutable c68d3018... driver (created17:47:34UTC during that passing test). Its binary and the qualified linker/packager are now retained under the existing /workspaces/nums-inputs/build/runtime-tools input subtree, preventing the reusable recipe from naming disposable cache files. durable-runtime-tools.json records source and destination paths. No compiler flags or pipeline implementation changes. A fresh complete retry starts after24GB available; durable-tools-retry.json records owner and unchanged matching Native1/Source/catalog. Full runtime and standard same-agent measurement remain pending.

## Keep selected private members across load-entry DCE, 2026-11-03

The actual full component3 gets past the earlier __alloc_pages_cpuset_fallback receipt failure, then packaging refuses missing member __var_waitqueue. Its post-composition call graph has no incoming direct call to that selected private definition; its retained lowered body is noinline, and the load-entry driver's existing GlobalDCE removes the uncalled local body. The component still declares it as a member. Raw input graph, logs, stage failure and terminal status are retained under runtime-components/failed-member-retention-20261103/. The remaining component4 worker was deliberately retired only after the generic repair passed both focused checks; member-retention-replacement.json records its exact command and signal scope. The parent terminates with its original component3 failure, exit1 after2119.778699seconds. No compiler verdict is assigned to the interrupted component4.

The shared component linker now retains existing selected definitions through LLVM's standard llvm.compiler.used list after actual pointer-result inlining. It does not change local/global call contracts, create standalone copies of already inlined functions, or select any additional member. Existing caller receipts still account for erased inlined bodies; missing definitions without such proof continue to refuse. There is no runtime check, new native cause, padding, admission rule or metric change.

The strengthened existing host fixture adds an uncalled private pointer body and reproduces its loss with the prior immutable compiler. The repair passes real GlobalDCE, compiled execution and packaging. Removing retention reproduces missing-member refusal; removing the inlining receipt still refuses separately. The existing opaque-identity negative also remains. Focused host passes29.204786seconds; existing real Native1 KVM export/native-versus-linked execution passes24.43seconds (outer24.793915seconds). No new test node is added. Exact commands/status and immutable tool references are in runtime-components/member-retention/.

The same matching Native1/Source/catalog will retry with the qualified retained tools. Complete RT_COMPONENT_COMPLETE, parity, publication and restoration remain pending before standard measure --resume. The same agent repaired and will measure; canonical Native49/AOT51 remains separate and LIVE owns AOT replacement.


## Cross-unit inlined debug scopes, 2026-11-03

Question: can packaging promote every selected private member while retaining debug scopes from another compile unit that was inlined earlier?

The retained Native1 full composition gets past selected-member retention and fails in component3 packaging: `DICompileUnit not listed in llvm.dbg.cu`, exit1 after1638.847100seconds. Its original component4 successor was stopped after the component3 failure; no backend verdict is assigned to that interrupted successor. Both workers have ended. The parent receipt, package diagnostic and small reproducer are retained in `results/link-runtime-takeover-20261103/debug-cu/`. The large load-entry bitcode had already been removed by the existing scratch cleanup; it is not claimed as retained.

The same error reproduces with two real Clang18 BPF compile units: an always-inline callee from one source is inlined into a selected private noinline member from the other. The old packager's generic `RemapFunction` clones a distinct compile unit reached by the inlined location without registering that clone. Packaging now reuses the shared `rebaseDebugSubprogram` scope mapper, retaining original compile units, source types and source-owner metadata. No metadata is stripped, no member is excluded and no runtime checks or admission rules change.

| Check | Result | Evidence |
| --- | --- | --- |
| Prior immutable packager, cross-file input | Reproduces LLVM verification failure, exit2 | `debug-cu/cross-before.log`, `cross-before.rc` |
| Existing focused host case, extended with cross-file inlining | Passes packaging and LLVM verification; both source files and inlined location remain | `debug-cu/host-status.json` |
| Existing Native1 private-callee KVM case, extended retained input | Passes real export and native/compiled execution equality | `debug-cu/kvm-status.json`, `debug-cu/kvm/` |

The KVM setup uses the matching `/workspaces/nums-inputs/build/runtime-native/native.bzImage`, production Native-ABI backend and existing image exporter. Its retained private helper includes a real earlier inline from a separate compile unit. The initial host assertion expected basenames while Clang emitted absolute source paths; that failed assertion is retained under `host-previous-000/` and corrected without changing the compiler repair. Lock-wait time is included in the outer CSV timings; pytest execution timings remain in the raw logs. No test node is added.

Conclusion: the generic packaging defect is repaired and qualified. The qualified packager is retained under the existing runtime-tools input tree, and only that tool path changes in the existing full-composition recipe. Complete runtime publication, workload parity and restoration remain pending. LINK now solely owns runtime repair; MEASURE owns the numbers after it passes, and LIVE owns AOT live replacement. Earlier same-agent measurement language above records the superseded assignment.


## Retain completed component results across interruption, 2026-11-03

Question: can an interrupted complete runtime composition continue without losing its completed compiler results?

The full retry clears the cross-unit debug failure, packages the large retained holders and emits their real BPF objects. The worker and node scratch then disappear with the session; no terminal composition receipt exists. The surviving objects and stage logs do not establish a completed runtime transaction. The operator later confirms that the20:50UTC Workspace eviction followed container-local storage reaching about140GB; it killed the jobs and emptied `/var/tmp`. The interrupted command still has no terminal return code, and supplies no compiler/verifier refusal. Earlier command/log data remain in `results/link-runtime-takeover-20261103/composition-interrupted-000/`; the owner/input records and interruption extract are under `resume/`.

The existing `runtime.link.image_source` compiler now atomically saves each component's returned entry records and actual backend exception after its output objects have been retained. Explicit `resume=True` reuses those records only for continuation of the same unchanged inputs and compiler recipe. An absent referenced object sends that component through the compiler again. Interrupted components have no completion receipt. Fresh compilation removes any older receipt first. This extends the existing compiler module; it adds no producer, pipeline, JIT cache, runtime checks or tier rule. Legacy objects without these receipts rebuild once. A later worker loss also leaves no terminal receipt; its cause is not inferred. Completed atomic receipts survive in the workspace and the explicit retry reuses them. That interruption and the unchanged retry inputs are retained under `resume/interrupted-retry-20261103T2242/`. The restarted invocation begins after18GB available. The operator now limits each workstream to15GB of container-local scratch, removed when its job ends; other workstreams' scratch is never removed.

| Check | Result | Evidence |
| --- | --- | --- |
| Existing host component packaging case | Passes completed-result reuse, real recompilation after object removal, and original packaging/LLVM verification checks | `resume/host-status.json`, `resume/host.log` |
| Existing matching Native1 private-callee KVM case | Passes reuse without recompilation, real kernel export and native/compiled execution equality | `resume/kvm-status.json`, `resume/kvm/` |
| Complete retained runtime retry | Active on the same Native1/Source/catalog/tools; new completion receipts are retained | `resume/retry-inputs.json`, `composition-owner.json` |

The host and guest checks waited on the shared test lock held by the RUNG3 KVM run. Their outer CSV timings include that wait; actual pytest timings remain in their logs. No test node is added. The restarted full composition begins after12GB available, using the existing workspace build directory and retained unit cache. There is no competing runtime writer. No Source extraction, compiler flags, native image or frozen tool identity changes.

Conclusion: completed compiler results now survive a same-run interruption, and the existing host and real KVM controls pass. Complete RT_COMPONENT_COMPLETE, workload parity and entry publication/restoration are still required. MEASURE owns the numbers after the runtime path passes; LIVE continues to own AOT live replacement.


## Recheck available memory for each actual component compile, 2026-11-04

Question: does a long complete runtime batch apply the maintainer's12GB available-memory prerequisite to every newly started heavy component compilation?

The resumed matching Native1 batch retains completed compiler results, then its component22 linker dies with actual SIGKILL, returncode-9. The cgroup reports OOM kills; kernel-log access is denied, so those counters alone do not identify the killed process's OOM cause. The batch's terminal receipt is exit1 after21582.934396seconds. Its already-running component23 successor is deliberately retired by exact PID, parent and command, after the original error is retained. No compiler/JIT refusal or native exception is inferred from either signal. The original error, command, memory observations, successor signal and terminal status are retained under `results/link-runtime-takeover-20261103/resource-20261104T0442/`. The batch and successor end; its own scratch is absent afterward. Completed atomic component results remain reusable.

The batch had checked memory only at its initial launch. The existing shared memory helper now accepts an explicit minimum for host compiler jobs, preserving its existing guest-RAM interpretation. The runtime component compiler calls it with12GB before every actual component compile. Same-run completed results reuse without that wait because they launch no compiler. This is the maintainer's existing resource prerequisite, not a function-admission decision or a new compiler pipeline. No kernel or ordinary call path changes.

| Check | Result | Evidence |
| --- | --- | --- |
| Existing memory-launcher host case | Passes explicit host minimum and existing guest-memory cases | `resource-20261104T0442/host-status.json` |
| Existing component packaging host case | Waits through simulated11GB to12GB on the actual component path; completed result reuse starts no compiler or wait; missing objects still rebuild | same host receipt and log |
| Existing matching Native1 private-callee KVM case | Passes compile/resume, real export and native/compiled execution equality | `resource-20261104T0442/kvm-status.json`, `kvm/` |

The first focused host pass precedes strengthening the component-path assertion and is retained under `host-previous-000/`. The strengthened host check and real KVM check pass; no test node is added. The KVM command starts after23GB available on the same Native1 image, production backend and retained exporter. The new minimum is an availability sample at compilation start, not a reservation: concurrent later allocations can still exhaust memory. It does not establish complete runtime publication, parity or restoration.

Conclusion: every actual component compilation now rechecks the existing12GB prerequisite, and completed work remains resumable after a signal. The matching complete runtime retry still needs RT_COMPONENT_COMPLETE, workload equality and every entry's restoration. MEASURE owns the numbers after those execution requirements pass; LIVE owns AOT live replacement.

The same-input retry completes the previously killed component22 and interrupted successor23, retaining their atomic results. A later component24 linker then receives SIGKILL during retained-unit composition; its parent ends with exit1 after8333.948233seconds. The existing memory check also logs waiting at5GB and6GB before another component starts. The current cgroup OOM-kill counter rises from4 to6 across the attempt, without a per-victim kernel record; exact attribution remains unavailable. Its already-started component25 successor is retired by exact PID, parent and command after the original failure is saved. Both processes have ended and the run's own scratch is absent. Raw command, original failure, signal scope, terminal receipt and cleanup are under `resource-20261104T072455/`.

| Follow-up on the unchanged Native1 inputs | Result | Evidence |
| --- | --- | --- |
| Complete runtime retry with the qualified memory prerequisite | Fails with linker SIGKILL before a complete plan; no runtime guest or publication result | `resource-20261104T072455/composition-status.json`, `compose.pipeline-bug.json` |
| Successor retirement and own scratch cleanup | Finished; original failure remains the batch's terminal error | `resource-20261104T072455/successor-retirement.json`, `cleanup.json` |

This repeat makes the limit concrete: a start-time availability sample does not protect an existing compiler from later shared-node pressure. The linker already streams selected units and reuses LLVM's linker state. No additional compiler transformation is justified by the signal alone. Completed results remain retained for the same-input continuation; complete KVM publication, parity and restoration remain pending.


## Retained-unit memory diagnostic, 2026-11-04

Question: do unused declarations or allocator-retained free pages explain the repeated retained-unit linker SIGKILLs?

Setup: the unchanged matching Native1 UNITS products and existing finite compiler control, with current linker sources built at the existing host toolchain's O0 setting. This is a host compiler diagnostic; it executes no kernel and establishes no runtime publication or coverage result. The examined HPET and task-cloning units retain substantial source-type metadata. The normal linker continues to stream selected units and reuse LLVM linker state. Raw commands, compiler artifact paths, inputs, original launch/build errors, allocator-only patch and terminal results are under `results/link-runtime-takeover-20261103/memory-reader/`.

| Diagnostic | Result | Evidence |
| --- | --- | --- |
| LLVM dead-prototype removal on retained HPET and task products | Both products retain their original bitcode byte size; this does not explain the pressure | `hpet-strip-status.json`, `task-strip-status.json`, before/after LLVM bitcode analyses |
| Current linker on the existing finite actual-unit control | Completes; peak child RSS485444KiB | `allocation-before-status.json`, `allocation-before-resource.json` |
| Same linker returning unused allocator pages between joins | Completes; peak child RSS485312KiB, with byte-identical bitcode and call graph | `allocation-trim-status.json`, `allocation-trim-resource.json`, `allocation-comparison.json` |

Limits: these are finite host resource observations. Shared storage/cache conditions differ, so wall-time differences are not an isolated performance result. Neither a physical bitcode block summary nor global cgroup counters identify the killed process's exact OOM cause. The allocator sample does not establish a whole-rung memory bound.

Conclusion: the allocator candidate has no useful demonstrated RSS effect and is removed. No declaration cleanup, metadata stripping, member exclusion, ODR type uniquing or compiler setting change is retained. All diagnostic processes ended and only their own rebuildable scratch was removed, as recorded in `cleanup.json`. The existing complete runtime check is queued under the repository's existing Makefile test lock with the unchanged native image, Source/catalog, compiler tools and same-run results; publication, parity and restoration remain pending.


The November4 afternoon follow-up asks whether LLVM's existing dead-debug cleanup offers a safe, useful route before rebuilding the retired large composition inputs. It uses the still-retained actual matching Native1 Source syscall unit at `/workspaces/nums-inputs/build/runtime-finite-closure/syscall-compiled/0/lowered.bc`; this is a finite host compiler diagnostic, not a kernel execution. A verify-only LLVM18 control is compared with `strip-dead-debug-info,verify`, using the same input and ordinary LLVM tool. Commands, terminal receipts, byte comparison and compressed textual diff are retained under `results/link-runtime-debug-memory-20261104/`.

| Follow-up check | Result | Evidence under that raw directory |
|---|---|---|
| Verify-only control | Completes; bitcode350144bytes | `control-command.json`, `control-status.json` |
| Existing LLVM dead-debug cleanup | Completes; bitcode348808bytes | `command.json`, `status.json` |
| Comparison | Small artifact reduction; outputs differ | `comparison.json`, `module.diff.gz` |

This observes bitcode size, not peak linker memory, and this finite unit is not the previously killed large component. It does not establish a useful memory improvement or preserved complete verifier/source-ownership metadata after applying that pass. No compiler pass, recipe, declaration removal or metadata stripping is landed. The actual large retained compiler products were intentionally retired for rung4 disk recovery; reconstructing the complete comparison remains subject to the explicit complete-run hold. Corrected rung3/rung4 terminal A receipts or a maintainer second-machine instruction are still absent, and Workspace free space is16GiB at this follow-up. The separate40GiB shared-headroom condition also remains active. The diagnostic is finished; the complete runtime is not.


## Transfer a complete selected module without cloning, 2026-11-04

Question: can the existing component linker reduce peak allocation while retaining every selected body, source type and debug scope?

Setup: the unchanged matching Native1 UNITS products, the existing finite retained-unit closure control and the shared LLVM18 host build at O0. Both diagnostic tools consume the same unit manifest and member selection. The original command and resource observations are retained under `results/link-runtime-takeover-20261103/context-reader/`. The source selection and diagnostic compiler binaries are retained under the existing `/workspaces/nums-inputs/build/` root; rebuilding the intentionally retired unit products is now necessary before repeating that comparison.

The existing linker now moves the source module into the remaining component pipeline when every source definition is selected. A partial selection keeps the existing `CloneModule` extraction. Neither path excludes another body, merges Source identities, strips debug contracts or changes a kernel call path. The existing unit case now also executes a partial-selection control and checks that its unrelated definition is absent; no test node is added.

| Check | Result | Evidence under `context-reader/` |
| --- | --- | --- |
| Original linker on retained-unit control | Completes; peak child RSS485444KiB | `baseline-status.json`, `baseline-resource.json` |
| Move the complete selected module | Completes; peak child RSS313748KiB | `move-status.json`, `move-resource.json` |
| Serialize and reread the destination between joins, rejected alternative | RSS455052KiB but user CPU215.162922s versus baseline7.957573s; removed | `candidate-resource.json`, `context-roundtrip.patch` |
| Original versus moved compiler product | Call graph identical; LLVM IR and printed metadata identical except the input-file comment; `llvm-diff` succeeds; emitted complete BPF ELF identical | `move-comparison.json`, `module-diff.log`, `emitted-comparison.json` |
| Existing host component/unit case | Passes original controls and the partial-selection regression | `host-status.json`, `host.log` |
| Existing matching Native1 private-callee KVM case | Real kernel export and native/JIT output equality pass | `kvm-status.json`, `kvm/` |
| Host case on the actual KVM-produced tool | Passes again on that retained binary | `host-qualified-status.json`, `qualified-artifact.json` |

The earlier diagnostic pair is retained separately from the later KVM tool: shared dependencies changed during the wait, so the actual KVM-produced linker is preserved and its host case is qualified explicitly. This is functional qualification, not a memory comparison between those different dependency snapshots. The raw artifact records name the actual binaries and production backend.

Limits: RSS is one finite host observation, not a whole-rung bound or proof that the earlier SIGKILLs are resolved. Shared I/O/cache conditions make the recorded wall times unsuitable for an isolated speed claim. Bitcode encodings differ even though the IR, printed source metadata and emitted ELF agree. The complete Native1 runtime remains held until corrected rung3 and rung4 have terminal A receipts, or the maintainer supplies a second machine. Its compiler recipe has not silently switched to this candidate.

Conclusion: the existing linker avoids a redundant module copy for complete selections, retains partial extraction, and passes focused host and real KVM checks. Complete runtime publication, parity and restoration still require their own complete run; MEASURE owns the numbers afterward.


## Finite retained-body transaction and disk recovery, 2026-11-04

Question: do actual retained compiled bodies load and publish in the matching native kernel independently of the interrupted complete composition?

Setup: the retained Native1 `native.bzImage`, the inherited production image loader and backend, and complete finite components from the same Source/UNITS inputs. The plan combines the real bound `__x64_sys_accept` component with the retained private `__UNIQUE_ID_force_disable_hpet_msi_408` component. All of each selected component's members are retained; the private load does not invent a separate text binding. The existing `tools.eval image-workloads` command boots native and linked arms with KVM, four CPUs and2048MiB RAM. It uses the production cgroup kernel-rule transaction and compares BusyBox, virtio block, console and an actual accept syscall error path. Raw input/configuration, verifier logs, transaction receipts and comparisons are under `results/link-runtime-takeover-20261103/resident-control/`.

| Check | Result | Evidence |
| --- | --- | --- |
| Retained compiled-body loads | Verified loads succeed in the matching booted kernel | `kvm/linked/tiers.json.gz`, `owner.stdout.gz` |
| Native syscall entry publication | Production `kernel_rule` publication succeeds | same per-entry receipt |
| Transaction teardown | Synchronous detach succeeds; bound entry receipt records restored | same receipt and `owner.rc.gz` |
| Native versus linked workloads and captured console bytes | Match | `kvm/comparison.csv`, both raw arms |
| Complete finite command | Exit0 | `kvm-status.json` |

LINK initially applied TEST's Makefile lock too broadly to these finite workstream checks. The unstarted, childless waiters were stopped and retired by exact PID/parent/command; their return-15 receipts are not compiler or KVM failures. The same existing commands then ran sequentially with the memory preflight, without disturbing rung4's active A preparation. `queue-retirement.json` and `kvm-previous-000/` preserve the original wait. The finite transaction and the component/JIT qualification both finished successfully before the maintainer's disk-recovery interrupt; neither needed requeuing.

Limits: this is a finite runtime transaction, not complete Native1 acceptance or a coverage result. The restored field records successful synchronous detach, not an independent byte-for-byte text audit. A private load without a binding is reported as such. No AOT live-replacement result or full runtime number is inferred; LIVE and MEASURE retain their separate ownership.

The operator then required freeing at least25GB for rung4, accepting a later rebuild. LINK removed only its inherited `/workspaces/nums-inputs/build/runtime-compiled`, `runtime-components` and `runtime-catalog` outputs. The finite private object was first copied into `runtime-component-control/retained/`, and its export manifest now points there. The finite manifest files and symlinks remain valid, independently of the removed complete-runtime directories.

| Disk-recovery check | Result | Evidence under `disk-recovery-20261104/` |
| --- | --- | --- |
| Exact requested output trees removed | Complete; deletion exit0 | `cleanup.json` |
| Available volume space across cleanup |13213290496 to49239986176 bytes; net gain36026695680 bytes | same receipt |
| Finite inputs and rebuild recipe | Retained independently of deleted trees | `before.json`, `rebuild.md`, `rebuild-commands.json` |

Rebuild instructions and original recipes are also retained durably in `/workspaces/nums-inputs/build/runtime-component-control/rebuild/`. After the complete-runtime hold lifts, rerun the recorded Source/UNITS and catalog source-link/discover stages through the existing modules, then the recorded `runtime.link.image_source` command. Rebuild disposable tools when needed. Historical passed stage receipts must not be treated as reusable outputs after this intentional deletion. The native kernel, frozen tools and finite bundle remain retained; no other workstream's scratch was removed.

Conclusion: the checked matching runtime transaction reaches verification, publication, workload equality and successful detach. The disk intervention recovered more than the requested space before further finite work. Complete runtime products must be rebuilt later; complete runtime acceptance and measurement remain pending.

## Optional feature input on the finite runtime path, 2026-11-04

Question: can fresh-image Source preparation reach the real compiler and kernel when the matching native capture has no optional machine-feature sidecar?

Setup: complete Native compositions, whole-image links and guests above8GiB remain held for corrected rung3/rung4 A receipts or maintainer second-machine instruction. This check reuses the retained Native1 `runtime-native/{linked-ir.bc,native.vmlinux,native.bzImage}` under `/workspaces/nums-inputs/build`, the frozen Source compiler `/workspaces/asm-inputs/build/rung2-compiler-global-types`, and the existing UNITS lazy extraction interface. Only selected original descriptor/state bodies are extracted before native-pointer preparation; no complete Source compilation or catalog is regenerated. Exact commands, configurations and terminal receipts are under `results/link-runtime-finite-state-20261104/`. Durable finite inputs are under `/workspaces/nums-inputs/build/runtime-finite-state/`. KVM uses the same Native1 image as the native oracle and replacement guest, with2048MiB, actual virtio block/console devices and the original BusyBox/accept-error workloads plus a `prctl` dumpable-state check. This is a finite capsule, not a complete compiler-derived holder closure.

The shared fresh-image environment resolved `feature-bits.tsv` beside the native ELF and exported that path unconditionally. This capture has no such file, so the existing assembly pass aborted with `LLVM ERROR: cannot read machine features` before backend emission, including bodies that needed no alternative selection. The existing environment now clears inherited feature input and exports the matching sidecar only when present. The assembler still diagnoses a missing capture when a real alternative needs it. No feature values are invented, no function is filtered, and the historical canonical environment remains intact. The existing host case checks present and absent sidecars plus inherited foreign paths; no host test node is added.

| Check | Result | Evidence |
|---|---|---|
| Fresh present/absent feature input and historical environment | Pass,5.3823s | `host-status.json`, `host.log` |
| Original descriptor Source preparation | Assembly pipeline abort, despite outer CLI exit0 | `feature-input-failure.json`, `compile-previous-000/` |
| Same descriptor Source after the optional-input repair | Compiled,4.9925s | `compile-previous-001/`, durable `compiled-missing-private-callee/compilation.json` |
| Actual `set_dumpable` Source emission and retained composition | Pass,3.0609s and1.3968s | `leaf-compile-status.json`, `leaf-compose-status.json` |
| Real Native1 verifier-first state-body load | Verified store rejected; trusted load/JIT succeeds; publication fails-95 | `leaf-kvm/linked/{owner.stderr,tiers.json}.gz`, `leaf-kvm-status.json` |
| Existing build-only trusted Source KVM compatibility check | Pass,15.4328s | `build-only-kvm-status.json`, `build-only-kvm/` |

The descriptor capsule stops before verification: libbpf cannot find the program object's extern section for `filp_flush` (`-2`). Native1 itself contains that function's text and BTF; this is not a missing-kernel-symbol finding. The finite capsule omitted its Source provider. Passing a native-symbol list did not supply that Source closure; that candidate adapter/API and its test hunks were removed. COMPILER-facing handoff: preserve and compose actual Source callees, rather than inventing a native boundary for this omitted provider. The complete retained composition remains held and deleted outputs still require rebuilding later.

The state-body capsule reaches the actual verifier: `pointer store: destination is not writable`, then the ordinary trusted retry loads/JITs successfully. VERIFIER-facing evidence is the exact rejection in `leaf-kvm/linked/tiers.json.gz`; this hand-constructed finite catalog supplies no independent write-authority proof, so no verifier rule is relaxed or regression inferred. The resulting publication failure is real. A speculative loader change retaining native attach context did not repair it and was removed. Its initial current-header rule call returns `EFAULT` against Native1's older scoped-function wire form; a private diagnostic snapshot restoring that form returns the original-95. The direct entry-link diagnostic returns-2. Native1 disassembly of `set_dumpable` starts with its ordinary compare, without a reserved patch instruction; the retained kernel's rule publisher also requires a patch location. These results support the remaining patch-location blocker, not the discarded attach-context hypothesis. Diagnostic snapshots and commands remain under `native1-wire/` in the finite input directory and `leaf-{bound,entry,native1-wire}-kvm/` in raw results. A separate legacy module-fixture attempt fails before Source loading because that prepared module supplies no loaded module BTF; it provides no loader regression result. An old-producer/newer-unit-test diagnostic also fails an unrelated scalar-promotion control; its temporary API/test changes were removed.

Limits and conclusion: the optional feature-input bug is fixed and qualified by host cases, actual Source emission and real finite KVM loading. The new state writer does not publish, so its linked workload equality and restoration are unexecuted. The earlier successful retained `__x64_sys_accept` transaction remains valid with its own scope. No complete rung runtime acceptance, AOT live replacement, new native-entry mechanism or measurement is claimed. LIVE owns AOT live replacement, MEASURE owns numbers, and the complete-run hold is unchanged.

## Historical input retirement for shared headroom, 2026-11-04

Question: can LINK release completed historical inputs for the maintainer's volume-headroom request while retaining a reproducible route to the old source snapshots and fixtures?

Setup: `/workspaces/link-inputs` is the historical LINK root; `/workspaces/autobind-inputs` is its symlink alias, not another allocation. The maintainer identified it as unreferenced. The owned cleanup also found no open file, mapped-file or working-directory reference before archiving and immediately before deletion. A complete gzip tar archive retains the original source snapshot, tool binaries, fixtures, configurations and symlinks without following other workstreams' roots. Current Native1 runtime inputs and finite checks under `/workspaces/nums-inputs/build/runtime-native` and `runtime-finite-state` are retained. Archive and integrity commands finish successfully before expanded entries are removed in the recorded largest-first order. Raw receipts and the deletion journal are under `results/link-input-retirement-20261104/`; the committed path/byte extract is `retired-inputs-20261104.csv`.

| Check or storage observation | Result |
|---|---|
| Complete historical archive | Pass,945.9331s; `/workspaces/nums-inputs/build/retired-link-inputs-20261104.tar.gz` |
| gzip integrity validation | Pass,49.4849s |
| Largest-first expanded-input retirement | Pass,32.0007s |
| Expanded root allocation before / after | 5,275,418,624 / 8,192 bytes |
| Retained archive allocation | 1,402,146,816 bytes |
| Net owned allocation reduction, including retained archive | 3,873,263,616 bytes, about3.87GB |
| Volume available before archive / after retirement | 26,313,183,232 / 31,082,868,736 bytes |

Limits: shared-volume writers continued during this window, so the observed free-space change is not attributed solely to LINK. The post-retirement sample is about31.1GB free, below the maintainer's40+GiB condition for starting another heavy stage. This cleanup supplies no runtime compiler, verifier, publication or measurement result. No foreign input root or scratch is removed. Maintainer SIGSTOP throttling is an infrastructure pause, not a compiler/verifier failure; this operation introduces no failure receipt for another workstream's pause.

Conclusion: the expanded historical root is retired, the full archive is retained, and the alias still resolves to the root containing `RETIRED.md`. Restore only the dependencies needed by a later historical check with the existing tar utility, for example `tar -xzf /workspaces/nums-inputs/build/retired-link-inputs-20261104.tar.gz -C /workspaces link-inputs/symbol-reader-native`. Full restore and the original rebuild-command locations are documented in `/workspaces/nums-inputs/build/runtime-component-control/rebuild/retired-link-inputs.md`. An old passed-stage receipt does not establish that a retired expanded output exists. Complete Native compositions, whole-image links and guests above8GiB remain held pending the previously required corrected rung3/rung4 A receipts or maintainer second-machine instruction; the shared headroom restriction also remains in force.

## Finite state-writing syscall publication, 2026-11-04

Question: can an original state-writing Source body pass the runtime verifier-first transaction on matching Native1, change real kernel state with native-equivalent results, and detach successfully through its actual syscall binding?

Setup: the retained matching inputs are `/workspaces/nums-inputs/build/runtime-native/{linked-ir.bc,native.vmlinux,native.bzImage}`. Both native and linked guests identify Linux7.1.8+, Ubuntu Clang/LLD18.1.3, build#1 SMP PREEMPT November3 08:12:48 UTC. UNITS lazily extracts the original `__x64_sys_umask` body; the same frozen Source compiler at `/workspaces/asm-inputs/build/rung2-compiler-global-types` and its shared unit/cache implementation emit it. The existing runtime component compiler consumes that retained compilation manifest through the previously qualified522c6525 component linker, existing driver/packager and actual backend. Compiler discovery on this Source input and matching native ELF supplies the bound syscall component. Its selected finite row is retained verbatim; discovery also identifies sibling/inlined holders outside this finite check. This is an explicit finite configuration, not a filtered complete runtime cohort or a source update covering every inline copy.

The earlier standalone `set_dumpable` capsule lacks a native patch location. Actual syscall roots have a different existing route: the kernel rule supplies their syscall-table slot. The state-writing syscall therefore needs neither added entry padding nor the discarded loader attach-context change. No kernel, compiler rule, binding mechanism or ordinary Linux call path changes here. The verifier's native-sequence refusal remains an actual refusal; the normal trusted retry owns the execution result.

The reusable check extends the existing `runtime/measure/low_level_workload.c` with `file-mask`. It checks the returned previous mask, high argument bits being discarded, a newly created file having mode0640 under mask0027, file cleanup and restoration of the original caller mask. The existing runner compares stable result columns while retaining its elapsed column; no performance or coverage result is inferred. A preliminary standalone userspace diagnostic passes first, then the final shared probe is built, run on the host and qualified in the real guest. No test node is added. Guests use2048MiB and the retained native profile/virtio devices; BusyBox, accept-error and virtio/console checks remain alongside the state workload.

| Check | Result | Evidence under `results/link-runtime-closure-20261104/` |
|---|---|---|
| Selected original syscall UNITS extraction | Pass,13.6872s | `syscall-extract-status.json` |
| Actual Source emission | Compiled,21.9288s | `syscall-source-status.json`, `source-compilation.json` |
| Actual compiler discovery and retained-unit composition | Pass,25.6467s and5.8684s | `syscall-{discover,compose}-status.json`, `finite-component.json` |
| Preliminary Source syscall KVM transaction | Pass,44.4953s | `syscall-kvm-status.json`, `syscall-kvm/` |
| Shared `file-mask` build and host execution | Pass | `workload-{build,host}-status.json` |
| Existing comparison-protocol host unit | Pass,3.1041s outer invocation | `workload-protocol-host-status.json`, `workload-protocol-host.log` |
| Final shared-probe Native1 KVM comparison | Pass,14.9913s | `shared-probe-kvm-status.json`, `shared-probe-kvm/comparison.csv` |
| Verifier-first tier result | Normal verifier refuses native bytes; trusted Source load/JIT succeeds | `shared-probe-kvm/linked/tiers.json.gz` |
| Syscall publication and synchronous detach | Both succeed; receipt reports published/restored with zero errors | `state-transaction-extract.json` |
| Mask transitions and file creation mode versus native | Agree, with no native fallback for this callable | `shared-probe-kvm/{native,linked}/umask_state.stdout.gz` |

The exact normal-verifier refusal is `native sequence requires the privileged trusted kernel tier; x86 bytes are not verified`. This is trusted execution, not verified admission. Its load log still says there is no resident native target at load time, while the actual later syscall publication succeeds. That log sentence alone is not evidence of a live-publication blocker; the discarded attach-context hypothesis remains discarded.

Before choosing this finite state check, the missing descriptor provider and direct-call closure were extracted using the existing UNITS option. The descriptor closure reaches a broad graph including memory, scheduling and filesystem code. It was not submitted as another large Source/composition run under the hold. Those successful extraction receipts are input diagnostics, not emission, admission or execution. No omitted Source provider is relabelled native. Initial memory preflight deferred the syscall extractor when9GiB was available; its actual launch waits for the existing12GiB prerequisite. This wait is not a compiler failure.

Limits and conclusion: the original state-writing syscall now has a passing finite matching-input runtime transaction and a reusable functional witness. The actual compiled callable loads in the trusted tier, publishes through the existing kernel rule, produces native-equivalent state effects and reports successful synchronous restoration. This check does not independently snapshot the restored syscall table, qualify every sibling inline holder, establish complete Native1 runtime acceptance or report MEASURE's numbers. Broad Source closure and the full retained composition remain outstanding; deleted complete products still need rebuilding once authorized. Complete Native compositions, whole-image links and guests above8GiB remain held for corrected rung3/rung4 A receipts or maintainer second-machine instruction, and the separate shared40+GiB headroom restriction remains in force. LIVE owns AOT live replacement.

## Prepared runtime input reuse after producer retirement, 2026-11-04

Question: can the existing runtime/export handoff consume its staged objects after compiler outputs are re-emitted or retired, including compressed objects and a mixed verifier-first transaction on matching Native1?

Setup: the real retained control's `bundle/object-1.o` already resolves to `/workspaces/nums-inputs/build/runtime-component-control/retained/private-component.o`, but its historical `entries.json` still names the retired complete `runtime-components/component-7` output. Export preparation ignored the staged object and produced a guest manifest containing that missing path. This is an observed input-lifetime failure before verification, not a compiler or JIT decision. `before-missing-inputs.json` retains the actual bad manifest mapping; `after-inputs.json` retains the corrected mapping.

The shared `tools/aot/prepare.py` now prefers the object staged by the load plan, keeping the existing original-path fallback for older plans without a staged file. That also prevents a later compiler output from replacing the frozen snapshot's bytes. The common `tools/aot/elf.py` reader decodes gzip transport by its bytes, so source-section and entry metadata remain readable from the same compressed object the C loader consumes. No parallel ELF reader, validation gate or object-specific rule is added. An existing host case is extended with an actual Clang-produced BPF object, re-emitted/deleted original inputs and packed section/entry readback; no test node is added.

The finite real-body transaction uses the retained verified syscall stub, retained unbound program and the original Source state-writing `umask` syscall qualified above. Their temporary producer copies are removed after normal runtime preparation packs the objects. The refreshed guest manifest then reads only those staged gzip snapshots. The old frozen loader fails this new input before verification: it cannot open gzip ELF and its older member-row parser emits malformed JSON for the newer target-qualified rows. Rebuilding the current shared loader supplies its existing gzip/metadata implementation. Matching Native1's earlier kernel-rule UAPI also requires its existing scoped-function-record flag; `image_link.c` now supplies that flag only when the matching build header defines it. Current headers leave the reserved field zero. Both header profiles compile; only the matching Native1 profile is executed here. The kernel and compiled bodies are unchanged.

| Check | Result | Evidence under `results/link-runtime-prepared-intake-20261104/` |
|---|---|---|
| Actual old control export before repair | Names retired private-object path despite surviving staged copy | `before-missing-inputs.json` |
| Existing host case before repair | Fails staged-snapshot selection | `host-before-status.json`, `host-before.log` |
| Host case after snapshot/gzip repair | Pass,0.3451s outer invocation | `host-status.json`, `host.log` |
| Current and Native1 rule-header loader builds | Both pass | `loader-{current,native1}-uapi-status.json` |
| First KVM attempt with the old frozen loader | Fails before verification; unsupported gzip ELF and incompatible row parser | `kvm-status.json`, `kvm/linked/` |
| Refreshed matching-loader Native1 KVM | Pass,11.4263s | `matching-kvm-status.json`, `matching-kvm/comparison.csv` |
| Actual tiers | Syscall stub and unbound program verified; native-sequence state writer loaded as trusted | `transaction-extract.json` |
| Bound syscall publication/detach and native-equivalent workloads | Pass, including mask transitions/file mode, BusyBox, accept-error and virtio/console | `matching-kvm/`, `transaction-extract.json` |

The actual Native1 profile is the same Linux7.1.8+ Clang/LLD18.1.3 November3 kernel as the preceding finite state test, with2048MiB guests. A queued prerequisite initially used the full-job12GiB setting; the owned unstarted waiter was retired and the tiny-object2048MiB case used the repository's existing6GiB small-guest setting. No compiler/guest command had started in that retired waiter. The preliminary host attempts also retain a fixture symbol-name collision and a missing scratch-parent setup error separately; neither is a product failure or passing regression reproduction.

Limits and conclusion: staged runtime artifacts now survive producer retirement and re-emission through the shared manifest and ELF readers. The finite mixed-tier transaction loads the retained programs without native fallback, publishes the bound syscalls, matches native workload results and reports successful synchronous detach. The unbound program is qualified for loading only, and this does not establish independent post-detach table-byte equality, complete Source closure, all inline holders or full Native1 runtime acceptance. The current-header build is compile-qualified, not a new-kernel KVM result. No complete Native composition, whole-image link or guest above8GiB was started; the complete-run and shared-headroom holds remain unchanged. LIVE owns AOT live replacement and MEASURE owns the six numbers.

## Re-preparing retained transaction objects, 2026-11-04

Question: can a retained runtime transaction be prepared again in its existing output directory after replacing or retiring its producer objects?

Setup: the same matching Native1 kernel, retained verified bodies and original Source state-writing syscall from the preceding qualification. The producer inputs are copies of the actual prepared gzip objects; the normal unpacked plan stages them by symlink. Preparing that directory with replacement producer paths raises `FileExistsError` on `object-0.o` before any compiler, verifier or JIT decision. The original failure is retained in `results/link-runtime-reprepare-20261104/{before-error.txt,before-pipeline-bug.json}`. The old producer copies are then removed before the repaired preparation runs.

The existing `runtime/link/image.py` preparation now replaces a stale staged object when its resolved input changes, including a dangling link or previous local snapshot. A selected input already in the output directory is preserved. The existing host case exercises those states; no test node, pipeline, callable wrapper or admission rule is added. The current shared loader with captured Native1 rule UAPI is reused unchanged, and normal verifier-first loading remains in force.

| Check | Result | Evidence under `results/link-runtime-reprepare-20261104/` |
|---|---|---|
| Existing preparation with replacement retained paths | Fails before load with existing staging link | `before-error.txt`, `setup.json` |
| Existing focused host case after repair | Pass,0.7888s outer invocation | `host-status.json`, `host.log` |
| Retried preparation after old producer retirement | Pass; final manifest/sections resolve replacement objects | `after-staging.json` |
| Matching Native1 finite KVM transaction | Pass,17.5116s | `focused-kvm-status.json`, `kvm/` |
| Native workload parity | Pass for file-mask state/file mode, BusyBox, accept error and virtio/console | `kvm/comparison.csv` |
| Bound syscall publication and synchronous detach | Pass; verified stub and trusted state writer, no native fallback | `transaction-extract.json` |

The initial unstarted wait on the Makefile test lock was withdrawn after identifying that the full rung4 sequence owns it. This is an infrastructure wait, not a guest or compiler failure. The focused2048MiB native/linked check ran separately after the12GiB memory preflight, with24GiB available; it starts no composition, whole-image link or heavy guest. Its actual command and terminal receipt are separate from the withdrawn wait. The priority rung4 job and every foreign input/scratch were untouched.

Limits and conclusion: repeated staging now reaches the same finite mixed-tier runtime transaction instead of failing on an old symlink. The private helper is qualified for loading only; only bound syscalls receive publication/detach credit. Restoration is the synchronous kernel receipt, without an independent post-detach byte snapshot. Complete Native1 runtime, broad Source closure and sibling inline holders remain unqualified. Complete-run and shared-headroom holds remain active, LIVE owns AOT live replacement, and MEASURE owns the six numbers.

## Absent legacy frame tables in prepared manifests, 2026-11-04

Question: does the existing guest manifest preserve the load plan's optional-frame sentinel when reusing actually verified retained bodies?

Setup: the same matching Native1 image and loader as above, with the retained verified stub/private body prepared as `verified` and the original state-writing Source syscall prepared as `auto`. Normal preparation gives the verified entries a `-` frame-table field. The export manifest incorrectly maps that sentinel to `bundle/-`, an absent file. The real `image-workloads` invocation boots its native arm, then fails staging the linked arm with `FileNotFoundError`; it reaches no linked-guest verifier or JIT. This is a transport failure, not a body-emission or admission decision. Raw data is under `results/link-runtime-frame-sentinel-20261104/`.

The shared `tools/aot/prepare.py` now includes only a named frame table in the guest file manifest. The `-` value remains unchanged in `image.tsv`, and the existing loader already treats it as absent. Real named tables, original object paths and verifier-first policy are unchanged. The existing host case gains the absent-table case, with no additional test node or new loader rule.

| Check | Result | Evidence under the raw directory |
|---|---|---|
| Actual prepared manifest before repair | Names nonexistent `bundle/-` | `before-missing-files.json` |
| Existing host case before repair | Fails sentinel exclusion assertion | `host-before-status.json`, `host-before.log` |
| Original runtime invocation | Fails linked-input staging before verification,20.2795s | `before-status.json`, `before.log` |
| Host case after repair | Pass,2.8577s outer invocation | `host-status.json`, `host.log` |
| Matching Native1 runtime with corrected manifest | Pass,22.6727s | `kvm-status.json`, `kvm/` |
| Native workload parity and bound syscall publication/detach | Pass | `kvm/comparison.csv`, `transaction-extract.json` |

Both invocations use2048MiB guests. The prerequisite waits while memory is below12GiB before starting; memory recovery is infrastructure behavior, not a compiler/verifier failure. The shared loader executes the unchanged normal verification and trusted retry: the stub/private body verify, the state writer's native sequence is refused by normal verification and loads as trusted. Only bound syscalls publish.

Limits and conclusion: a valid absent optional-frame field no longer creates a missing-file failure before load. The finite runtime matches the native file-mask, accept-error, BusyBox and virtio/console outputs and reports synchronous restoration of its published entries. The private body remains load-only; no independent post-detach byte snapshot, complete runtime, broad Source closure or sibling inline-holder acceptance is claimed. No complete composition, whole-image link or heavy guest starts; both standing resource holds remain active. LIVE owns AOT live replacement and MEASURE owns the numbers.

## Replay bundles use the shared transaction preparer, 2026-11-04

Question: does the retained-component replay handoff deliver the selected compiler objects and their complete publication metadata to the runtime owner?

Setup: the retained Native1 verified syscall stub/private body and original Source state-writing syscall from the prior finite transaction. Their actual compiler component records are selected from the retained control bundle catalog and syscall catalog; baseline and replacement directories carry copies of those same bodies at different producer paths. This is a selection/staging exercise with unchanged emitted bytes, not a new Source semantic update. An initial setup assertion used the stub-only compiled catalog; the correct retained bundle catalog supplies the private member too. That setup diagnostic is retained separately and receives no compiler or kernel failure attribution.

The existing replay function correctly prepares its canonical output, but its separate final-bundle symlink loop omits `operations.tsv` and field authority. It also leaves existing object links pointing to baseline producers after selecting replacements. The actual observation shows canonical `operations.tsv` present, the bundle sidecar absent and `object-0.o` still resolving to the old producer. The extended existing host case reproduces the missing operations sidecar.

`tools/eval/whole_image/component_replay.py` now passes the resolved records to the existing `runtime.link.image.prepare`, preserving native exception records for the shared member-table writer. This removes the parallel list of selected filenames. The shared preparer owns objects, frames, operations, field authority and member rows, including replacement of stale object links. If there are no compiled entries, replay retires a previous publication plan; it does not execute an old transaction. No compiler/loader rule, binding mechanism, wrapper or admission gate is added.

The migration control also reproduces writes through legacy bundle metadata symlinks into an earlier producer directory. The shared preparer now replaces its owned plan, frame/member/operations records and copied authority output before writing, preserving those old producer files. The existing host case initially fails that preservation assertion, then passes with the shared writer fix. This is output-file ownership at preparation time, not a check on a Linux call path.

| Check | Result | Evidence under `results/link-runtime-replay-20261104/` |
|---|---|---|
| Actual retained replay before repair | Final bundle retains baseline producer and omits operations sidecar | `before.json`, `replay-config.json` |
| Existing focused host case before repair | Fails on absent operations sidecar | `host-before-status.json`, `host-before.log` |
| Host case before legacy metadata-writer repair | Fails old-producer preservation assertion | `host-metadata-before-status.json`, `host-metadata-before.log` |
| Final host case | Pass,0.3233s outer invocation | `host-status.json`, `host.log` |
| Actual replay after repair, original producer copies retired | Selected objects and image/member/operations sidecars match canonical output | `after.json` |
| Final matching Native1 finite runtime | Pass,8.7169s | `final-kvm-status.json`, `final-kvm/` |
| Native workload parity and bound syscall publication/detach | Pass | `final-kvm/comparison.csv`, `transaction-extract.json` |

An initial delegate-only KVM run also passes11.3485s (`kvm-status.json`); the final run includes the metadata-writer repair. The KVM check uses the unchanged matching Native1 image and loader with its captured rule UAPI,2048MiB guests, and a fresh12GiB memory preflight. The verified bodies remain verified; the state writer retains its normal native-sequence refusal and trusted retry. The private body is load-only. The finite KVM sidecar is empty for operations and has no field-authority table; nonempty operations/authority transport, native-member preservation, retiring a no-entry plan and preservation of legacy producer metadata are host controls only. This does not qualify real operations-table replacement or an all-native runtime execution policy.

Limits and conclusion: replay now uses the selected retained input set and the same preparation mechanism as direct transactions, preserving companion metadata rather than silently omitting it. The bound syscalls publish, native workloads agree and synchronous detach reports restoration, without an independent post-detach byte snapshot. Complete runtime, broad Source closure and sibling inline holders remain unqualified. No complete composition, whole-image link or heavy guest starts; both standing resource holds remain active. LIVE owns AOT live replacement; MEASURE owns the six numbers.

## Native1 global entry-link publication, 2026-11-04

Question: do the same finite retained bodies that pass cgroup syscall selection also publish through the global entry-replacement link required by the runtime path?

Setup: the unchanged matching Native1 image and current loader with its captured UAPI, using the repaired replay bundle. The workload recipe removes cgroup selection and its setup, sets `keep_native` false, and otherwise keeps the same retained objects and workloads. This is a2048MiB finite KVM check after a fresh12GiB memory preflight (20GiB available); no Source rebuild, whole-image link or heavy guest is started. Raw commands, output and terminal receipt are under `results/link-runtime-global-entry-20261104/`.

| Check | Result | Evidence under that raw directory |
|---|---|---|
| Native oracle boot/workloads | Completes | `kvm/native/` |
| Retained body loads in the linked guest | Verified stub/private body and trusted state writer load; no JIT emission failure | `transaction-extract.json`, `kvm/linked/owner.stdout.gz` |
| Bound target resolution | Succeeds | `transaction-extract.json` |
| Global entry-link publication | Attempted, fails `ENOENT`(-2); owner exits before workload | `transaction-extract.json`, `kvm/linked/owner.stderr.gz` |
| Standard workload runner | Terminal failure,13.8011s | `kvm-status.json`, `kvm.log` |
| Native-image patch-location observations | Function tracing disabled; native target symbols present; no defined entry-reservation table symbols | `source-observations.json`, `native-symbols-selected.txt` |

The captured Native1 kernel base is `f92b76f8f`; its original revision/patch evidence remains in the runtime-native capture. The entry implementation uses Linux's existing ftrace location or the compiler-recorded native-entry table for core text and returns `ENOENT` if no supported global text location exists. The image has `CONFIG_FUNCTION_TRACER` disabled and no defined native entry-function/count/offset tables. These observations are consistent with the publication refusal; this run does not instrument the exact failing kernel branch. The existing vmlinux BTF opener already returns zero, so changing a supposedly nonzero global BTF target argument would not repair this case. The actual result is a publication failure after load, not a compiler/verifier failure. No target-argument, kernel, tracing-policy or padding change is landed.

Limits and conclusion: the passing cgroup `kernel_rule` syscall-view runs do not establish global entry replacement. This actual global route remains failed on the Native1 capture. Its workload never executes under the global link, and no global restoration pass is claimed. Matching native runtime acceptance needs supported global patch locations in addition to the already qualified finite body loads and preparation repairs. Rebuilding a complete comparison image remains subject to the explicit complete-run hold and separate shared-headroom restriction; a new entry mechanism is not inferred from this failure. LIVE owns AOT live replacement and MEASURE owns the six numbers.

## Retire obsolete repaired-cohort preparation, 2026-11-04

Question: can this workstream release unused Workspace allocation for the priority rungs while retaining the matching Native1 runtime inputs and a production rebuild route?

Setup: the owned `/workspaces/nums-inputs/build/repaired-prepared` is from the earlier repaired-native cohort, separate from the current runtime-native capture and canonical Native49/AOT51. No active command, cwd, open descriptor or mapping reference was observed, and current finite runtime recipes do not name it. The workstream has no queued finite job consuming that output. A final process-reference check runs immediately before retirement. This cleanup touches no other workstream's scratch and starts no compiler, image link, guest or measurement.

The historical function-check recipe and original preparation/export manifests are retained under `/workspaces/nums-inputs/build/runtime-component-control/rebuild/retired-repaired-prepared/`. The original lowered compiler units remain in `repaired-compiled`, and that cohort's native capture remains in `repaired-native`. The existing census/prepare-image command recipe rebuilds the retired output after resource restrictions permit it. The retired directory now contains an explicit marker; copied metadata is historical and does not establish object availability or authorize reuse of old successful-stage receipts.

| Check | Result | Evidence |
|---|---|---|
| Active-consumer checks | No references observed before retirement | `results/link-retired-cohort-inputs-20261104/{active-references,final-active-references}.json` |
| Recipes/manifests retained | Original recipe and metadata copied; current Native1 inputs unchanged | `results/link-retired-cohort-inputs-20261104/metadata-retained.json`, retained rebuild directory |
| Releasable old output allocation | 15,581,483,008bytes; externally hardlinked data excluded | `results/link-retired-cohort-inputs-20261104/retirement.json` |
| Net owned reduction after retained metadata and marker | 15,567,523,840bytes | `retired-cohort-inputs-20261104.csv` |
| Observed Workspace available-space change | +15,579,230,208bytes;33,882,894,336bytes available afterward | `results/link-retired-cohort-inputs-20261104/retirement.json` |
| Deletion | Completes,22.9777s | same terminal receipt |

Limits and conclusion: this is disk recovery, not a runtime/compiler/verifier qualification. Externally linked Source data is retained; it is excluded from the released-allocation estimate. Shared concurrent writes can change the filesystem free-space delta, so that delta is kept separate from net allocation across the retired output, retained metadata and marker. No KVM or production code changes need requalification. The matching Native1 global entry publication blocker remains `ENOENT`; its separate finite cgroup syscall-view passes are unchanged. Complete runtime rebuild/publication still awaits corrected rung3/rung4 terminal A receipts or maintainer second-machine confirmation, and the separate40GiB shared-headroom condition remains active.


## Finite callable on a retained ftrace capture, 2026-11-04

Question: does an already built matching native/Source capture with existing ftrace locations allow the global transaction to proceed, without rebuilding a complete Native image during the resource hold?

Setup: copies of SECTION's `matched-native-opt.bc`, `matched-native.vmlinux`, `matched-native.bzImage` and `kernel.config`, retained under `/workspaces/nums-inputs/build/runtime-ftrace`. This Linux7.1.8 image uses Clang/LLD18.1.3 and has FUNCTION_TRACER/DYNAMIC_FTRACE enabled. It is a separate diagnostic cohort, **not Native1** or a replacement canonical rung receipt. The UNITS extractor selects actual `seq_putc` Source, the regular global-types compiler profile emits it, and the shared retained-unit linker/driver/packager prepares its callable component. Global publication uses the existing current loader, no cgroup selection and no native fallback. Both guests use2048MiB after the existing12GiB memory preflight. No kernel rebuild, whole-image link, complete runtime composition or AOT live-replacement run starts.

| Check | Result | Evidence under `results/link-runtime-ftrace-20261104/` |
|---|---|---|
| Actual Source extraction | Pass,11.6448s | `extract-status.json`, `extract-command.json` |
| UNITS Source compile | Pass,2.2388s | `source-status.json`, `source-command.json` |
| First composition setup | Fails: selected-unit list was paired with full native catalog, which also requires unrelated missing units | `compose-status.json`, `compose.log` |
| Selected callable-component composition | Pass,7.1568s | `finite-compose-status.json`, `finite-compose-command.json` |
| Existing independent text-byte observer build | Cannot start: captured SDK references retired `/workspaces/aotall-inputs/source` | `observer-build-status.json`, `observer-build.log` |
| First KVM transport setup | Native init reports unavailable input disk; own halted guest stopped before BPF load | `kvm-status.json`, `kvm/native-serial.log.gz` |
| Existing initramfs transport, native arm | Workload completes | `initramfs-kvm/native/` |
| Verifier-first load | Normal tier rejects native argument access as tracing-context access; trusted/JIT retry succeeds | `transaction-extract.json`, `initramfs-kvm/linked/owner.stderr.gz` |
| Actual target binding | Succeeds | `transaction-extract.json` |
| Global publication | Attempted, rejects EPROTOTYPE(-91), kernel reports compiled callable incompatible | `transaction-extract.json`, `initramfs-kvm/linked/kernel.log.gz` |
| Final KVM runner | Terminal failure,25.5840s | `initramfs-kvm-status.json` |
| Saved composition/driver/packager/codegen replay | Byte-identical emitted object; direct native arguments and compiler frame tag retained | `intake-replay-status.json`, `*-disassembly.txt`, `*-debug.ll.gz` |

The finite catalog deliberately selects only the callable component; native inline holders are not rebuilt or qualified. The initial full-catalog mismatch is an input-setup error, not a compiler refusal, and does not establish a complete composition attempt. The extraction-table filename setup diagnostic is also retained separately. The missing observer SDK is not repaired by borrowing changing checkout headers. The corrected guest recipe uses the runner's existing initramfs transport because this capture lacks the input block driver.

The normal-tier raw refusal is `func 'seq_putc' doesn't have 4-th argument; invalid bpf_context access off=24 size=8`. The actual body reads its native `seq_file` argument; it is not a synthetic tracing-context wrapper. Trusted loading succeeds, followed by the separate cold callable-publication rejection. A suspected entry-driver generation mismatch is not supported: replay gives the identical object, including `component.entry/seq_putc` and `bpf:stack-args:0:0:0:8`. The exact failing branch within this older capture's callable contract has not been instrumented. The compiler/verifier handoff is this retained object plus the raw normal-tier and publication diagnostics; neither a Source backend failure nor a safety admission is inferred from the publication error.

Limits and conclusion: existing ftrace locations alone do not make this retained cohort an accepted runtime path. This finite run reaches trusted body loading and target binding but stops at callable publication. It supplies no linked workload, independent entry-byte restoration, actual Source invocation, all-holder closure or complete-rung acceptance. Native1's separate global ENOENT failure remains unresolved. No production rule, wrapper, padding, policy or kernel code changes are landed. MEASURE owns the six numbers; LIVE owns AOT live replacement. Complete runtime work remains subject to the maintainer's standing hold.


## Native1-derived ftrace capture and the trivial-program JIT blocker, 2026-11-04

Question: can a matching minimal native/Source input set supply Linux's existing global patch locations, then load, publish and restore the selected compiled body without adding checks or another entry mechanism?

Setup: historical Native1 is unchanged. Its actual `__x64_sys_umask` entry starts with a GS load, has no reserved instruction, and lacks both function tracing and entry-reservation tables. The fresh minimal capture enables stock `CONFIG_FUNCTION_TRACER` and `CONFIG_DYNAMIC_FTRACE`, using the existing Kbuild/native-IR capture path. The native image, optimized IR, startup units and configuration remain together under `/workspaces/nums-inputs/build/runtime-native-ftrace`; the actual source snapshot is the adjacent `runtime-source-ftrace`. This is a new matching diagnostic cohort, not canonical Native49/AOT51 or an isolated configuration-only causal comparison.

The source snapshot began with kernel9f8f12485 plus captured working bytes, then refreshed published changed paths through7a37a3514 while preserving NORULE removals. REPRO's already published ff8a800de deletion removes a bodyless trusted-frame block. Additional orphan loops in entry ownership and code-range quiescence prevent compilation: the first has no remaining body after refusal deletion, and the second makes its only return conditional and falls off for an empty range. LINK removes those orphan loops, retaining the existing return/drain operation and adding no checks. The source snapshot contains these same edits; kernel commit3ed558e8ec records only the owned deletions. Initial source/patch evidence and the published refresh are retained in the raw directory.

The existing code-range C implementation passes a sanitized host control with the cold stop helper stubbed: empty ranges still invoke that helper, and nonempty range/boundary classifications retain their existing behavior. This is host behavior evidence, not a reliable-stack or concurrency proof. The complete native image then builds and boots in real KVM, and its matching observer module loads. This establishes the build repair; global journal execution remains blocked later as described below.

Actual native disassembly shows the stock five-byte ftrace NOP at `seq_putc` and `__x64_sys_umask`. `hex_to_bin` lacks that instruction even in this configuration, so the finite check uses the existing `image_source_probe` caller of real kernel `seq_putc`; no padding or per-function rewrite is introduced. The observer is compiled from the matching7.1.8 SDK and reads text off the ordinary source call path. The existing UNITS compiler/cache emits the selected Source bodies from the new capture, and the shared retained-component pipeline prepares their callable components. Native inline holders are not selected or qualified by this finite test. A separate state-writer recipe is prepared but not executed after the common probe failure.

| Check | Result | Evidence under `results/link-native1-ftrace-20261104/` |
|---|---|---|
| Initial verifier syntax failure | Expected statement at a bodyless loop; published REPRO deletion reused | `native-resume.log`, `published-bodyless-frame-fix.patch` |
| Subsequent entry/quiescence build failures | Bodyless ownership loops and missing unconditional return | `native-fixed.log`, `orphan-loops.patch` |
| Actual code-range implementation, ASan/UBSan host control | Pass,0.8253s | `code-range-host-status.json`, `code-range-control.c` |
| Repaired matching native/Source capture | Pass,960.1676s | `native-prepare-status.json`, `native-prepare.log` |
| Matching existing observer module | Pass,8.6850s | `observer-status.json`, `observer-build.log` |
| Selected Source emission | Pass,14.2833s | `finite-source-status.json` |
| Retained callable composition | Pass,11.9931s | `finite-compose-status.json` |
| Actual native boot, observer load and native sequence/overflow samples | Completes | `sequence-kvm/source/`, `transaction-extract.json` |
| Finite global check | Fails,13.6307s; libbpf trivial-program probe returns-524 before the Source body load | `sequence-kvm-status.json`, `sequence-kvm.log` |
| Kernel JIT diagnostic | `extable is not populated` | `sequence-kvm/source/kernel.log.gz` |

The fresh12GiB preflight passes and the finite guest uses2048MiB. Full composition is never started. The complete-runtime lock requirement was initially applied too broadly to this finite guest; that queued owner is retired without a child, and the finite check runs while rung6 A retains its host-compilation lock. No complete runtime composition or heavy guest bypasses the required lock. The earlier deliberate native worker adjustment and queued setup attempts are infrastructure records, not compiler/verifier failure classes.

The JIT failure is distinct from missing global patch space. NORULE e4c933c28 removed the absence/encoding discrimination in `bpf_jit_get_call_exception`: the decoder now returns exception metadata even for ordinary `MOV`/`EXIT`, including reading a preceding instruction for a non-call. The x86 JIT calls that decoder while emitting instructions; its allocated exception count and emitted records therefore diverge, producing the observed extable error during libbpf's trivial probe. The socket-filter probe is unavailable with networking disabled; its tracepoint fallback reaches this JIT failure. This is not a rejection or execution of the actual Source candidate, and neither an entry-publication failure nor restored Source execution is claimed.

Limits and conclusion: the orphan-loop build breakage is repaired without restoring checks, and the coherent ftrace capture supplies real supported patch instructions at the selected targets. Native boot/observer behavior and selected Source preparation pass. Global publication is still **unqualified** because the trivial-program JIT prerequisite fails before candidate loading. No compiled sequence invocation, live publication, restoration, all-holder closure, complete runtime pass or measurement follows. Native samples after the failed owner remain original because no link was published; that is not a rollback test. The proposed non-rejecting exception decoder repair would distinguish metadata absence from an actual annotation, but those predicates were deleted by NORULE. The operator explicitly forbids restoring such deletions, so no decoder guard or program-rejecting check is restored; `pending-exception-decoder-decision.json` states the narrow pending change. LIVE owns AOT live replacement and MEASURE owns the six numbers.

## Release the original module after partial selection, 2026-11-04

Question: can partial component selection release its redundant original LLVM module before the remaining passes allocate more IR, while preserving the selected product?

Setup: the existing shared component linker uses `CloneModule` for partial selections and moves a fully selected module directly. On the partial path, the original module remained owned until `main` returned, although no later step reads it. The linker now clears the clone mapping and releases that original immediately after cloning. The selected module retains its cloned bodies and referenced metadata. No source body, metadata contract, selection rule, check, refusal or kernel call path is changed.

| Check | Result | Evidence under `results/link-module-release-20261104/` |
|---|---|---|
| Existing function-unit host case, including partial-selection execution | Pass,34.46s lit test window | `host-result.json` |
| Existing retained private-callee KVM check | Pass,68.12s pytest window | `kvm.xml`, `kvm.log` |
| Real kernel load/export and native versus compiled private-callee execution | Pass | `kvm/guest-import-closure/` |

The KVM check builds the changed shared linker and uses the retained original Native1 image with its matching exporter and the production modified BPF backend. The existing guest check exports the component and executes the linked result against its native oracle. It is separate from the newer ftrace capture and its trivial-program JIT failure. The actual guest memory is2048MiB, and the fresh host preflight reports22GiB available. All jobs use existing committed test modules; no inline driver or new script is introduced.

Limits and conclusion: redundant original-module ownership ends earlier on partial selection, and existing host and real KVM behavior pass. No peak-memory measurement, complete-rung memory bound or resolution of the historical linker SIGKILLs is claimed. In particular, this cannot reduce parsing/linking memory already used before selection. The separate exception-decoder approval boundary remains unchanged, global publication is still unqualified, and no complete runtime composition starts. MEASURE owns the six numbers; LIVE owns AOT live replacement.

## Non-rejecting exception decoding and finite global publication, 2026-11-04

Question: can ordinary bytecode reach the JIT without bogus exception records, preserving actual exception encodings and completing finite global runtime publication on matching inputs?

Setup: after the maintainer directed LINK to repair non-rejecting decoding without waiting for approval, the existing `bpf_jit_get_call_exception` again distinguishes annotation encodings from ordinary instructions. It returns metadata absence (`-ENOENT`) for ordinary opcodes or absent adjacent annotations. Existing callers continue normal lowering/emission on that result; no program-refusal path, target-range validation, verifier admission rule or runtime invocation check is added. Actual encoded direct-call/store/KOperation recovery information still uses the existing decoder. Kernel28d294236 contains this repair.

The committed experiment controller calls the existing native capture, UNITS compiler/cache, component linker, image preparer and KVM checks. The host control compiles the actual decoder body from `kernel/bpf/fixups.c` with minimal data fixtures and ASan/UBSan. It checks plain MOV/EXIT and absent annotations, along with actual call, store and KOperation encodings. The first harness build stops on the kernel body's signedness warning under the host's stricter warning flags; the committed harness then uses the kernel-compatible warning policy. That setup failure is retained separately and changes no production diagnostic.

The native image and its optimized IR/startup modules are rebuilt together under `/workspaces/nums-inputs/build/runtime-native-ftrace`, retaining the stock ftrace configuration and the earlier removal-only build repairs. This is the same fresh Native1-derived diagnostic configuration, not the historical Native1 binary or canonical Native49/AOT51. Selected bodies are freshly compiled against the rebuilt native BTF. The matching observer module and shared static loader feed global entry-link transactions, without cgroup selection or native fallback. Fresh12GiB preflights pass; actual guests use2048MiB.

| Check | Result | Evidence under `results/link-exception-decoder-20261104/` |
|---|---|---|
| Actual decoder body, sanitized host control | Pass,0.0293s execution | `host-status.json`, `decoder.c`, `host-build.log` |
| Matching native image and Source capture | Pass,601.6738s | `native-status.json`, `native.log` |
| Fresh selected UNITS Source emission | Pass,10.3643s | `source-status.json`, `source-command.json` |
| Shared retained-component composition | Pass,8.8590s | `compose-status.json` |
| Global `seq_putc` function check | Pass,10.2603s outer invocation | `sequence-kvm-status.json`, `sequence-kvm.xml` |
| Independent native/linked/restored entry-byte and actual sequence/overflow output check | Pass | `sequence-kvm/source/` |
| Global state-writer publication and detach | Pass; entry-link publication/restoration receipts succeed | `state-kvm/linked/tiers.json.gz`, `state-kvm/linked/owner.stdout.gz` |
| Native versus linked BusyBox/file-mask workload comparison | Pass,21.1800s outer invocation | `state-kvm-status.json`, `state-kvm/comparison.csv` |

The sequence check calls the real native symbol and observes changed text during publication, then byte-identical original text after detach. The compiled sequence body executes and its output/overflow behavior agrees with native. The state writer follows its real normal-verifier refusal and trusted retry; its global publication and synchronous restoration receipts succeed, and file-creation-mask behavior matches the separate native arm. The state-writer arm has no independent entry-byte observer or proof excluding every inlined native caller; that stronger execution claim is not inferred from workload parity.

The same host control then exposed an instruction-zero KOperation regression in that repair: KOperations carry their annotation after the call, while ordinary annotated calls/stores need the preceding instruction. The shared decoder's preceding-instruction condition incorrectly applied to both forms. Kernel05a9c680c relaxes it for KOperations and retains it only for the encoding that actually reads a preceding instruction. It adds no program rejection. The extended control fails on28d294236 and passes after this correction. The matching native Kbuild finishes before a user interruption stops retained-input copying; the committed experiment controller finishes copying that actual build and calls the build module's existing Source-capture function. It performs no replacement link or independent compiler replay pipeline.

| Follow-up check | Result | Evidence under `results/link-kop-first-decoder-20261104/` |
|---|---|---|
| Actual decoder, first-instruction KOperation before correction | Assertion fails, exit-6,0.2671s | `host-previous-000/host-status.json`, `host-previous-000/host.log` |
| Corrected actual decoder, ASan/UBSan | Pass,0.0307s | `host-status.json` |
| Fresh selected Source emission and composition | Pass,17.3543s and19.3265s | `source-status.json`, `compose-status.json` |
| Global sequence execution, output and independent entry-byte restoration | Pass,9.1329s outer invocation | `sequence-kvm-status.json`, `sequence-kvm/` |
| Global state publication/detach and native BusyBox/file-mask agreement | Pass,38.9352s outer invocation | `state-kvm-status.json`, `state-kvm/comparison.csv`, `state-kvm/linked/tiers.json.gz` |

The instruction-zero KOperation is a decoder host control, not a claim of KOperation fault recovery in a guest. The repeated KVM checks exercise the same decoder's ordinary-bytecode handling and actual Source publication/execution. The interrupted native controller has no fabricated terminal timing; its log retains the completed Kbuild, and the refreshed image is booted by these real checks.

Limits and conclusion: optional exception decoding no longer makes ordinary bytecode fail the JIT's exception-table accounting. The prior trivial-probe failure is repaired, and the finite matching global runtime route now passes loading, publication, actual sequence execution, native output comparison and independent sequence-entry restoration. Only selected callable components are exercised; all inline holders and complete runtime execution remain unqualified. The operator explicitly lifts the test-lock requirement for the sole complete runtime continuation: it starts after a fresh12GiB preflight, without waiting for rung6. It uses the shared Source compiler's default concurrency and reuses the offline cache read-only. Complete execution has no result yet; the first real failure will drive the next generic repair. No coverage numbers are measured or reported by LINK, and LIVE's AOT live-replacement work is untouched.

## Retained recipes after removal of component resume, 2026-11-05

Question: can the complete runtime route consume retained recipes after the unused lower-level resume interface is removed, while keeping the removal intact?

Setup: the same matching Native1-derived ftrace image, optimized Source/startup modules and regular global-types compiler profile. The operator explicitly authorizes the sole complete run without the test lock after a12GiB memory preflight. Complete Source emission and catalog discovery finish successfully. The first composition attempt then exits before compiling anything: `compile_components() got an unexpected keyword argument 'resume'`. TREEe8142f039f removed that unused parameter while older recipes still carry it. This is a recipe/API compatibility error, not a compiler or verifier rejection.

The existing image-source command now discards that retired configuration field and compiles normally. It restores no component resume API, completion-file probe, refusal or validator. The existing host case uses a retained JSON recipe with `resume: true` and the real command parser, then retains its actual compiler-product tests. The matching finite global KVM route uses the older `resume: false` recipe and exercises actual compiled sequence output, entry-byte restoration, state publication and native workload agreement. The committed controller reuses the existing successful Source/discovery command receipts when retrying the same unchanged input set.

| Check | Result | Evidence |
|---|---|---|
| Complete Source emission | Pass,5924.7446s | `results/link-kop-first-decoder-20261104/full-source-status.json` |
| Complete catalog discovery | Pass,720.5065s | same run, `full-discovery-status.json` |
| First full composition | TypeError before compiler invocation,3.4251s | same run, `full-compose-previous-000/` |
| Existing host case with legacy recipe parsing | Pass,105.34s pytest window | same run, `legacy-host.xml` |
| Selected Source emission through the current route | Pass,2.0099s | `results/link-runtime-legacy-recipe-20261105/source-status.json` |
| Shared component composition with the retained recipe | Pass,8.9887s | same run, `compose-status.json` |
| Global sequence output and independent entry-byte restoration | Pass,44.1854s outer invocation | same run, `sequence-kvm-status.json`, `sequence-kvm/` |
| Global state publication/detach and native workload parity | Pass,41.0276s outer invocation | same run, `state-kvm-status.json`, `state-kvm/comparison.csv` |

Limits and conclusion: retained recipes no longer stop the runtime route at the retired option, and the complete retry has entered real component compilation using the completed Source/catalog outputs. The repeated finite checks remain finite; they do not establish complete publication or inline-holder closure. The complete retry is still running, and no full KVM pass or measurement is claimed. The original native/Source capture, final lowered units, objects and diagnostics are retained; regenerable per-unit extraction copies were retired after their Source job finished. LIVE retains AOT live replacement and MEASURE retains the six numbers.

## Native code-model flags in compiled BPF composition, 2026-11-05

Question: can the runtime compose successfully emitted BPF bodies from main-kernel and position-independent startup Source without treating their inherited native code models as incompatible bytecode?

Setup: the complete matching Native1-derived run passes Source emission and catalog discovery, then enters real retained-unit composition after the legacy-recipe repair. The next actual failure is LLVM's `linking module flags 'Code Model': IDs have conflicting values`: `early_setup_idt` joins `__pi_startup_64_load_idt` and `native_load_idt`, whose successful BPF products originate in different native code models. The failure is in composition; no guest load or publication is inferred.

The existing component linker now sets the module flag to the same small code model for every compiled BPF unit before linking. It uses LLVM's existing flag replacement API, not an additional compatibility test. Native IR linking and the original native capture remain unchanged. A first attempt using the generic code-model setter leaves the flag conflict in place; the focused host fixture and guest setup both expose it. Replacing the actual module flag fixes both. No verifier, compiler refusal, runtime invocation check, limit or function-specific production exception is added.

The existing function-unit host case now includes BPF units carrying different native model flags. The existing retained private-callee KVM fixture likewise carries differing flags and still checks real exported/JIT execution against separately compiled native code. Its guest uses2048MiB after a fresh12GiB preflight. An exact host replay of the previously failing Linux component also succeeds using the retained lowered units. It does not execute privileged early IDT setup in the guest.

| Check | Result | Evidence |
|---|---|---|
| Complete composition after recipe repair | LLVM module-flag conflict,6396.7450s | `results/link-kop-first-decoder-20261104/full-compose-previous-001/`, retained `component-8213/compose.log` |
| Initial generic-setter host control | Same conflict,34.10s lit window | `results/link-runtime-code-model-20261105/host-before.log` |
| Initial guest setup | Same composition error before KVM,7.10s pytest window | same run, `kvm.xml` |
| Flag replacement, focused host case | Pass,27.91s lit window | same run, `host-final.json` |
| Actual previously failing Linux component | Composition passes | same run, `component-replay.json` |
| Flag replacement, real retained private-callee KVM | Pass,39.77s pytest window; native/JIT results agree | same run, `kvm-final.xml`, `kvm-final/guest-import-closure/` |

Limits and conclusion: native machine-code model differences no longer prevent compiled BPF composition. The failing real component and focused native/JIT execution pass, and the sole complete retry is active again without the test lock. Complete loading, global publication and inline-holder closure remain pending; no complete acceptance or measurement is claimed. Final lowered units and composed objects remain available. Standalone Source backend objects can be regenerated with the existing `--reemit-codegen` path; their retirement recipe is retained under the owned input rebuild directory. The separate shared staged design-file conflict subsequently cleared, and these fixes were pushed without changing that protected file or foreign edits.

## Packed runtime delivery from completed composition, 2026-11-05

Question: can the complete retained composition reach guest loading without delivering compiler DWARF, diagnostics and stale raw preparations as runtime inputs?

Setup: the same matching Native1-derived minimal ftrace capture, Linux7.1.8, regular global-types Source products and retained startup modules. Source and catalog discovery retain their successful receipts. An interrupted composition has no terminal status; its worker and node scratch disappeared, and its last log contains memory-prerequisite pauses. The sole restart, after a fresh12GiB preflight and without the test lock as explicitly authorized, completes component emission and preparation. That restart uses the committed shared linker snapshot recorded in `full-compose.json`; no interrupted compiler result is promoted to a pass.

The first complete workload attempt then stages ordinary ELF files into an uncompressed input archive. It is manually terminated on the host, returncode-15, after the archive crosses the maintainer's scratch budget. No guest, compiler or verifier failure is inferred from that interruption. Its command, terminal receipt and empty diagnostic stream remain under `results/link-kop-first-decoder-20261104/`; the rebuildable archive is removed while original compiler objects remain retained.

The shared component preparer now uses the existing `pack_object` path: LLVM removes DWARF from the runtime copy, preserving code, symbols, BTF and stack records, and that copy remains compressed until the existing loader reads it. Preparation also writes the exact delivery map to `files.json`. The workload runner consumes that producer map when no explicit input selection is supplied. Compiler originals, diagnostics and stale raw copies in the same directory remain outside guest delivery. Explicit manifests and expanded input selections retain their existing behavior. No program, member, binding, verifier rule or ordinary call-path operation is added or removed.

| Check | Result | Evidence |
| --- | --- | --- |
| Complete retained composition and preparation | Pass,19871.709534202702s | `results/link-kop-first-decoder-20261104/full-compose-status.json` |
| Existing focused host cases, extended for packed component output and producer delivery | Pass,10.16s pytest window | `results/link-runtime-packed-delivery-20261105/host.xml` |
| Complete retained-object packing | Pass,1430.6358607467264s | same run, `full-pack-status.json` |
| Finite matching global sequence KVM | Pass,8.361091217957437s; actual output and independent entry-byte restoration agree | same run, `finite/sequence-kvm-status.json`, `finite/sequence-kvm/` |
| Finite matching global state KVM | Pass,22.868453568778932s; BusyBox and file-mask outputs match native | same run, `finite/state-kvm-status.json`, `finite/state-kvm/` |
| Complete packed runtime attempt | Guest receives the packed object; fails before publication because `_printk` has no extern DATASEC membership | same run, `full-runtime/linked/owner.stderr.gz`, `full-runtime-status.json` |

Limits and conclusion: packed delivery is qualified through actual Source publication, execution and restoration in the finite matching guests, each2048MiB. The complete composition now passes, and the complete runtime attempt reaches libbpf object intake. Its next failure is more specific than missing kernel BTF: the object's `_printk` BTF function exists, but `find_extern_sec_btf_id` returns-ENOENT because its native declaration has no `.ksyms` section. Complete loading, publication and inline-holder closure remain open. The full guest error is retained honestly; no coverage numbers or complete execution pass are claimed. MEASURE owns the six numbers and LIVE retains AOT live replacement.

## Native extern metadata through retained packaging, 2026-11-05

Question: can retained lowered units keep their native import declarations loadable through final component packaging?

Setup: the complete packed ftrace runtime stops before publication at the object containing `zhaoxin_arch_events_quirk`: its `_printk` BTF FUNC exists without DATASEC membership. The retained lowered IR has an ordinary hidden native declaration without a section. Original Source extraction already normalizes such declarations, but retained-unit composition bypasses extraction. The shared final packager now applies that existing representation to every nonintrinsic declaration: `.ksyms`, external linkage unless weak, default visibility and nonlocal binding. This adds metadata, not a refusal, call-path operation or runtime check.

The existing host component case now retains an ordinary native import alongside its private compiled callee and checks the emitted section. The existing private-callee KVM fixture supplies an unannotated `_copy_from_user` declaration and calls it with zero length, then compares actual exported/JIT execution with native. Its guest is the retained Linux7.1.8 Native1 image,2048MiB; this finite exporter fixture is separate from the newer ftrace complete-runtime cohort. The first test run reaches export but its native comparison fails to link because the host stub was placed in the adjacent case; the corrected fixture passes.

| Check | Result | Evidence |
| --- | --- | --- |
| Existing retained-component host case | Pass,17.19s | `results/link-runtime-extern-sections-20261105/host.xml` |
| Initial KVM fixture | Native comparison link fails,10.46s; no parity claim | same run, `kvm.xml` |
| Corrected private-callee KVM | Pass,27.159s pytest window; actual compiled/native outputs agree | same run, `kvm-final.xml`, `kvm-final/guest-import-closure/` |
| Actual Linux holder composition | Pass,6.7939s | same run, `linux-probe/extern-compose-status.json` |
| Actual Linux holder in matching ftrace KVM | Trusted JIT load and export pass,8.2967s outer invocation | same run, `linux-probe/extern-kvm-status.json`, `linux-probe/extern-kvm/run/objects/loads.csv.gz` |

The committed Linux probe selects every holder of the observed source member through the existing component intake, then uses the shared exporter without invoking this boot-only body. Its retained diagnostic exporter predates gzip intake, so the first setup fails on the compressed input; ordinary-ELF preparation repairs that setup. The next actual guest clears extern lookup and loads the body as trusted, but host collection receives executable `vmlinux` instead of relocatable `native.o`. Supplying the retained matching relocatable input fixes collection, and the corrected complete probe succeeds. Both setup failures remain in the raw stage receipts. Ordinary verification still rejects the original scalar memory access; the existing trusted JIT tier succeeds with load_error0 and export_errno0. No verifier rule changes follow from this diagnostic.

Limits and conclusion: the generic native extern metadata path passes focused host and real KVM execution, including the exact `_printk` component that stopped the complete transaction. This establishes object intake and trusted JIT export, not publication or execution of the boot-only callback. The committed continuation reuses completed Source/catalog inputs while rebuilding both the linker and final packager; it avoids replaying Source solely because its new worker budget is six. The complete retry remains active. Full runtime loading/publication remains pending; no measurement or AOT-live claim is made.

## Compiler helper closure and declaration prototypes, 2026-11-05

Question: does final runtime packaging retain the compiler's complete callable closure and enough native declaration metadata for actual object loading?

Setup: the same retained Native1-derived ftrace kernel, matching optimized Source/startup units and regular global-types compiler. The complete recomposition with normalized extern sections succeeds, then the packed guest clears `_printk` and stops at `__ebpfos_scalar_computation.variable__ffs` in the `x86_platform` component. The scalar producer intentionally emits an independently described global function. The shared linker retains its real definition, but final packaging retained only locally linked dependencies and replaced this global body with a native import. This is a packaging error, not a missing Linux implementation.

The packager now retains every reachable definition in the supplied compiler product, preserving both static and global helper linkage. Actual native imports remain declarations. This relaxes the linkage restriction without adding a refusal, runtime check, wrapper or compiler-generated call. Existing host and KVM cases now contain a nonmember global scalar helper; real native/JIT execution in KVM still agrees. An initial fixture edit omitted the new call's debug location, and LLVM catches that before boot; the corrected fixture passes.

The Linux probe selects all holders of `native_calibrate_tsc` through the existing component interface. It clears the original helper error and loads the `x86_platform` programs, then reaches a separate declaration problem in `start_secondary`: the assembly trampoline `__SCT__tp_func_write_msr` has no object BTF FUNC. The shared AOT census already describes declarations lacking source DI with `describePrivateSubprogram(..., true)`. Final runtime packaging now reuses that same descriptor and native-name annotation. It describes the existing physical signature without inventing C pointee information. The existing KVM case now also supplies a native declaration without debug metadata. The corrected Linux probe completes JIT export through the existing source-BTF native boundary; no new kernel mechanism or automatic target rebinding is introduced.

| Check | Result | Evidence |
| --- | --- | --- |
| Complete extern-section recomposition and packed preparation | Pass,11027.6170s | `results/link-runtime-extern-sections-20261105/full/full-compose-status.json` |
| Complete packed runtime after extern-section repair | Missing global helper import before publication,106.6825s | same run, `full-runtime-status.json`, `full-runtime/linked/owner.stderr.gz` |
| Global helper host case | Pass,24.35s | `results/link-runtime-global-helpers-20261105/host.xml` |
| Initial global helper KVM fixture | Debug-location setup error before boot,1.79s | same run, `kvm.xml` |
| Corrected global helper KVM execution | Pass,26.90s | same run, `kvm-final.xml` |
| First Linux holder probe | Original helper error cleared; separate missing declaration prototype,31.1121s | same run, `linux-probe/extern-kvm-previous-000/extern-kvm-status.json`, `linux-probe/extern-kvm-before-prototype/` |
| Missing-DI declaration host case | Pass,12.13s | same run, `host-final.xml` |
| Missing-DI native declaration and global helper KVM execution | Pass,19.40s | same run, `kvm-native-proto.xml` |
| Corrected Linux holder composition | Pass,11.3665s | same run, `linux-probe/extern-compose-status.json` |
| Corrected Linux holder matching KVM | JIT load/export passes,17.9631s | same run, `linux-probe/extern-kvm-status.json`, `linux-probe/extern-kvm/run/objects/loads.csv.gz` |

Limits and conclusion: both observed packaging failures are repaired with shared existing mechanisms, and their focused real KVM controls pass. The Linux holder probe loads and exports bodies without invoking boot-only CPU initialization callbacks. The separate retained Native1 execution fixture compares native and JIT code inside KVM. The complete matching ftrace transaction still requires another recomposition and publication attempt; neither complete execution nor canonical Native49/AOT51 acceptance is claimed. No coverage numbers are measured or reported. MEASURE retains that work, and LIVE retains AOT live replacement.
