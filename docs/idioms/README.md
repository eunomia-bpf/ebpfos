# Type idiom designs and pilots

Lane V follows the [design-before-rollout phase](../implementation.md#current-phase-design-before-rollout-2026-10-06).
These designs describe forms the stock verifier already understands and
separate implemented subsets from proposals. A recovered BTF layout is not
proof of lifetime, ownership, RCU protection, CPU instance or write permission.

M2's [completed current-source census](../../experiments/m2-busybox-set/IDIOMS.md)
(`18bde08e`, including stored integer carriers and inlined native API scopes)
ranks the type work by overlap with
all other blocking idioms. Its load outcomes are a name projection of the
previous e8e/5bc cohort, not new-pin admissions. By direct-root type prevalence,
the provisional investigation order is:

1. Per-CPU: **460** current roots; **344** projected load rejections.
2. Lists/trees: **260 / 210**; container candidates **122 / 94**.
3. Tagged-pointer candidates: **99 / 70**.
4. RCU: **97 / 74**; protected-pointer-load candidates **51 / 36**.
5. User-copy APIs: **34 / 12**, plus separately counted candidates.
6. Unions/bitfields: not separately measured by this census; no payoff rank.

These sets overlap. Native-import RCU effects now occur in **305 / 229** roots
under the expanded scope detector, separately from direct RCU use. The greedy
model first covers **43** functions with writable fields and mutating native
effects. Its next **404** require one joint bundle containing per-CPU,
lists/container, RCU, loops, locks, references and native effects; indirect
calls add **64** after that. Those are candidate-set coverage counts, not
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

## Second pilot step: native-list predicates

The [second report](../../experiments/v-verifier/LIST-PREDICATE-PILOTS.md)
proves two native-list predicates in place and exercises one bitfield reader.
The generic Kbuild cache repair replaces stale binding records; failed
binding guests remain in the evidence. Existing C++ lowering is unchanged.

| Idiom | Design written | Pilot functions | Stock admitted | Running | Scope |
| --- | --- | --- | ---: | ---: | --- |
| Per-CPU | Yes | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` | 2 | 2 | Previous step: named current-CPU reads |
| Lists/container-of | Yes | `is_mergeable_anon_vma`, `reusable_anon_vma` | 2 | 2 | Typed list predicates; traversal/container conversion unproven |
| RCU | Yes | `__get_file_rcu`, `__legitimize_mnt` | 0 | 0 | Previous failed pilots; no new lifetime proof |
| User copies | Yes | `memdup_user`, `strndup_user` | 0 | 0 | Previous entry failures |
| Tagged pointers | Yes | `next_uptodate_folio`, `shmem_get_folio_gfp` | 0 | 0 | Previous failed pilots |
| Unions/bitfields | Yes | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` | 1 | 1 | One bitfield reader exercised; paired threshold and union cases unproven |

These are per-subset demonstrations across isolated images, not a summed
whole-cohort census. The fresh three-function selection admits **3/3** and
runs **3/3** in the focused workload, **4,227 compiled calls / zero fallbacks**,
native-equal output in four-vCPU KVM. Default BusyBox runs **2/3**, leaving
the bitfield reader uncalled. First rejection classes are **0/0/0**.
