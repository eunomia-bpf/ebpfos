# E9: composed admission across main snapshots

## Current refresh: 20261104T153128Z

Committed main `87791be510eb3784f8783045690a5e2be325ec53` after VPOINTER source-contract repair
`87791be510` verifies **3 / 250** sample functions.
The unchanged frozen prediction gives **3 predicted-and-passed,
17 predicted-but-failed, and 0 passed-unpredicted**.
Newly verified versus the previous E9: **0**; lost verified: **0**.
The prediction scope and requirement sets were not changed to fit these results.

| Actual sample outcome | Previous 20261104T084707Z | Current 20261104T153128Z |
| --- | ---: | ---: |
| Verified | 3 | 3 |
| Trusted | 218 | 245 |
| Binding failure | 29 | 2 |
| Pointer-provenance next barrier | 32 | 38 |

Newly verified names: `[]`. Lost verified names: `[]`.
There are 30 tier/next-barrier-class transitions;
the complete per-function tiers, deciding diagnostics and raw load receipt are
in [results.csv](results.csv), and transitions are retained in [config.json](config.json).
[summary.csv](summary.csv) and [curve.csv](curve.csv) append this run's confusion
counts without rewriting previous rows.

### Source-contract result and current 49 origins

The matched production replay accompanying the landed source-contract code
established **7 -> 6** next pointer-provenance failures on the selected 49 roots,
verified **0 -> 0**. `regs_bounds_sanity_check_branches` cleared its nullable
entry arithmetic and next reached `reg_bounds_sanity_check`'s complete native
memory-contract requirement. Earlier production barriers masked 42 roots;
their historical A3 sites were not claimed cleared. The matched report is
[the source-argument experiment](../2026-11-04-source-arguments/analysis.md).

This composed E9 includes those same 49 names: current tiers are `{'trusted': 49}`
and next barriers are `{'native_sequence': 13, 'native_call_contract': 29, 'pointer_provenance': 6, 'btf_metadata': 1}`. A change in which barrier is
seen first is not proof that a later barrier is cleared. No stopped VERIFY
barrier-removal experiment or diagnostic switch was run, extended or repeated.
Its four preserved records remain unchanged.

### Setup, validation and limits

All 275 selected rows are joined to the frozen 250-function sample and the
25 paper targets. There are **271 actual canonical KVM load attempts**,
with no duplicated preflight loads; targets absent from Native49 remain
`not_in_configuration`: `['ext4_file_read_iter', 'unix_stream_sendmsg', 'tcp_sendmsg', 'tcp_recvmsg']`. Native applies only to
actual compiler/JIT emission failures; verifier rejection remains trusted.

The source snapshot excludes shared uncommitted drafts. Seven changed compiler
consumers were rebuilt from committed main, including ABI and subprogram
consumers absent from the shorter preceding refresh recipe. Fresh extraction
uses the landed source-contract summaries. All available roots are freshly
lowered, packaged, emitted and loaded. The matching custom BPF frontend is
unchanged from the source-contract run. The Native49 kernel pin remains
`1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, with the matched original native ELF/BTF
and its seven real physical runtime-capture allocations; no kernel rebuild
was needed. Exact commands and raw receipts are in config.json.

This E9 was triggered by own landed code and began more than six hours after
the previous E9 finished at 09:13 UTC. The maintainer's six-hour rule overrides
the older two-hour wording in the paper plan. Each KVM batch checks available
memory. No whole-class run, whole-image measurement or `tools.eval measure`
was performed. This is selected verifier/load evidence, not Linux root-body
execution, equivalence or performance evidence. Families inside the frozen
prediction scope remain conditional hypotheses, not claims of completion.

Cleanup reclaimed **118140928 allocated bytes** of
completed own rebuildable outputs; exact paths and accounting are in config.json.
No peer scratch or inputs were removed. Next continue source argument-contract
propagation for the remaining parameter origins, then the typed-field group.
Further E9 runs require another own code landing and the six-hour interval.

## Current refresh: 20261104T084707Z

Committed main `a2ea613b9c73fb60f3ee7e291eebfd658160c3f4` with matched kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9` verifies **3 / 250** sampled functions. The frozen conditional prediction yields **3 predicted-and-passed, 17 predicted-but-failed, 0 passed-unpredicted**. Relative to 20261104T080446Z, newly verified **0**, lost verified **0**, and **0 tier/next-barrier-class transitions**. [results.csv](results.csv) records each frozen requirement set, predicted mechanisms still missing, actual tier and concrete deciding barrier; [curve.csv](curve.csv) and [summary.csv](summary.csv) retain all previous runs.

