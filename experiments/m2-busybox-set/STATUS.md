# BusyBox kernel: closure-complete measurement

**Headline: 16/21,462 configured-image functions confirmed closure-complete (0.0746%; unchanged this round).** Each admission is in a checked private-fixture caller context; arbitrary kernel contexts and the rest of the image remain unmeasured. All-eBPF boot/BusyBox is untested.

**Canonical:** Linux `2d3e88d9f`, LLVM18.1.3; minimal matching image/config/IR/BTF at `/workspaces/canonical/20261006-2d3e88d9f/`. [Inputs](canonical.json); [trace](canonical-executed.tsv):1,012 functions/107,384 events. Denominator: every defined ELF STT_FUNC symbol in the image, all names unique, labels/data excluded.

**Pinned input discrepancy (2026-10-07):** persistent `vmlinux` now hashes `ebbb08d1…`, versus published `c422a0f6…`; do not use it for a fresh matching-image ELF/BTF census. The saved raw BTF, linked IR, image, config and maps still match. This round uses that saved BTF and the previously recorded ELF denominator; historical admissions remain tied to their recorded guest images.

A function counts only when its entire callee closure is compiled, linked and admitted together with no external native implementation. Unresolved indirect targets cannot qualify. Independent leaf admissions do not establish an untested caller. Native Linux is a separately run differential oracle. [Prior running/D_L results](../../docs/history/m2-busybox-native-route-measurements.md) remain history.

| First structural barrier (disjoint; not load verdicts) | Functions |
| --- | ---: |
| No root IR body | 497 |
| Closure reaches unavailable body | 13,767 |
| Closure reaches unresolved indirect call | 1,271 |
| Closed direct graph, unverified / admitted | 5,911 / 16 |

**Admitted source closures:** `is_mergeable_anon_vma`, `reusable_anon_vma`; `can_vma_merge_left`/`can_vma_merge_right` with the shared anon-VMA callee; `bprm_stack_limits`, `vm_stat_account`; `free_vmap_area_rb_augment_cb_rotate`, `__anon_vma_interval_tree_augment_rotate`; `chacha_permute`, `chacha_block_generic`/`hchacha_block_generic` with the shared compiled permutation callee; `rb_event_length`/`ring_buffer_event_length` linked together; `__file_ref_put`/`__file_ref_put_badval`; `tracefs_d_revalidate`. [Outcomes](closure-outcomes.json) preserve same-program body membership and test contexts. Nine distinct pilot selections:26,368 paired cases/0 differences; container selection also matches2,048 forty-word post-states; repeated controls excluded. No blanket idiom coverage inferred.

**Smallest remaining source deficits:** search now covers the whole configured image, not just traced roots. [IDIOMS.md](IDIOMS.md) and raw configured_small_closures retain all one/two-body deficits, their closure-wide idioms and dependencies. Each proposed caller still needs its whole linked closure admitted in its own entry context.

| Root / direct closure | Missing body proofs | Block / historical diagnosis |
| --- | ---: | --- |
| `vrm_stat_account` → `vm_stat_account` | 1 | Field writes/per-CPU and checked caller/link context; callee admitted only in private fixtures |
| `rb_iter_head_event` → `rb_event_length` | 1 | Field writes/reference counts; caller and whole link context unmeasured |
| `crng_fast_key_erasure` → compiled ChaCha pair | 1 | Global writes; caller and whole link context unmeasured |
| `file_close_fd_locked` → `__put_unused_fd` | 2 | Field writes; neither full entry context measured |
| `sane_fdtable_size` → `_find_last_bit` | 2 | No detected idiom; compilation/link/typed-entry admission unmeasured |

**Closure-wide conditional coverage:**5,927 closed direct graphs;2,670 have no detected idiom (not inferred admitted). General field-write handling would cover518 more observed closure idiom sets; adding global writes/unknown static loop bounds/per-CPU covers1,176 more. Native-effect labels describe callees, not design targets. Traced:170 closed/842 open. Legacy failure association339/367 (92.4%),28 mismatches/438 unclassified, not current verdicts.

**Milestone:**[MILESTONE.md](MILESTONE.md). Pipes remain the smallest measured construction/lifecycle envelope:3,060 names (1,381 direct), versus ramfs3,143/tmpfs3,185/tty4,167; eventfd=n. Exact complete closures unresolved; six scoped admitted members per envelope; complete subsystem admissions0. Resolve139 unavailable pipe bodies/423 indirect functions before an exact ranking or subsystem test.

**Switching/partition:**[design](../../docs/idioms/component-switching.md), [partition](PARTITION.md).972 source groups;67,903/107,377 mapped calls cross groups (63.24%),7 unmapped;2,243 shared IR-path candidates/270 known global objects. New BTF census maps16,964/65,590 recognized IR writes to3,851 declared members;814 have writers in multiple groups, with26,501 known co-write edges.34,620 writes remain unresolved;14,006 have alloca bases. This is a partial declaration census, not exclusive ownership or shared object access. Read census resolves48,955/133,359 sites across1,385 containing layouts;1,190 written members have known readers outside writer groups.77,246 reads remain unresolved. Exact ownership/Kconfig/all-user attribution remains open. Switching KVM test blocked by the complete subsystem and compiled quiescent/direct-patch/migration/handover runtime; no native substitution or synthetic switch credited.

**2026-10-07 evidence join:** U `97749915` + V `fc5df317`: compiled/admitted source closures13→16 (+3); full-subsystem/switching counts0→0. HChaCha adds1; the event reader pair adds2; repeated ChaCha controls/callees add0. No new BusyBox-traced admission (all three are outside that trace). Recorded canonical four-vCPU stock loads and separate native/BPF tests match exact objects, whole source/final graphs and26,368 distinct paired cases/0 differences. Raw:`results/m2-hchacha-event-join-20261007.tar.gz`; source and guest records are the U/V archives cited in [outcomes](closure-outcomes.json). Census step `c81104ad`: mapped reads+7,324/writes+1,680,54 host tests, admission+0; raw:`results/m2-pointer-layout-census-20261007.tar.gz`. General idiom handling, complete subsystem admission and compiled quiescent/direct-patch/migration/handover runtime remain open before switching.

**2026-10-07 milestone frontier:** compiled/admitted closures16→16; subsystem/switching0→0. [Entry envelopes and structural hubs](MILESTONE.md#smallest-entry-envelopes) now attribute every selected entry separately, preserving all prior aggregate sizes, idiom counts and admission joins. Pipes:two one-body static graphs without recorded barriers (`too_many_pipe_buffers_hard`/`soft`), still unmeasured by the verifier; the capability tracepoint hub appears in27/33 entry envelopes. Shortest witnesses distinguish direct calls from possible referenced-table callbacks; hub counts overlap and are not admission gains.57 host tests pass. Raw:`results/m2-milestone-entry-frontier-20261007.tar.gz`; latest KVM evidence remains the preceding26,368-case join, with0 differences.

**2026-10-07 direct-return access census:** compiled/admitted source closures16→16 (0.0746%); full-subsystem/switching0→0. Read-only C++ follows unique matching direct-callee BTF pointer-return declarations: mapped reads+1,982/writes+1,098 across793 functions; all prior member/layout facts retained. Known pipe writers2→5.65 host tests pass; Python restoration0/82. No new KVM/admission claim; latest source execution remains26,368 paired cases/0 differences. Saved-BTF runner corrects the observed replaced-ELF identity problem. Raw:`results/m2-call-layout-census-20261007.tar.gz`; [earlier migration diagnostics](../../docs/history/m2-closure-measurement-rounds.md).
