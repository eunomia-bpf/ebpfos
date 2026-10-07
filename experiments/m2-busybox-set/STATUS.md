# BusyBox kernel: closure-complete measurement

**Headline: 6/21,462 configured-image functions confirmed closure-complete (0.0280%; +4 this round).** Each admission is in a checked private-fixture caller context; arbitrary kernel contexts and the rest of the image remain unmeasured. All-eBPF boot/BusyBox is untested.

**Canonical:** Linux `2d3e88d9f`, LLVM18.1.3; minimal matching image/config/IR/BTF at `/workspaces/canonical/20261006-2d3e88d9f/`. [Inputs](canonical.json); [trace](canonical-executed.tsv):1,012 functions/107,384 events. Denominator: every defined ELF STT_FUNC symbol in the image, all names unique, labels/data excluded.

A function counts only when its entire callee closure is compiled, linked and admitted together with no external native implementation. Unresolved indirect targets cannot qualify. Independent leaf admissions do not establish an untested caller. Native Linux is a separately run differential oracle. [Prior running/D_L results](../../docs/history/m2-busybox-native-route-measurements.md) remain history.

| First structural barrier (disjoint; not load verdicts) | Functions |
| --- | ---: |
| No root IR body | 497 |
| Closure reaches unavailable body | 13,767 |
| Closure reaches unresolved indirect call | 1,271 |
| Closed direct graph, unverified / admitted | 5,921 / 6 |

**Admitted source closures:** `is_mergeable_anon_vma`, `reusable_anon_vma`; `can_vma_merge_left`/`can_vma_merge_right` with the shared anon-VMA callee; `bprm_stack_limits`, `vm_stat_account`. [Outcomes](closure-outcomes.json) preserve same-program body membership and test contexts. Three distinct pilot selections:3,840 paired cases/0 differences; repeated controls excluded. No blanket idiom coverage inferred.

**Smallest remaining source deficits:** search now covers the whole configured image, not just traced roots. [IDIOMS.md](IDIOMS.md) and raw configured_small_closures retain all one/two-body deficits, their closure-wide idioms and dependencies. Each proposed caller still needs its whole linked closure admitted in its own entry context.

| Root / direct closure | Missing body proofs | Block / historical diagnosis |
| --- | ---: | --- |
| `vrm_stat_account` → `vm_stat_account` | 1 | Field writes and checked caller/link context; callee admitted only in private fixtures |
| `chacha_permute` | 1 | No detected idiom; old store rejection; typed-entry admission unmeasured |
| `chacha_block_generic` → `chacha_permute` | 2 | No detected idiom; old scalar/store argument failures |
| `file_close_fd_locked` → `__put_unused_fd` | 2 | Field writes; neither full entry context measured |
| `__file_ref_put` → `__file_ref_put_badval` | 2 | Reference/atomic semantics; both unmeasured |

**Closure-wide conditional coverage:**5,927 closed direct graphs;2,670 have no detected idiom (not inferred admitted). General field-write handling would cover518 more observed closure idiom sets; adding global writes/unknown static loop bounds/per-CPU covers1,176 more. Native-effect labels describe callees, not design targets. Traced:170 closed/842 open. Legacy failure association339/367 (92.4%),28 mismatches/438 unclassified, not current verdicts.

**Milestone:**[MILESTONE.md](MILESTONE.md). Pipes remain the smallest measured construction/lifecycle envelope:3,060 names (1,381 direct), versus ramfs3,143/tmpfs3,185/tty4,167; eventfd=n. Exact complete closures unresolved; one scoped admitted leaf per envelope; complete subsystem admissions0. Resolve139 unavailable pipe bodies/423 indirect functions before an exact ranking or subsystem test.

**Switching/partition:**[design](../../docs/idioms/component-switching.md), [partition](PARTITION.md).972 source groups;67,903/107,377 mapped calls cross groups (63.24%),7 unmapped;2,243 shared IR-path candidates/270 known global objects. Exact BTF ownership/Kconfig attribution remains open. Switching KVM test blocked by the complete subsystem and compiled quiescent/direct-patch/migration/handover runtime; no native substitution or synthetic switch credited.

**2026-10-07 round:** compiled/admitted source evidence2→6 (+4); full-subsystem/switching counts0→0. U’s exact object and V’s optimization control pass fresh canonical four-vCPU loads; V’s retained-member canonical archive also passes the join. The pinned image cannot test_run; paired execution uses separately identified stock test beds.30 accounting/body/report tests pass. New raw:`results/m2-closure-pilots-20261007.tar.gz`, `results/m2-write-source-evidence-20261007.tar.gz`, `results/m2-write-admission-20261007.tar.gz`, `results/m2-union-admission-20261007.tar.gz`; original census/partition archives remain cited in IDIOMS.md/PARTITION.md. Next: measure U/V closure pilots, resolve full candidate/partition obligations, then execute the switching test.