| Outcome | Previous 20261104T080446Z | Current 20261104T084707Z |
| --- | ---: | ---: |
| Sample verified | 3 | 3 |
| Sample trusted | 218 | 218 |
| Sample binding failure | 29 | 29 |
| Predicted-and-passed | 3 | 3 |
| Predicted-but-failed | 17 | 17 |
| Passed-unpredicted | 0 | 0 |

There are **271 fresh canonical KVM load attempts**, with no duplicated preflight loads. Actual sample tiers are `{'pipeline_bug': 29, 'trusted': 218, 'verified': 3}`; target tiers are `{'trusted': 21, 'not_in_configuration': 4}`. Target trusted next barriers are `{'native_sequence': 13, 'pointer_provenance': 4, 'native_call_contract': 4}`. The four absent Native49 source definitions retain `not_in_configuration`, with no load claimed. Native is used only for actual backend emission failures, never to clear a verifier rejection. Binding failures retain `pipeline_bug` rather than a fictitious successful trusted fallback.

Sample G binding is **29 -> 29**, pointer provenance **32 -> 32**, memory bounds **4 -> 4**, and offset bounds **3 -> 3**. Newly verified names: `[]`; lost verified names: `[]`. Concrete successor transitions are recorded below and in [config.json](config.json).

There are no tier/next-barrier-class transitions; the concrete deciding diagnostics are also unchanged.

### Setup and limits

The new landed typed callback-owner repair is included. The frontend and `types.so` header consumer are rebuilt from the captured committed SDK, sequentially. All 271 available bodies are freshly lowered, packaged and emitted before loading five new batches. Final load modules identical to the preceding snapshot: **271 / 271**; emission and actual loads still run anew. All 271 emitted objects are also byte-identical to the preceding run, so this snapshot changes none of the selected final bodies. The unchanged units binary and immutable extraction use the same passing Native49 cohort. Shared uncommitted G/E and peer drafts are excluded.

