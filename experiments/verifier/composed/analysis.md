# E9: composed admission across main snapshots

## Latest result: 20261104T0500Z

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

### The new binding regression

Nine functions move from trusted/native-sequence rejection to an earlier binding failure: sampled `devkmsg_read`, `put_timespec64`, `copy_compat_iovec_from_user`, `blk_rq_map_user`, `environ_read`, and `futex_wait_multiple_setup`; targets `vfs_read`, `vfs_write`, and `cp_new_stat`. All fail with `Unresolved original/native extern '__ebpfos_captured_runtime_ptr_USER_PTR_MAX'; load_error=-3`. This is not progress on native-sequence verification: those bodies no longer reach that decision. Sample native-sequence first barriers fall 71 -> 65 while G binding failures rise 36 -> 42. Pointer-provenance barriers stay **31 -> 31**. No admission or target rejection reduction is attributed to a VPOINTER repair.

The captured snapshot contains KOPS commit `df0bf1db1d`, which retains runtime patch capture definitions during extraction. Its native image contains `USER_PTR_MAX` and its runtime-pointer start/stop symbols, but lacks the unresolved synthetic capture name above. This localizes the observed failure to capture/original-storage binding; it does not prove a complete repair or isolate causality with an ablation. Per-function deciding diagnostics and the nine before/after transitions are retained in `results.csv` and `config.json`. Pending G/E drafts were excluded.

The 17 prediction misses retain their previous deciding classes: 13 pointer provenance, one write authority (`blk_rq_set_mixed_merge`), one original binding (`acpi_ut_get_region_name`), one Native call contract (`btf_record_equal` -> `bcmp`), and one extent (`nr_free_zone_pages`). Each miss keeps its concrete next barrier. The remaining configured targets have 10 native-sequence, four Native-contract and four pointer-provenance barriers. Clearing one barrier is not a verified result, and an earlier binding failure does not establish that its later barriers disappeared.

### Setup, validation and cleanup

The unchanged Native49/AOT51 source cohort, sample and target selection are frozen before loads. This run freshly extracts and lowers all 271 present source bodies, packages them, and emits their BPF objects using the captured committed compiler. The frontend and units extractor are rebuilt; unchanged tool binaries and the modified LLVM 18.1.3 BPF backend archive are reused. The clean SDK snapshot includes landed nullable-result and runtime-capture mechanisms. Shared uncommitted files are not build inputs.

The native image is incrementally rebuilt from the retained Native49 Kbuild cache through a frozen overlay of committed kernel files: **291 changed/dependent objects recompiled, 725 unchanged objects reused**. Link, objtool and boot packaging complete successfully. Fresh native IR, canonical pahole 1.31 DWARF/BTF and the production original-storage encoder/completer supply the matching native storage metadata; no older BTF section is substituted. Retained UTS/build metadata may still identify the cached b9f base; the overlaid source pin and command receipts above identify the actual verifier code. This is a focused replay with a matching native image, not a full BPF image build.

Each exporter returns 1 because of actual binding failures. All five canonical root sets nevertheless join exactly to their fresh `loads.csv.gz` receipts. There are no duplicate preflight loads. An empty private verdict cache is used. Errors before a completed trusted fallback remain `pipeline_bug`, with named `unresolved_symbol` barriers; verifier rejections stay trusted. [results.csv](results.csv) appends 275 rows for this run, [curve.csv](curve.csv) records all 16 conditional curve intersections, [summary.csv](summary.csv) records the requested confusion counts, and [config.json](config.json) contains the exact snapshot, build recipes, receipts and comparison. The reproducible producer and collector are in `/workspaces/vpointer-inputs/composed-20261104T0500Z/`; raw deciding output is under `results/vpointer-composed-20261104T0500Z/`.

The comparison scope is still the predeclared `B;E;G;P;R;T;W`. `predicted_mechanisms_still_missing` means frozen requirement families outside that conditional scope; failed rows also retain included families not established by the actual load. Targets have no fabricated sample prediction. Validation covers fresh lowering/emission, native build completion, 271 real loads, complete unique joins, preserved historical rows and the before/after transition check. This commit changes experiment records only. No `tools.eval measure`, whole-class replay or function-body execution benchmark was run.

