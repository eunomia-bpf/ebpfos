# W frontier: discard storage predicates with no admission effect

## Question

Can recognizing top-level numeric unions or complete zero-byte source members clear the remaining original write-scope barriers? This is a supporting constructor investigation for E6, which asks whether admission separates bugs from fixes in real Linux code. Admission catches modeled bugs, not malice.

## Setup and candidates

The compiler is captured main 6b3831b644bfdf71345d126375951d0608fcf8cb; the committed kernel-header revision is in config.json and raw source.json. The class uses fixed Native49/AOT51; E6 uses fixed Native48 in validator-current. These are current-main-at-capture compiler comparisons on stated fixed kernels, not a latest-main kernel composition or whole-image verified share. No tools.eval measure runs.

The first candidate adds a union kind to byteMemoryExtent's existing numeric source gate. The complete module's direct-formal inventory changes zero requirements, so this candidate is discarded without verifier credit or a guest run.

Revision1 instead reuses the existing emptySourceRecordMember predicate in numericSequenceStorage and unownedRecordRepresentation. Two inserted lines skip only complete zero-byte members already proved unqualified, annotation-safe and inside the containing record. Every nonempty member and the existing closed-use, caller, field, stored-value, provenance and lifetime checks remain. No ABI implementation, verifier/JIT relaxation, function/type exception, runtime instruction, budget, new unsafe fixture or model request is added.

The source inventory probes every defined function's direct formals with the existing writableByteExtent(...,completeView=true) and strict nominal-writer predicates. Eight roots change the complete-view byte query from0 to16; all eight already have nominal writer=true before and after. All eight, the five residual W roots and all77 previous verified roots form90 unique roots. This is a conservative direct-formal class, not enumeration of recovered-local-only effects.

Both arms freshly extract, compile, package and load every selected root using existing units, compile_source, census, original-source field authority, prepare and verified-tier KVM export. The same Native49 reader-body import, matching CPU features and exporter are held fixed. Original authority comes from the full original source, never replacement proposals. The first guest contains both versions of all eight affected roots; all180 class loads complete.

E6 freshly retries all206 retained C versions of103 real fixes per arm using the existing run.py --real-fixes --source-c --source-constants route. Each arm compiles all97 original Native bodies, then derives authority from those bodies and97 original lowerings. All194 inputs remain; no proposed body supplies original authority. The effects checker is common. Each arm offers183 actual benchmark loads and two existing positive loader controls outside the103 denominator. Four unchanged upstream negatives are loaded on Native48 and never executed.

Exact controllers and commands are archived under results/uc2/w-scope-08/control-scripts. Guest transcripts, actual package objects, compiler rows and authority tables remain under that raw root and results/uc2/w-empty-08-e6-{before,after}. Reusable C/IR inputs are under /workspaces/uc2-inputs. No changed body executes or publishes.

## Results

| Selected source class /90 | Before | Candidate |
| --- | ---: | ---: |
| Actual verified-tier load attempts | 90 | 90 |
| Verified roots | 77 | 77 |
| Leading W/write-authority refusals | 5 | 5 |
| Native-sequence refusals | 4 | 4 |
| Native-call-contract refusals | 4 | 4 |
| Newly verified / lost | - | 0 /0 |

All90 complete ELF pairs are byte-identical, and both original authority tables are byte-identical:1,886,855 rows and62,109,174 bytes. The eight changed complete-view queries therefore establish neither eight cleared verifier barriers nor an emitted interface improvement. The four native-sequence and four Native-contract refusals remain unchanged. All27 existing host writer controls pass in each arm, preserving instructions, logical source, no LLVM nonnull assumption and idempotence. No unit is added.

| E6 /103 pairs | Before | Candidate |
| --- | ---: | ---: |
| Post-fix verifier admission | 1 | 1 |
| Post-fix verifier plus forward effects | 1 | 1 |
| Pre-fix verifier admission | 1 | 1 |
| Established defect-caused pre-fix verifier refusals | 0 | 0 |
| Post-fix actual verifier refusals | 91 | 91 |
| Post-fix frontend/extraction stops | 10 | 10 |
| Post-fix codegen stops | 1 | 1 |
| Post-fix loader faults | 0 | 0 |

Old outcomes in each arm are90 verifier refusals,11 frontend/extraction stops, one codegen stop and one admission. Both arena_alloc_pages versions encounter the same backend assertion. All206 normalized outcomes and first diagnostics match between arms; normalization changes only run/compiler directory prefixes. All183 packaged ELF sets are byte-identical. Native48 authority tables are also byte-identical:4,484 rows and134,670 bytes, derived from194 original/original-lowered inputs in each arm. E6 field-authority refusals remain1/206.

Only pair87, ring_buffer_iter_dropped, verifies on both versions. The old body resets missed_events; the fix removes that write. Forward old-to-fixed effects allows removal; reverse fixed-to-old refuses affected_effects_differ/affected_effect_not_covered. This is fix-relative effects regression refusal, not a verifier diagnosis of the original logic bug. No old-refused/fixed-admitted pair appears. Pair10's fixed ftrace_find_rec_direct still adds a preemption-counter write outside its original read-only scope; no other function's authority is borrowed.

Both arms have these post-fix outcomes by the existing real-fix study's bug kind. Per-version/arm records are in e6-pair-results.csv and e6-bug-kinds.csv.

