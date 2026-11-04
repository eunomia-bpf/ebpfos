# E9: composed admission on a committed main snapshot

## Question and result

Do the sampled functions predicted by the barrier model actually verify when the landed mechanisms run together? This first E9 replay records **3 verified / 250 sampled functions**. Against the plan's `views_and_write_scopes` scope, **3 predicted-and-passed, 17 predicted-but-failed, and 0 passed-unpredicted**. The 20 predictions were declared before loads; they were not selected from the outcomes.

`lpit_read_residency_count_address` and `test_ti_thread_flag` reproduce the two previously identified successful replays. `is_hpet_enabled` is the one additional observed pass relative to that historical list. All 250 were originally trusted in Native49/AOT51, so three now pass relative to that original population. This is an observational composed snapshot, not a paired attribution of one repair or a new whole-image M2 measurement.

| Sample outcome | Functions |
| --- | ---: |
| Verified | 3 |
| Trusted after verifier rejection | 211 |
| Unresolved-symbol binding failure before verification | 36 |
| Native | 0 |
| Total | 250 |

The configured target list adds 21 actual loads, all trusted: 13 next reject native sequences, four native call contracts, and four pointer provenance. `ext4_file_read_iter`, `unix_stream_sendmsg`, `tcp_sendmsg`, and `tcp_recvmsg` have no definition in the retained rung-1 linked IR. All four remain explicit `not_in_configuration` rows, not verifier rejections, Native outcomes, or admissions. Thus the CSV accounts for all 25 requested targets while distinguishing the four configuration gaps.

## Setup and reproduction

The compiler source snapshot is main `c63427644ceed466552935008504c73badc03645`, with pinned kernel `b9f8b0f3790a234ca5f596d941e75be8914ee5aa`. Shared main advanced during the run; these are the precise tested versions, not a claim about every later commit. Compiler/runtime inputs were archived from that commit without another Git checkout. Production LLVM passes and the modified LLVM 18.1.3 BPF backend were rebuilt from that source. Source bodies are the passing Native49/AOT51 cohort's retained linked IR, selected by the unchanged 250-function sample plus the 25 paper targets.

A native test kernel was built from the landed kernel source using the matching configuration. Its compiler overlay excludes the pending VPOINTER E rule and shared drafts. The captured verifier source equals the pinned committed source. The existing production G encoder/completer derives 3436 original global storage views using this build's actual linked native IR; old-image storage facts are not substituted. No handwritten function rule, contract, selection filter, private storage copy, unchecked scalar pointer grant, weakened typed store, or ordinary-path wrapper is added.

The replay uses the production lowering stages, census packager, constant-pool/frame preparation, `tools.aot.export`, current committed guest exporter, and the real KVM verifier/JIT. Five canonical batches offer 64, 64, 64, 64, and 15 functions. A preceding 64-function load preflight is retained separately. There are **271 canonical attempts and 64 preflight attempts**; repeated preflight functions are counted once in the result table. Four batches and the preflight have exporter status 1 because binding failures remain, while every planned root still has a deciding load CSV row. The final 15-function batch has status 0. A failed exporter status is not converted into a trusted or Native success.

[config.json](config.json) names the inputs, exact versions, producer commands, kernel setup and all raw receipts. The retained executable recipe is `/workspaces/vpointer-inputs/composed-20261104/replay.py`; it calls the existing compiler and load modules. Its command is recorded in the config. Raw output is under `results/vpointer-composed-20261104/`. No `tools.eval measure`, whole-class replay, full BPF image build, or function-body execution benchmark was run for E9. These are actual load/admission results, not workload equivalence evidence.

Two initial kernel setup attempts stopped at unused Clang driver flags for a preprocessed verifier input. A direct compile control confirmed the corrected invocation before the successful resumed build. Those setup failures issued no function loads. The complete compiler build, matching source/image configuration, successful kernel build and the actual load rows supply this record's validation; this commit changes experiment records only.

## Prediction comparison and remaining barriers

[results.csv](results.csv) contains every function's original conditional requirements, predicted families outside the declared scope, actual tier, actual next barrier, and raw deciding receipt. [summary.csv](summary.csv) gives the headline comparison. [curve.csv](curve.csv) compares the same actual outcomes with every original cumulative-curve step; those rows are diagnostic intersections with one snapshot, not independent ablations.

The tested conditional scope is `B;E;G;P;R;T;W`. `predicted_mechanisms_still_missing` means requirements outside that assumed scope. It does **not** certify that each included family is complete on main. `assumed_scope_families_not_established_by_load` keeps that uncertainty explicit for failed rows. Current implementations cover bounded members of several families; counting a partial repair as full family delivery would hide precisely what E9 tests.

Of the 17 prediction misses, **13 next reject pointer provenance**, one write authority (`blk_rq_set_mixed_merge`), one original storage binding (`acpi_ut_get_region_name`), one Native contract (`btf_record_equal` -> `bcmp`), and one enclosing extent (`nr_free_zone_pages`). Each has its concrete diagnostic in the CSV. The extent miss reads eight bytes at offset 3712 where `pglist_data.nr_zones` ends at 3716. Pointer misses include nullable/untrusted input views and scalar addresses; they are not presumed solved by a family label.

Across the complete sample, 36 failures are unresolved original/native externs, often anonymous immutable strings such as `.str.12.20089`, and `_acpi_module_name.19054`. They fail binding before the verifier can decide; their tier stays `pipeline_bug` and their named next barrier is `unresolved_symbol`. The exporter stderr and plan mapping identify the exact symbol. They are not relabeled Native to shrink a rejection class. These are concrete G follow-ups, separate from VERIFY's provider-memory work. The sample also retains 72 Native-call-contract and 71 native-sequence rejections; clearing pointer/storage barriers alone does not establish their final admission.

## Interpretation and next run

The run is complete for the 250-function sample and 21 targets present in this configuration. The four missing target definitions remain a stated coverage gap. Only three of the 20 freeze-scope predictions currently pass. The result supplies no evidence that the projected 17 percent has already been reached, or that most predicted functions pass today. It also does not falsify the conditional curve under fully completed capabilities: those capabilities demonstrably remain partial. Keep the curve conditional and show the actual composed-admission table beside it.

Repeat after mechanisms land, within the operator's two-hour cadence, using a new committed source/run snapshot. Reuse unchanged canonical inputs and a matching kernel, rebuild affected compiler consumers, and retain fresh load receipts rather than presenting old verdicts as a new run. This first snapshot required a cold compiler/kernel setup; subsequent repeats should use those retained inputs. Between repeats, continue G exact original/native storage binding, especially the observed anonymous-string bindings, then E enclosing-object/offset proof. The pending bounded-read E repair is excluded from this snapshot and remains unlanded. A class repair still needs its own focused tests and whole-class comparison.

## Cleanup

Deleted **884740096 allocated bytes** this turn: 92774400 bytes of superseded diagnostic/JIT intermediates and 791965696 bytes of completed node-local build, control and tool/cache scratch. Active process references were checked first. Final image/compiler inputs, deciding raw load receipts, and a compressed kernel baseline plus controls needed by the pending E comparison remain under `/workspaces/vpointer-inputs`. No other lane's scratch was removed. The figure counts allocated bytes deleted, not a filesystem free-space delta while other lanes are writing.