This turn reclaimed **724586496 allocated bytes**: 66076672 bytes from superseded preprocessed outputs, 138604544 bytes by atomically deduplicating 519 byte-identical immutable input files, and 519905280 bytes from finished linker/frontend/verdict-cache scratch. Named source/load inputs, actual native image, native IR, reusable object archive and raw load receipts remain. No peer or queued input was removed. These are allocation counts, not a concurrent filesystem free-space delta.

Next, continue G exact original/native storage binding (including the observed capture gap), then E enclosing-object/offset proof. Repeat E9 after landed mechanisms within the operator's two-hour cadence; use a new committed snapshot and fresh load receipts. The current G/E code remains unlanded pending its own focused tests and target-class comparison.

## Earlier snapshots (historical reports)

The following report describes the two earlier snapshots; its setup, cleanup totals and uses of "current" refer to those historical runs.

### Question and result

Do sampled functions predicted by the barrier curve really verify when landed mechanisms run together? The current snapshot again verifies **3 / 250**. Against the plan's 20-function conditional `views_and_write_scopes` prediction, the result is **3 predicted-and-passed, 17 predicted-but-failed, and 0 passed-unpredicted**. There are **0 newly verified and 0 lost verified** relative to the first E9 snapshot. Every function retains its prediction requirements, actual tier, named next barrier and raw deciding receipt in [results.csv](results.csv).

| Snapshot | Compiler main | Sample verified | Trusted | Binding failures | Predicted passed / failed / passed-unpredicted |
| --- | --- | ---: | ---: | ---: | --- |
| 20261104T004952Z | c63427644c | 3 | 211 | 36 | 3 / 17 / 0 |
| 20261104T034023Z | 9f19e7f5b | 3 | 211 | 36 | 3 / 17 / 0 |

Both use kernel `b9f8b0f3790a234ca5f596d941e75be8914ee5aa`. Native remains zero. The verified functions in both snapshots are `lpit_read_residency_count_address`, `test_ti_thread_flag`, and `is_hpet_enabled`. The first two reproduce the successful observations identified by the reachability plan; the third is one additional observed pass relative to that earlier list. This is not an attributed gain from a VPOINTER repair or a new whole-image M2 measurement.

All 21 configured paper targets again load in the trusted tier: 13 next reject native sequences, four Native memory contracts and four pointer provenance. `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg` have no definition in this retained rung-1 linked IR. Their four `not_in_configuration` rows remain explicit gaps, rather than verifier refusals, Native decisions, or admissions. The result therefore accounts for all 25 targets without claiming loads for absent definitions.

### Current setup and reuse

The refresh pins main `9f19e7f5b3da5b839a6f226855822316d2e919c0`; shared main may advance afterward. The source cohort and configuration remain the passing Native49/AOT51 inputs. The unchanged sample and target list select 275 records, including 271 existing source definitions. Production lowering passes and the census packager are unchanged since the first snapshot, so their retained `load.bc` modules are reused. No old load verdict substitutes for a current attempt.

The landed code-generation change materializes logical Boolean returns. The current frontend is rebuilt from a committed source snapshot and linked against the unchanged modified LLVM 18.1.3 BPF target archive. All 271 load modules are freshly emitted. Comparing their executable BPF sections shows seven changed bodies: `atime_needs_update`, `within_kprobe_blacklist`, `btf_record_equal`, `mas_prev_setup`, `acpi_evaluate_reference`, `vulnerable_to_rfds`, and `acpi_pci_power_manageable`. Their deciding tiers and next barrier classes are unchanged; no admission gain is inferred from changed instructions alone.

The same native kernel is reused because its pin, source configuration and rules are unchanged. Its existing production G encoder/completer derived 3436 original storage views from the actual native build's IR. The pending VPOINTER E rule and shared drafts are excluded. Current committed pool/frame preparation, export/cache and KVM transport code run from the new source snapshot. Source-frontend replay refactoring affects a different producer path and does not invalidate these unchanged packaged modules. [config.json](config.json) records the changed paths, reuse contexts, frontend build commands and exact artifacts.

