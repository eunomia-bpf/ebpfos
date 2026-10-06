# Type idiom designs and pilots

Lane V follows the [design-before-rollout phase](../implementation.md#current-phase-design-before-rollout-2026-10-06).
These designs describe forms the stock verifier already understands and
separate implemented subsets from proposals. A recovered BTF layout is not
proof of lifetime, ownership, RCU protection, CPU instance or write permission.

M2's LLVM idiom census and predicted payoff for *sets* of blocking idioms
will determine priority. It is pending at the start of this work. The order
below is an investigation order, not a measured payoff ranking. The old
6531 first-container/scalar counts are not an idiom census on the current pin.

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

Results are added after completed four-vCPU KVM runs. A design is eligible
for rollout only for the subset its real pilots admit and execute in place
with native-equal output, zero fallbacks and explicit per-provider counters.
Admitted but uncalled functions count as zero running. Rejected or untested
subsets remain unproven and native, counted by the runtime.