The kernel pin is unchanged, so the matched image and final source-derived BTF from the preceding reconstruction are reused, with all seven original physical runtime-capture allocations. Native preparation originates at main `ac4bcf30723f2dbb78187c4185fb372d68b7ac59`, kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`. No kernel rebuild or whole-class run is performed. Native provenance, exact compiler/export commands, raw load receipts and build logs are in [config.json](config.json). The previous OOM is historical and does not establish an interruption of this run.

The comparison scope remains the predeclared `B;E;G;P;R;T;W`, with 20 conditional predictions; requirement sets and scope were not adjusted to fit outcomes. Failed rows retain assumed-scope obligations not established by the load. A family being present does not prove it complete. Every prediction miss retains its actual next barrier, including unmodelled successors. These are selected admission outcomes, not whole-image M2 coverage, execution equivalence or performance evidence. No `tools.eval measure` is run.

Validation joins all 275 unique rows to the frozen 250 names and 25 plan targets, preserves predictions, and checks each offered root against a fresh raw KVM load row. The private verdict cache starts empty. The frontend build waits for at least 12 GB available before starting, and each KVM batch checks memory again. No peer job, scratch or shared draft is removed.

This turn reclaimed **483098624 allocated bytes** from completed owned generated Python caches, identical immutable input deduplication and finished private frontend/verdict-cache scratch. Current input paths, final images, native caches and raw receipts remain available. Full cleanup receipt: `/workspaces/vpointer-inputs/composed-20261104T084707Z/cleanup.json`. Raw loads: `results/vpointer-composed-20261104T084707Z/`.

Next continue G exact original/native storage binding, then E enclosing extents and offset bounds. Refresh E9 when another mechanism lands, within the maintainer's cadence. This landed step changes only the five composed experiment records.


## Previous refresh: 20261104T080446Z

Current committed compiler/export main `67e3df9f5e87aedc8338f26e35e77ea96aec1632`, with unchanged matched kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, again verifies **3 / 250** sampled functions. The unchanged 20-function conditional prediction yields **3 predicted-and-passed, 17 predicted-but-failed, 0 passed-unpredicted**. Newly verified **0**, lost verified **0**, and **0 tier/next-barrier-class transitions** relative to the preceding matched replay. All 275 rows retain their predicted requirement sets, actual tier, concrete deciding barrier and raw receipt in [results.csv](results.csv).

| Outcome | Previous 20261104T060612Z | Current 20261104T080446Z |
| --- | ---: | ---: |
| Sample verified | 3 | 3 |
| Sample trusted | 218 | 218 |
| Sample binding failure | 29 | 29 |
| Predicted-and-passed / predicted-but-failed / passed-unpredicted | 3 / 17 / 0 | 3 / 17 / 0 |
| Target trusted | 21 | 21 |
| Target absent from Native49 | 4 | 4 |

There are **271 new canonical KVM load attempts** in five batches of 64, 64, 64, 64 and 15, with no duplicated preflight loads. Native remains zero. `lpit_read_residency_count_address`, `test_ti_thread_flag`, and `is_hpet_enabled` are still the verified sample functions. All 21 configured paper targets remain trusted, with 13 native-sequence, four Native-contract and four pointer-provenance next barriers. `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg` remain absent source definitions; no load is claimed for them.

The 17 predicted misses are unchanged: 13 pointer provenance, one write authority (`blk_rq_set_mixed_merge`), one binding (`acpi_ut_get_region_name`), one Native contract (`btf_record_equal` -> `bcmp`), and one extent (`nr_free_zone_pages`). Sample binding failures remain **29 -> 29**, pointer provenance **32 -> 32**, memory bounds **4 -> 4**, and offset bounds **3 -> 3**. No new mechanism gain is inferred from rebuilding or re-emitting. The conditional `B;E;G;P;R;T;W` prediction still assumes partial families are sufficient; only 3 of its 20 predictions pass. [curve.csv](curve.csv) appends all 16 conditional intersections and [summary.csv](summary.csv) the confusion counts. Targets have no invented sample predictions.

### Setup and validation

The changed callback contract frontend and its `image_nonnull_contracts.h` consumer `types.so` are rebuilt from captured committed files. All 271 bodies are freshly lowered, packaged and emitted with current code. The successful final `load.bc` modules are byte-identical to the prior snapshot for all 271 functions; the callback descriptions are applied later by the current frontend. This check does not substitute for the actual new loads. Unchanged source extraction is reused from the same frozen Native49 source and unchanged units binary; other unchanged compiler binaries are reused. Current pool preparation and export changes run from the captured SDK. Shared uncommitted code is excluded.

The kernel pin and Native49 configuration are unchanged. The previous fully matched native image, its final source-derived BTF and all **seven** real runtime-capture allocations are reused; no kernel rebuild is needed. Its project source provenance is main `ac4bcf30723f2dbb78187c4185fb372d68b7ac59`, kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`. The preceding report's production native preparation and earlier reconstruction correction still apply. [config.json](config.json) records compiler changes, reused inputs, exact native provenance, command arguments and all load receipts.

The container was OOM-killed at **2026-11-04 08:13:28 UTC** and automatically restarted at 08:13:29, killing the initial frontend/replay processes before any canonical load. Persistent markers showed no completed frontend link and no completed replay. After the existing environment recovered, memory showed 27 GB available; only this workstream's compiler and replay were resumed from the same snapshot, sample, predictions and matched image. The resumed compilation and all five load batches completed. The interruption is retained separately in `interruption.json`; it is not classified as Native, trusted, verifier rejection or verified. No Workspace, credential or service mutation was made.

The first four exporters return 1 due to recorded binding failures; the last returns 0. Each offered root joins exactly to its fresh load row. Binding failures retain `pipeline_bug` rather than being called trusted or Native. Validation covers frozen sample membership and requirement sets, current frontend/type-pass builds, complete source lowering and re-emission, all 271 raw KVM load receipts, unique 275-row joins and the unchanged tier/barrier comparison. The private verdict cache starts empty. This is admission evidence, not execution-equivalence or workload-performance evidence. No `tools.eval measure` or whole-class replay was run.

The producer and collector remain under `/workspaces/vpointer-inputs/composed-20261104T080446Z/`; raw deciding output is under `results/vpointer-composed-20261104T080446Z/`. This turn reclaimed **410918912 allocated bytes** from completed generated dependency files, byte-identical immutable module deduplication and finished private frontend/verdict-cache scratch. The automatic deletion of container-local storage during OOM recovery is **not** counted. All per-function source/load input paths, final images, archives and raw receipts are preserved; no peer scratch was removed.

