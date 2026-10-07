# BusyBox kernel: closure-complete measurement

**Headline: 13/21,462 configured-image functions confirmed closure-complete (0.0606%; unchanged this round).** Each admission is in a checked private-fixture caller context; arbitrary kernel contexts and the rest of the image remain unmeasured. All-eBPF boot/BusyBox is untested.

**Canonical:** Linux `2d3e88d9f`, LLVM18.1.3; minimal matching image/config/IR/BTF at `/workspaces/canonical/20261006-2d3e88d9f/`. [Inputs](canonical.json); [trace](canonical-executed.tsv):1,012 functions/107,384 events. Denominator: every defined ELF STT_FUNC symbol in the image, all names unique, labels/data excluded.

A function counts only when its entire callee closure is compiled, linked and admitted together with no external native implementation. Unresolved indirect targets cannot qualify. Independent leaf admissions do not establish an untested caller. Native Linux is a separately run differential oracle. [Prior running/D_L results](../../docs/history/m2-busybox-native-route-measurements.md) remain history.

| First structural barrier (disjoint; not load verdicts) | Functions |
| --- | ---: |
| No root IR body | 497 |
| Closure reaches unavailable body | 13,767 |
| Closure reaches unresolved indirect call | 1,271 |
| Closed direct graph, unverified / admitted | 5,914 / 13 |

**Admitted source closures:** `is_mergeable_anon_vma`, `reusable_anon_vma`; `can_vma_merge_left`/`can_vma_merge_right` with the shared anon-VMA callee; `bprm_stack_limits`, `vm_stat_account`; `free_vmap_area_rb_augment_cb_rotate`, `__anon_vma_interval_tree_augment_rotate`; `chacha_permute`, `chacha_block_generic` with the shared compiled permutation callee; `__file_ref_put`/`__file_ref_put_badval`; `tracefs_d_revalidate`. [Outcomes](closure-outcomes.json) preserve same-program body membership and test contexts. Seven distinct pilot selections:8,960 paired cases/0 differences; container selection also matches2,048 forty-word post-states; repeated controls excluded. No blanket idiom coverage inferred.

**Smallest remaining source deficits:** search now covers the whole configured image, not just traced roots. [IDIOMS.md](IDIOMS.md) and raw configured_small_closures retain all one/two-body deficits, their closure-wide idioms and dependencies. Each proposed caller still needs its whole linked closure admitted in its own entry context.

| Root / direct closure | Missing body proofs | Block / historical diagnosis |
| --- | ---: | --- |
| `vrm_stat_account` → `vm_stat_account` | 1 | Field writes/per-CPU and checked caller/link context; callee admitted only in private fixtures |
| `hchacha_block_generic` → `chacha_permute` | 1 | No detected idiom; caller and whole link context unmeasured |
| `crng_fast_key_erasure` → compiled ChaCha pair | 1 | Global writes; caller and whole link context unmeasured |
| `file_close_fd_locked` → `__put_unused_fd` | 2 | Field writes; neither full entry context measured |
| `sane_fdtable_size` → `_find_last_bit` | 2 | No detected idiom; compilation/link/typed-entry admission unmeasured |

**Closure-wide conditional coverage:**5,927 closed direct graphs;2,670 have no detected idiom (not inferred admitted). General field-write handling would cover518 more observed closure idiom sets; adding global writes/unknown static loop bounds/per-CPU covers1,176 more. Native-effect labels describe callees, not design targets. Traced:170 closed/842 open. Legacy failure association339/367 (92.4%),28 mismatches/438 unclassified, not current verdicts.

**Milestone:**[MILESTONE.md](MILESTONE.md). Pipes remain the smallest measured construction/lifecycle envelope:3,060 names (1,381 direct), versus ramfs3,143/tmpfs3,185/tty4,167; eventfd=n. Exact complete closures unresolved; five scoped admitted members per envelope; complete subsystem admissions0. Resolve139 unavailable pipe bodies/423 indirect functions before an exact ranking or subsystem test.

**Switching/partition:**[design](../../docs/idioms/component-switching.md), [partition](PARTITION.md).972 source groups;67,903/107,377 mapped calls cross groups (63.24%),7 unmapped;2,243 shared IR-path candidates/270 known global objects. New BTF census maps15,866/65,590 recognized IR writes to3,724 declared members;738 have writers in multiple groups, with23,036 known co-write edges.35,718 writes remain unresolved;14,006 have alloca bases. This is a partial declaration census, not exclusive ownership or shared object access. Read census resolves46,973/133,359 sites across1,364 containing layouts;1,141 written members have known readers outside writer groups.79,228 reads remain unresolved. Exact ownership/Kconfig/all-user attribution remains open. Switching KVM test blocked by the complete subsystem and compiled quiescent/direct-patch/migration/handover runtime; no native substitution or synthetic switch credited.

**2026-10-07 pointer-layout census:** compiled/admitted source closures13→13; full-subsystem/switching counts0→0. Read-only C++ analysis follows exact pointer-typed BTF field loads without granting bounds, trust or lifetime: mapped read sites39,649→46,973 (+7,324), write sites14,186→15,866 (+1,680). All20,965 bodies preserve previously resolved fields/layout users;54 host tests pass. Known `pipe_inode_info` readers/writers remain24/2 functions in4/1 groups. Raw:`results/m2-pointer-layout-census-20261007.tar.gz`; latest joined KVM evidence remains `results/m2-latest-closures-20261007.tar.gz` (8,960 distinct paired cases/0 differences). No new execution claim from the census. Next: join newly landed U HChaCha/V event pilots, then resolve full-subsystem and complete layout-user/handover obligations before switching.
