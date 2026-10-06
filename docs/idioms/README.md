# Type idiom designs and pilots

Lane V follows the [design-before-rollout phase](../implementation.md#current-phase-design-before-rollout-2026-10-06).
These designs describe forms the stock verifier already understands and
separate implemented subsets from proposals. A recovered BTF layout is not
proof of lifetime, ownership, RCU protection, CPU instance or write permission.

M2's [completed current-source census](../../experiments/m2-busybox-set/IDIOMS.md)
(`de8da77e`) ranks the type work by overlap with
all other blocking idioms. Its load outcomes are a name projection of the
previous e8e/5bc cohort, not new-pin admissions. The provisional type order is:

1. Per-CPU: **460** current roots; **344** projected load rejections.
2. Lists/trees: **260 / 210**; container candidates **122 / 94**.
3. RCU: **97 / 74**; protected-pointer-load candidates **51 / 36**.
4. Tagged-pointer candidates: **59 / 40**.
5. User-copy APIs: **34 / 12**, plus separately counted candidates.
6. Unions/bitfields: not separately measured by this census; no payoff rank.

These sets overlap. The greedy model first covers 108 functions only after
**per-CPU + writable fields + mutating native effects** are handled together.
The later list/loop/lock/indirect bundle covers another 260; container views
add 43 after those bundles. Those are candidate-set coverage counts, not
promised verifier admissions. The census, its limits and every pilot's
observed idiom set are retained in the [pilot evidence](../../experiments/v-verifier/TYPE-IDIOM-PILOTS.md).

| Idiom | Verifier form | Design | Pilot targets |
| --- | --- | --- | --- |
| Lists and container-of | BTF read pointers; supported iterators or resumable steps | [Design](lists-container-of.md) | `pid_delete_dentry`, `insert_vmap_area`, `reusable_anon_vma` |
| Per-CPU pointers | `MEM_PERCPU`, then `bpf_this_cpu_ptr` / `bpf_per_cpu_ptr` | [Design](per-cpu-pointers.md) | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` |
| RCU pointers | `MEM_RCU` and stock RCU scopes; references for escaping values | [Design](rcu-protected-pointers.md) | `__get_file_rcu`, `__legitimize_mnt` |
| User copies | User-memory helpers with explicit fault results | [Design](user-copies.md) | `memdup_user`, `strndup_user` |
| Tagged pointers | Integer tag plus source-proven untrusted BTF read pointer | [Design](tagged-pointers.md) | `next_uptodate_folio`, `shmem_get_folio_gfp` |
| Unions and bitfields | Proven alternative/storage unit; integer extract operations | [Design](unions-bitfields.md) | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` |

All fourteen names belong to the matching **1,012-function / 2d3e88d9f**
canonical cohort. Pilots compile original Linux functions through frozen C++
`3206638d`, with native layouts from the same pin. No kernel C is rewritten.
Python runs the compiler, guest and reports. A pilot rejected for another
idiom does not prove the design: every idiom in that function must be covered.
A simple list predicate does not prove a traversal; an RCU-named function that
only reads per-CPU counters does not prove RCU pointer lifetime.

Results from completed four-vCPU KVM runs are in the [pilot report](../../experiments/v-verifier/TYPE-IDIOM-PILOTS.md). A design is eligible
for rollout only for the subset its real pilots admit and execute in place
with native-equal output, zero fallbacks and explicit per-provider counters.
Admitted but uncalled functions count as zero running. Rejected or untested
subsets remain unproven and native, counted by the runtime.

## Completed first pilot step

| Idiom | Design written | Pilot functions | Stock admitted | Running | Proven subset |
| --- | --- | ---: | ---: | ---: | --- |
| Per-CPU | Yes | 2 | 2 | 2 | Named current-CPU reads |
| Lists/container-of | Yes | 3 | 1 | 0 | Unproven; accepted example is a list predicate |
| RCU pointers | Yes | 2 | 0 | 0 | Unproven |
| User copies | Yes | 2 | 0 | 0 | Unproven; both stop before codegen |
| Tagged pointers | Yes | 2 | 0 | 0 | Unproven; one stops before codegen |
| Unions/bitfields | Yes | 3 | 1 | 0 | Unproven; accepted bitfield example unbound |

The two per-CPU functions receive **49 compiled calls / zero fallbacks** on
an isolated matching-source runtime image, with native-equal BusyBox output.
This is a bounded demonstration of that read subset, not a rollout or new
whole-cohort admission census. The remaining five designs have not passed
their complete-function pilots.