Next continue G exact original/native storage binding, then E enclosing extents and offset bounds, and repeat E9 after landed mechanisms within the maintainer's cadence. The G promoted-static binding site is still excluded by LLVM local linkage despite a source-local declaration; committed coordination assigns VERIFY provider contracts elsewhere. This report changes only the composed experiment records; pending G/E code remains unlanded.


## Previous matched replay: 20261104T060612Z

Committed main `ac4bcf30723f2dbb78187c4185fb372d68b7ac59` with kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9` verifies **3 / 250** sampled functions. The frozen 20-function conditional prediction again gives **3 predicted-and-passed, 17 predicted-but-failed, and 0 passed-unpredicted**. Newly verified **0**, lost verified **0**. There are **271 canonical KVM load attempts**, covering every available source definition among the 250 sample functions and 25 paper targets. All 21 configured targets load trusted; four remain explicitly absent from Native49. Native remains zero.

| Outcome | Previous 20261104T0500Z | Current 20261104T060612Z |
| --- | ---: | ---: |
| Sample verified | 3 | 3 |
| Sample trusted | 205 | 218 |
| Sample original/native binding failure | 42 | 29 |
| Predicted-and-passed | 3 | 3 |
| Predicted-but-failed | 17 | 17 |
| Passed-unpredicted | 0 | 0 |
| Target trusted | 18 | 21 |
| Target binding failure | 3 | 0 |
| Target absent from source configuration | 4 | 4 |

The passing sample functions remain `lpit_read_residency_count_address`, `test_ti_thread_flag`, and `is_hpet_enabled`. The missing targets remain `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg`. A missing definition is neither a Native decision nor an admission.

### Correction to the earlier binding-regression interpretation

I omitted the existing production native preparation pass from the earlier reconstructed images. The retained Native49 `native.o` has seven boot runtime-capture allocations; the prior reconstructed image lacked them. Once landed units extraction preserved those source definitions, six sampled functions and three targets consequently exposed the missing `__ebpfos_captured_runtime_ptr_USER_PTR_MAX`. That was a reconstruction mismatch, **not a demonstrated regression in current main**. The earlier rows and receipts remain historical observations; they are not a matched causal ablation of KOPS.

This reconstruction runs the committed `whole_kernel/native_linkage_names.cpp` pass at full LTO, including its boot-capture preparation, and its `NativeSource` callback records the actual final source IR through `EBPFOS_NATIVE_SOURCE_IR`. All seven capture names now match the retained Native49 object exactly: **7 present, 0 missing, 0 additional**. The existing runtime-capture fixture also passes a focused native link check. Actual allocation, canonical fresh BTF and original/native storage binding are used; no old BTF substitution, function-specific alias, copied literal buffer, or byte-only identity shortcut is introduced.

### Successor barriers after binding

Thirteen sample functions move from binding failure to trusted rejection. Five of the six runtime-capture samples next reject a native sequence: `devkmsg_read`, `put_timespec64`, `copy_compat_iovec_from_user`, `environ_read`, and `futex_wait_multiple_setup`. `blk_rq_map_user` instead reaches `blk_rq_map_user_iov` and next lacks a complete Native memory contract. The three restored targets, `vfs_read`, `vfs_write`, and `cp_new_stat`, next reject native sequences.

Seven earlier string-binding failures also reach the verifier:

| Function | Actual next barrier |
| --- | --- |
| `arch_early_irq_init` | native sequence |
| `__sysvec_apic_timer_interrupt` | missing kernel-function BTF prototype |
| `trace_raw_output_vector_free_moved` | complete Native contract for `trace_raw_output_prep` |
| `intel_microcode_sanity_check` | complete Native contract for `vprintk_emit` |
| `taa_update_mitigation` | pointer-store field authority |
| `regs_bounds_sanity_check_branches` | pointer arithmetic on `mem_or_null` before a null check |
| `amd_e400_c1e_apic_setup` | native sequence |

Compared with the earlier 20261104T034023Z snapshot, sample binding failures fall **36 -> 29**, with those seven tier changes and `blk_rq_map_user` changing its next barrier from native sequence to Native contract. Compared with the immediately preceding mismatched snapshot, they fall **42 -> 29**. These are composed outcomes with corrected native inputs and newer committed code; they do not isolate a new VPOINTER mechanism or establish that every later barrier has cleared.

Current sample first barriers include 75 Native contracts, 72 native sequences, 32 pointer-provenance, 8 field-authority and 8 BTF-prototype rejections. Pointer provenance rises **31 -> 32** because binding exposes the null-pointer-arithmetic rejection above. The 17 predicted misses retain their earlier deciding classes: 13 pointer provenance, one write authority (`blk_rq_set_mixed_merge`), one binding (`acpi_ut_get_region_name`), one Native contract (`btf_record_equal` -> `bcmp`), and one extent (`nr_free_zone_pages`). Configured targets have 13 native-sequence, four Native-contract and four pointer-provenance barriers. Each concrete diagnostic, tier and deciding raw receipt is retained per function in [results.csv](results.csv).

### Setup, validation and limits

The passing Native49/AOT51 configuration, 250-function sample, 25 targets and conditional `B;E;G;P;R;T;W` comparison scope remain frozen before loads. Requirements outside that conditional scope are `predicted_mechanisms_still_missing`; included families not established by a failed load remain explicit in their separate field. No full-family delivery is inferred. Targets receive no fabricated sample predictions. [curve.csv](curve.csv) records the 16 conditional intersections, [summary.csv](summary.csv) the requested confusion counts, and [config.json](config.json) the exact snapshot, build, native-input correction, load receipts and before/after transitions.

All 271 bodies are freshly extracted, lowered, packaged and emitted using captured committed sources. The changed frontend is rebuilt against the unchanged modified LLVM 18.1.3 BPF backend; unchanged units and lowering binaries are reused. Shared uncommitted G/E and peer drafts are excluded. The matching native build recompiles **935 dependency objects and reuses 81** from the retained Native49 Kbuild cache, then runs production full-LTO preparation, final native IR capture, objtool, canonical pahole 1.31, global-storage completion and Linux boot packaging. PLT remains disabled in this unchanged configuration. This is a selected-function eBPF replay with a matching native control, not a complete eBPF image build.

Five real KVM batches offer 64, 64, 64, 64 and 15 unique roots, with no duplicate preflight loads. Their exporter return codes are 1, 1, 1, 1 and 0; binding failures account for the nonzero batch returns and remain `pipeline_bug`, not trusted or Native successes. All offered roots join exactly to fresh canonical load rows. The private verdict cache begins empty. Validation covers the focused native-capture link check, all seven physical capture allocations, native build completion, 271 successful emissions, 271 actual load attempts, frozen sample membership, unique joins, nonempty deciding diagnostics and comparison with both prior snapshots. Admission does not claim execution equivalence or workload performance. No `tools.eval measure` or whole-class replay was run.

The producer and collector are retained under `/workspaces/vpointer-inputs/composed-20261104T060612Z/`; raw deciding output is under `results/vpointer-composed-20261104T060612Z/`. The reusable native object archive retains the expensive build inputs. This turn reclaimed **1362604032 allocated bytes** from superseded packaging outputs, completed linker/frontend/verdict-cache scratch, compression of an older generated native IR, and byte-identical immutable input deduplication. All per-function source/load paths, current native IR, final images, active inputs, reusable archives and raw deciding receipts remain; no peer scratch was removed. These are reclaimed allocations, not a concurrent free-space delta.

Only **3 of 20** conditional predictions actually pass. The result still fails the proposed scope-sufficiency expectation and must accompany the forecast in the paper. Next continue G exact original/native binding, then E enclosing-object and offset proof, and repeat E9 after landed mechanisms within the maintainer's cadence. G/E drafts remain unlanded; this commit changes experiment records only.

## Earlier snapshot reports

The following reports retain their original observations and setup. Their descriptions of the prior missing runtime-capture allocation must be read with the reconstruction correction above.

### Latest result: 20261104T0500Z

On committed main `150b39abdc8e53131a166b97c502bfb0dbdb2896`, with kernel pin `e8dbdd6d180c4615f527dd60e62eaa2cadc47967`, **3 / 250 sample functions verify**, unchanged from the preceding replay. The frozen 20-function conditional prediction gives **3 predicted-and-passed, 17 predicted-but-failed, and 0 passed-unpredicted**. Newly verified: **0**; lost verified: **0**. This is a composed admission observation, not a whole-image M2 measurement or evidence that every predicted mechanism family is complete.

| Outcome | Previous 20261104T034023Z | Current 20261104T0500Z |
| --- | ---: | ---: |
| Sample verified | 3 | 3 |
| Sample trusted | 211 | 205 |
| Sample pipeline binding failure | 36 | 42 |
| Predicted-and-passed | 3 | 3 |
| Predicted-but-failed | 17 | 17 |
| Passed-unpredicted | 0 | 0 |
| Configured target trusted | 21 | 18 |
| Configured target pipeline binding failure | 0 | 3 |
| Target absent from Native49 source | 4 | 4 |

All **271 available definitions received canonical load attempts**, in five real KVM batches of 64, 64, 64, 64 and 15. The record includes all 250 sampled functions and 25 targets. Native remains zero. The three verified functions are still `lpit_read_residency_count_address`, `test_ti_thread_flag`, and `is_hpet_enabled`. The four absent targets remain `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg`; no load is claimed for them.

#### The new binding regression

Nine functions move from trusted/native-sequence rejection to an earlier binding failure: sampled `devkmsg_read`, `put_timespec64`, `copy_compat_iovec_from_user`, `blk_rq_map_user`, `environ_read`, and `futex_wait_multiple_setup`; targets `vfs_read`, `vfs_write`, and `cp_new_stat`. All fail with `Unresolved original/native extern '__ebpfos_captured_runtime_ptr_USER_PTR_MAX'; load_error=-3`. This is not progress on native-sequence verification: those bodies no longer reach that decision. Sample native-sequence first barriers fall 71 -> 65 while G binding failures rise 36 -> 42. Pointer-provenance barriers stay **31 -> 31**. No admission or target rejection reduction is attributed to a VPOINTER repair.

The captured snapshot contains KOPS commit `df0bf1db1d`, which retains runtime patch capture definitions during extraction. Its native image contains `USER_PTR_MAX` and its runtime-pointer start/stop symbols, but lacks the unresolved synthetic capture name above. This localizes the observed failure to capture/original-storage binding; it does not prove a complete repair or isolate causality with an ablation. Per-function deciding diagnostics and the nine before/after transitions are retained in `results.csv` and `config.json`. Pending G/E drafts were excluded.

The 17 prediction misses retain their previous deciding classes: 13 pointer provenance, one write authority (`blk_rq_set_mixed_merge`), one original binding (`acpi_ut_get_region_name`), one Native call contract (`btf_record_equal` -> `bcmp`), and one extent (`nr_free_zone_pages`). Each miss keeps its concrete next barrier. The remaining configured targets have 10 native-sequence, four Native-contract and four pointer-provenance barriers. Clearing one barrier is not a verified result, and an earlier binding failure does not establish that its later barriers disappeared.

#### Setup, validation and cleanup

The unchanged Native49/AOT51 source cohort, sample and target selection are frozen before loads. This run freshly extracts and lowers all 271 present source bodies, packages them, and emits their BPF objects using the captured committed compiler. The frontend and units extractor are rebuilt; unchanged tool binaries and the modified LLVM 18.1.3 BPF backend archive are reused. The clean SDK snapshot includes landed nullable-result and runtime-capture mechanisms. Shared uncommitted files are not build inputs.

The native image is incrementally rebuilt from the retained Native49 Kbuild cache through a frozen overlay of committed kernel files: **291 changed/dependent objects recompiled, 725 unchanged objects reused**. Link, objtool and boot packaging complete successfully. Fresh native IR, canonical pahole 1.31 DWARF/BTF and the production original-storage encoder/completer supply the matching native storage metadata; no older BTF section is substituted. Retained UTS/build metadata may still identify the cached b9f base; the overlaid source pin and command receipts above identify the actual verifier code. This is a focused replay with a matching native image, not a full BPF image build.

Each exporter returns 1 because of actual binding failures. All five canonical root sets nevertheless join exactly to their fresh `loads.csv.gz` receipts. There are no duplicate preflight loads. An empty private verdict cache is used. Errors before a completed trusted fallback remain `pipeline_bug`, with named `unresolved_symbol` barriers; verifier rejections stay trusted. [results.csv](results.csv) appends 275 rows for this run, [curve.csv](curve.csv) records all 16 conditional curve intersections, [summary.csv](summary.csv) records the requested confusion counts, and [config.json](config.json) contains the exact snapshot, build recipes, receipts and comparison. The reproducible producer and collector are in `/workspaces/vpointer-inputs/composed-20261104T0500Z/`; raw deciding output is under `results/vpointer-composed-20261104T0500Z/`.

The comparison scope is still the predeclared `B;E;G;P;R;T;W`. `predicted_mechanisms_still_missing` means frozen requirement families outside that conditional scope; failed rows also retain included families not established by the actual load. Targets have no fabricated sample prediction. Validation covers fresh lowering/emission, native build completion, 271 real loads, complete unique joins, preserved historical rows and the before/after transition check. This commit changes experiment records only. No `tools.eval measure`, whole-class replay or function-body execution benchmark was run.

This turn reclaimed **724586496 allocated bytes**: 66076672 bytes from superseded preprocessed outputs, 138604544 bytes by atomically deduplicating 519 byte-identical immutable input files, and 519905280 bytes from finished linker/frontend/verdict-cache scratch. Named source/load inputs, actual native image, native IR, reusable object archive and raw load receipts remain. No peer or queued input was removed. These are allocation counts, not a concurrent filesystem free-space delta.

Next, continue G exact original/native storage binding (including the observed capture gap), then E enclosing-object/offset proof. Repeat E9 after landed mechanisms within the maintainer's two-hour cadence; use a new committed snapshot and fresh load receipts. The current G/E code remains unlanded pending its own focused tests and target-class comparison.

### Earlier snapshots (historical reports)

The following report describes the two earlier snapshots; its setup, cleanup totals and uses of "current" refer to those historical runs.

#### Question and result

Do sampled functions predicted by the barrier curve really verify when landed mechanisms run together? The current snapshot again verifies **3 / 250**. Against the plan's 20-function conditional `views_and_write_scopes` prediction, the result is **3 predicted-and-passed, 17 predicted-but-failed, and 0 passed-unpredicted**. There are **0 newly verified and 0 lost verified** relative to the first E9 snapshot. Every function retains its prediction requirements, actual tier, named next barrier and raw deciding receipt in [results.csv](results.csv).

| Snapshot | Compiler main | Sample verified | Trusted | Binding failures | Predicted passed / failed / passed-unpredicted |
| --- | --- | ---: | ---: | ---: | --- |
| 20261104T004952Z | c63427644c | 3 | 211 | 36 | 3 / 17 / 0 |
| 20261104T034023Z | 9f19e7f5b | 3 | 211 | 36 | 3 / 17 / 0 |

Both use kernel `b9f8b0f3790a234ca5f596d941e75be8914ee5aa`. Native remains zero. The verified functions in both snapshots are `lpit_read_residency_count_address`, `test_ti_thread_flag`, and `is_hpet_enabled`. The first two reproduce the successful observations identified by the reachability plan; the third is one additional observed pass relative to that earlier list. This is not an attributed gain from a VPOINTER repair or a new whole-image M2 measurement.

All 21 configured paper targets again load in the trusted tier: 13 next reject native sequences, four Native memory contracts and four pointer provenance. `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg` have no definition in this retained rung-1 linked IR. Their four `not_in_configuration` rows remain explicit gaps, rather than verifier refusals, Native decisions, or admissions. The result therefore accounts for all 25 targets without claiming loads for absent definitions.

#### Current setup and reuse

The refresh pins main `9f19e7f5b3da5b839a6f226855822316d2e919c0`; shared main may advance afterward. The source cohort and configuration remain the passing Native49/AOT51 inputs. The unchanged sample and target list select 275 records, including 271 existing source definitions. Production lowering passes and the census packager are unchanged since the first snapshot, so their retained `load.bc` modules are reused. No old load verdict substitutes for a current attempt.

The landed code-generation change materializes logical Boolean returns. The current frontend is rebuilt from a committed source snapshot and linked against the unchanged modified LLVM 18.1.3 BPF target archive. All 271 load modules are freshly emitted. Comparing their executable BPF sections shows seven changed bodies: `atime_needs_update`, `within_kprobe_blacklist`, `btf_record_equal`, `mas_prev_setup`, `acpi_evaluate_reference`, `vulnerable_to_rfds`, and `acpi_pci_power_manageable`. Their deciding tiers and next barrier classes are unchanged; no admission gain is inferred from changed instructions alone.

The same native kernel is reused because its pin, source configuration and rules are unchanged. Its existing production G encoder/completer derived 3436 original storage views from the actual native build's IR. The pending VPOINTER E rule and shared drafts are excluded. Current committed pool/frame preparation, export/cache and KVM transport code run from the new source snapshot. Source-frontend replay refactoring affects a different producer path and does not invalidate these unchanged packaged modules. [config.json](config.json) records the changed paths, reuse contexts, frontend build commands and exact artifacts.

Five real KVM batches offer 64, 64, 64, 64 and 15 canonical functions: **271 current load attempts**, with no duplicate preflight loads in this refresh. The first batch supplies the real route preflight. An empty private verdict cache ensures fresh loads. The first four exporters return 1 because their original/native bindings fail; the last returns 0. All planned canonical roots still have actual load CSV rows. Failures before verification retain `pipeline_bug` as their tier and `unresolved_symbol` as their named barrier; they are not changed to trusted or Native successes. The refresh took 308.92 seconds. Its raw output is under `results/vpointer-composed-20261104T034023Z/`.

The executable recipe is `/workspaces/vpointer-inputs/composed-20261104T034023Z/replay.py`, which calls existing production modules. This commit changes experiment records only. The frontend build, complete re-emission, 271 actual loads, row/receipt joins and before/after comparison provide validation; no product test or alternate verifier is added. No `tools.eval measure`, whole-class replay, full BPF image build or function-body execution benchmark was run. Admission is not a claim of workload equivalence.

#### Predictions, misses and interpretation

The declared conditional scope remains `B;E;G;P;R;T;W`, selected before loads. `predicted_mechanisms_still_missing` lists requirements outside that assumed scope. It does not declare that the included capability families are complete on main. Failed rows retain `assumed_scope_families_not_established_by_load`; current implementations cover bounded members of several families. [curve.csv](curve.csv) compares these actual outcomes with each original cumulative-curve step. Those intersections are not separate ablations.

The 17 predicted misses are unchanged: 13 pointer-provenance rejections, one write-authority rejection (`blk_rq_set_mixed_merge`), one original storage binding (`acpi_ut_get_region_name`), one Native contract (`btf_record_equal` -> `bcmp`) and one enclosing extent (`nr_free_zone_pages`). The extent miss reads eight bytes at offset 3712 where `pglist_data.nr_zones` ends at 3716. Each miss has its concrete diagnostic in the CSV. Clearing one barrier remains insufficient evidence for full admission. In particular, `btf_record_equal` exposes a Native `bcmp` contract barrier outside its frozen `E;P` requirements and outside the assumed scope. `acpi_pci_link_check_possible` now exposes pointer provenance absent from its frozen `E;W` row, although P is included in the overall scope. These are named successor omissions in the per-function inventory, not just unchanged first barriers. An alternative permitted read-only provider import might clear the Native call; the present snapshot does not establish that route.

The complete sample retains 36 unresolved original/native externs, often anonymous strings such as `.str.12.20089`, and `_acpi_module_name.19054`; exporter stderr and the submitted plan identify each symbol. These are concrete G binding follow-ups, separate from VERIFY's provider-memory contracts. The next barriers also include 72 Native-call-contract and 71 native-sequence rejections. No tier or next-barrier class moved between these two snapshots.

The measured fact is three passing sample functions, not delivery of the proposed 17-percent share. Only three of the 20 freeze-scope predictions pass today. The conditional curve still assumes completed capabilities that these misses show remain partial. Retain that distinction for the paper and show the actual composed-admission table beside the forecast.

#### History, cleanup and next run

The CSVs append snapshots by `run_id`: 275 per-function rows per run, 250 of them sampled functions. Filter a run before counting; repeated functions are not a larger sampled population. `summary.csv` has one row per snapshot, and `config.json` describes the latest. The first complete configuration and report remain in commit `e7dd5d4511342e874bfe2edafa325244629fd4be`. Its earlier 64-load preflight and its cleanup totals are historical and are not counted again here.

This turn reclaimed **143867904 allocated bytes**: 1544192 bytes from compressing superseded setup-failure logs, 659456 bytes from completed frontend/cache scratch, and 141664256 bytes by deduplicating 2464 byte-identical immutable source/load inputs. Atomic hard links preserve all named frozen inputs and their contents. Finished VPOINTER node-local scratch was removed after checking active references; no other workstream's scratch was touched. The count is allocated storage reclaimed, not a free-space delta while peers write.

Repeat when mechanisms land, within the maintainer's two-hour cadence, using a new committed snapshot and fresh load receipts. Reuse unchanged inputs and the matching kernel rather than rebuilding the complete pipeline. Between runs, continue G exact original/native string-storage bindings, then E enclosing/offset proof. The pending E code remains unlanded and needs its focused checks and whole-class comparison. No persistent scheduler is introduced.
