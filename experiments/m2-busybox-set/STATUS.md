# BusyBox kernel: closure-complete measurement

**Headline: 2/21,462 configured-image functions confirmed closure-complete (0.0093% established; +2).** Both are admitted in caller-checked private fixture contexts; arbitrary kernel caller contexts and the rest of the image remain unmeasured. All-eBPF boot/BusyBox is untested.

**Canonical configuration:** Linux `2d3e88d9f`, LLVM18.1.3, minimal BusyBox matching image/config at `/workspaces/canonical/20261006-2d3e88d9f/`. [Inputs](canonical.json), [traced subset](canonical-executed.tsv):1,012 functions/107,384 trace events. The headline denominator is every defined ELF STT_FUNC symbol in this image, not just traced functions; labels/data excluded. All names unique here.

A function counts only when its full callee closure is compiled, linked and admitted with no external native implementation. Unresolved indirect targets cannot qualify. Native Linux is a separately run differential oracle; historical native-caller loads and in-place pilots are not end-state admission evidence. Design:`4fc6ead1` through `7a03732b`, P1–P9; functions/types are safety units, components are groups.

| First structural barrier (disjoint, not load verdicts) | Image functions |
| --- | ---: |
| No root IR body | 497 |
| Closure reaches unavailable body | 13,767 |
| Closure reaches unresolved indirect call | 1,271 |
| Closed direct graph, unverified / admitted | 5,925 / 2 |

**Full census:**20,965 LLVM bodies;497 ELF functions without an IR body. Read-only C++ pass, LLVM Object API image census, alias/cast-resolved call graph. [IDIOMS.md](IDIOMS.md) lists closure idioms, rejected-root dependencies, bottom-up leaf ranking and conditional design reach. Raw:`results/m2-closure-census-20261006.tar.gz`. No lowering or runtime built.

**Smallest source deficits:** the two merge callers below now each lack one source-body admission. The callee’s fixture admission does not establish a different caller context: the whole linked caller closure still needs its own test. Other rows lack all their body proofs. These are idiom-test candidates, not subsystem milestones.

| Root / full closure | Missing function proofs | Blocks / historical diagnosis |
| --- | ---: | --- |
| `bprm_stack_limits` | 1 | Scalar field writes; old store rejection; native-caller pilot retired |
| `vm_stat_account` | 1 | Scalar field writes; old store rejection; native-caller pilot retired |
| `chacha_permute` | 1 | No idiom detected; old store rejection, typed argument/link proof absent |
| `can_vma_merge_left` → `is_mergeable_anon_vma` | 1 | Caller-context list/argument and compiled-link proof; callee has a scoped admission |
| `can_vma_merge_right` → `is_mergeable_anon_vma` | 1 | Same caller-context/link obligation |
| `chacha_block_generic` → `chacha_permute` | 2 | No idiom detected; old scalar argument/store failures |
| `__file_ref_put` → `__file_ref_put_badval` | 2 | Reference semantics; atomic rejection; callee unmeasured |

**Closure-wide conditional coverage:**5,927 configured roots have closed direct graphs;2,670 have no detected idiom (not inferred admitted). Handling field writes everywhere would cover518 more observed whole-closure idiom sets; adding global writes/unknown constant loop bounds/per-CPU covers1,176 more. No native_effect:* class is a design target: compile the callee and every dependency. All missing/context/assembly/link obligations remain.

Traced subset:170 closed graphs,842 open; all1,012 measured. Historical first-failure association339/367 (92.4%),28 mismatches,438 unclassified, not new closure verdicts. Largest leaf reach:`_raw_spin_unlock`695 rejected callers, `_raw_spin_unlock_irqrestore`666, `_find_next_bit`621; confirmed callers unblocked0.

**Milestone candidates:**[MILESTONE.md](MILESTONE.md). Pipes are the smallest measured construction/lifecycle envelope:3,060 names (1,381 direct); ramfs3,143, tmpfs3,185, tty/console4,167. Exact complete closures unresolved; eventfd=n. One admitted leaf in each configured envelope; no candidate closure admitted. Raw:`results/m2-milestone-20261006.tar.gz`; read-only C++ inventory plus9 accounting/structure tests.

43 idiom fixtures plus alias/indirect/leaf and whole-module read-only checks;10 closure/report tests. [Retired running and D_L history](../../docs/history/m2-busybox-native-route-measurements.md). Next: resolve/admit the pipe closure and compiled handover runtime; the switching KVM milestone is blocked on them.

**Switching design / partition:**[protocol](../../docs/idioms/component-switching.md), [partition](PARTITION.md).972 source groups;67,903/107,377 mapped calls cross groups (63.24%);7 unmapped.2,243 shared IR-path candidates/270 shared global objects; exact BTF ownership/Kconfig attribution open.6 switch-model tests (17 bounded states),4 partition tests,5 structure tests pass; no KVM switching/admission claim. Raw:`results/m2-switching-design-20261006.tar.gz`. Exact ownership/feature partition and KVM switching remain pending.

**2026-10-07 round:**V’s two complete predicate closures joined; fresh canonical four-vCPU KVM load confirms both source bodies in the verified program (five subprograms, three fixtures excluded).V’s separate native/BPF guests:768 paired cases,0 differences; test bed differs from canonical, whose test_run is unsupported. [Scoped outcomes](closure-outcomes.json). Compiled/admitted source evidence0→2; full-subsystem/switching counts0. Raw:`results/m2-closure-admission-20261007.tar.gz`, `results/m2-closure-join-20261007.tar.gz`;21 report/accounting tests pass.