| Bug kind | Pairs | Verifier plus forward effects | Verifier refused | Other stop |
| --- | ---: | ---: | ---: | ---: |
| bounds_or_range | 11 | 0 | 6 | 5 |
| control_flow_or_recursion | 3 | 0 | 3 | 0 |
| hardware_compatibility_or_refactor | 3 | 0 | 3 | 0 |
| initialization_or_stale_state | 6 | 0 | 6 | 0 |
| integer_or_format | 7 | 0 | 7 | 0 |
| lifetime_or_resource | 13 | 0 | 12 | 1 |
| locking_or_concurrency | 25 | 0 | 24 | 1 |
| logic_or_policy | 28 | 1 | 26 | 1 |
| null_or_nullable | 4 | 0 | 3 | 1 |
| pointer_type_or_representation | 3 | 0 | 1 | 2 |

All four unchanged upstream negatives have actual Native48 verifier logs and remain refused: invalid R15, unreadable R2, unreadable R0 and the eight-byte stack write at R10+8. negative-results.csv quotes the verifier block, not a libbpf banner. These controls establish modeled register/stack refusals, not a real-fix defect catch or corresponding Native49 result.

## Remaining W frontier

cmdline_proc_show, __seq_puts and vmstat_show load seq_file.buf; seq_buf_puts loads seq_buf.buffer. Their writes reach rdonly_untrusted_mem. The containing object's source field declarations do not establish the loaded buffer's allocation, extent, writable capability or lifetime. Neither candidate supplies those facts, and no field grant is used to bypass them.

ntp_adjtimex writes tk_ntp_data[tkid]. The fixed Native49 BTF has VAR57589 pointing to ARRAY5903; its symbol load becomes rdonly_mem(sz104). The existing global-storage representation mechanism is present on main, while append_static_vars retained-storage mode intentionally preserves existing VAR schemas and wraps only new ones. Changing a retained schema requires handling its compiled users together; this experiment does not mutate it in place. This is a storage/pointer representation obligation, not proof that the original source forgot a field permission. No successor admission or universal impossibility is inferred from this source inspection.

## Deviations, limits and conclusion

The plan initially retained the first status read's2543efbc9d label. Actual SDK/source/build receipts name 6b3831b644bfdf71345d126375951d0608fcf8cb, captured after an early main advance. Final review reconciles the captured compiler inputs to that actual commit; later recaptured experiment source files are unchanged across the two commits. The shared12GiB SDK wait edit is intentional. No measured arm changes.

Two initial inventory builds stopped on missing archived relative kernel includes before any loads. Capturing the complete committed kernel source/header layout repaired setup. An unnecessary full experiment archive was replaced with the existing compiler-input source selection. The first waiting class controller was restarted before build completion, with no scientific child or load, so the first actual guest includes all affected pairs. No pipeline outcome is credited for these setup corrections.

Every heavy launch reads free -g and waits for12GiB available. The largest observed scratch remains below15GB; retained inputs remain below20GB. Compiler phases and guests are allowed to finish under their existing limits, with no source loop or instruction/state budget changes. No other workstream's process, queued input or scratch is removed. Shared-host times are not performance measurements.

The tested hypothesis is contradicted for this class: the source queries changed, but emitted artifacts and admission did not. W remains5->5, verified remains77->77/90 and E6 post-fix verifier-plus-effects remains1->1/103. Newly verified and established defect-caused catches are both zero. This is a completed negative/dependency result, not paper admission progress. Both candidates are discarded; the two trial production lines are removed, leaving production and tests unchanged.

Stop extending these storage predicates for the observed frontier. The next W work must engage the actual buffer-capability/lifetime or array-storage obligations through existing generic mechanisms. Do not bypass authority or reclassify a representation/import refusal as a Linux defect. Logic bugs remain admitted; locking/lifetime bugs beyond the model can also remain admitted. No protection against a malicious author is claimed.

The latest retained E9 receipt consulted reports0/25 verified plan targets, and this selected class contains no plan target. It is not a fresh latest-kernel target replay. E7 remains pending an eligible verified body, then a real coding agent and workload through the existing scoped path. The paper's agent self-change story remains required; it is neither replaced nor claimed complete here.

## Cleanup

Initial unused UC2 link intermediates reclaimed181,882,880 allocated Workspace bytes. The superseded unconsumed experiment source archive reclaimed3,545,255,936 allocated scratch bytes. After review, retiring generated numeric unit/census/prepared/package directories reclaimed another1,217,671,168 Workspace bytes, and finished /var/tmp/uc2-w-union reclaimed3,637,346,304 scratch bytes. Total this turn is8,582,156,288 allocated bytes:Workspace1,399,554,048, scratch7,182,602,240. No previous-turn deletion is counted again.

The final1469-target receipt records no active references, no retained input links and no external hard-link blocks. Actual package archives, C/frontends/extracted IR, contexts, authority tables, effects tools and raw transcripts remain. Retained /workspaces/uc2-inputs measures11,381,977,088 allocated bytes, below20GB. Receipts are cleanup-initial.json, cleanup-unused-archive.json, cleanup-final.json and input-size.log under the raw root.

The first final-cleanup reference check was unnecessarily expensive because it compared every path to every deletion root. It was stopped before deletion began, then resumed with an equivalent ancestor-set lookup. The preserved correction receipt records no scientific job affected and no initial deletion, so these bytes are counted once. Finished scratch is removed; no other workstream's files were deleted.