Five real KVM batches offer 64, 64, 64, 64 and 15 canonical functions: **271 current load attempts**, with no duplicate preflight loads in this refresh. The first batch supplies the real route preflight. An empty private verdict cache ensures fresh loads. The first four exporters return 1 because their original/native bindings fail; the last returns 0. All planned canonical roots still have actual load CSV rows. Failures before verification retain `pipeline_bug` as their tier and `unresolved_symbol` as their named barrier; they are not changed to trusted or Native successes. The refresh took 308.92 seconds. Its raw output is under `results/vpointer-composed-20261104T034023Z/`.

The executable recipe is `/workspaces/vpointer-inputs/composed-20261104T034023Z/replay.py`, which calls existing production modules. This commit changes experiment records only. The frontend build, complete re-emission, 271 actual loads, row/receipt joins and before/after comparison provide validation; no product test or alternate verifier is added. No `tools.eval measure`, whole-class replay, full BPF image build or function-body execution benchmark was run. Admission is not a claim of workload equivalence.

### Predictions, misses and interpretation

The declared conditional scope remains `B;E;G;P;R;T;W`, selected before loads. `predicted_mechanisms_still_missing` lists requirements outside that assumed scope. It does not declare that the included capability families are complete on main. Failed rows retain `assumed_scope_families_not_established_by_load`; current implementations cover bounded members of several families. [curve.csv](curve.csv) compares these actual outcomes with each original cumulative-curve step. Those intersections are not separate ablations.

The 17 predicted misses are unchanged: 13 pointer-provenance rejections, one write-authority rejection (`blk_rq_set_mixed_merge`), one original storage binding (`acpi_ut_get_region_name`), one Native contract (`btf_record_equal` -> `bcmp`) and one enclosing extent (`nr_free_zone_pages`). The extent miss reads eight bytes at offset 3712 where `pglist_data.nr_zones` ends at 3716. Each miss has its concrete diagnostic in the CSV. Clearing one barrier remains insufficient evidence for full admission. In particular, `btf_record_equal` exposes a Native `bcmp` contract barrier outside its frozen `E;P` requirements and outside the assumed scope. `acpi_pci_link_check_possible` now exposes pointer provenance absent from its frozen `E;W` row, although P is included in the overall scope. These are named successor omissions in the per-function inventory, not just unchanged first barriers. An alternative permitted read-only provider import might clear the Native call; the present snapshot does not establish that route.

The complete sample retains 36 unresolved original/native externs, often anonymous strings such as `.str.12.20089`, and `_acpi_module_name.19054`; exporter stderr and the submitted plan identify each symbol. These are concrete G binding follow-ups, separate from VERIFY's provider-memory contracts. The next barriers also include 72 Native-call-contract and 71 native-sequence rejections. No tier or next-barrier class moved between these two snapshots.

The measured fact is three passing sample functions, not delivery of the proposed 17-percent share. Only three of the 20 freeze-scope predictions pass today. The conditional curve still assumes completed capabilities that these misses show remain partial. Retain that distinction for the paper and show the actual composed-admission table beside the forecast.

### History, cleanup and next run

The CSVs append snapshots by `run_id`: 275 per-function rows per run, 250 of them sampled functions. Filter a run before counting; repeated functions are not a larger sampled population. `summary.csv` has one row per snapshot, and `config.json` describes the latest. The first complete configuration and report remain in commit `e7dd5d4511342e874bfe2edafa325244629fd4be`. Its earlier 64-load preflight and its cleanup totals are historical and are not counted again here.

This turn reclaimed **143867904 allocated bytes**: 1544192 bytes from compressing superseded setup-failure logs, 659456 bytes from completed frontend/cache scratch, and 141664256 bytes by deduplicating 2464 byte-identical immutable source/load inputs. Atomic hard links preserve all named frozen inputs and their contents. Finished VPOINTER node-local scratch was removed after checking active references; no other lane's scratch was touched. The count is allocated storage reclaimed, not a free-space delta while peers write.

Repeat when mechanisms land, within the operator's two-hour cadence, using a new committed snapshot and fresh load receipts. Reuse unchanged inputs and the matching kernel rather than rebuilding the complete pipeline. Between runs, continue G exact original/native string-storage bindings, then E enclosing/offset proof. The pending E code remains unlanded and needs its focused checks and whole-class comparison. No persistent scheduler is introduced.
