# Known inlined function owners

Read-only LLVM18 analysis of the original minimal BusyBox linked IR (`20261006-2d3e88d9f`). No code generation, execution or admission claim.

## Observations

| Quantity | Count |
| --- | ---: |
| Defined containing functions | 20,965 |
| Non-debug IR instructions | 968,139 |
| Instructions with an inline location chain | 504,448 |
| Instructions without a debug location | 57,392 |
| Inline source scope records | 38,749 |
| Known source / containing-function pairs | 122,538 |
| Containing functions / source groups | 14,318 / 934 |
| Source scopes in multiple functions / groups | 17,156 / 2,567 |
| Source scopes without a same-metadata standalone definition | 36,020 |
| Repeated display names | 2,707 |
| Unnamed inline scope occurrences | 0 |
| Instructions whose outer scope differs from the containing definition | 0 |
| Unmapped containing functions | 0 |

The pass visits every non-debug instruction and every level of its `DILocation::getInlinedAt()` chain. A containing function is counted once per source scope; an instruction is counted once for that source even when recursive inline scopes repeat. Depth ranges retain the recursion. Nested source scopes all belong to the final containing LLVM function.

Identity is a distinct DISubprogram record, with file, line, compilation unit and optional linkage name preserved. Equal display names are not merged. A standalone definition is associated only by the same metadata record, never by an unqualified name match. Cloned or duplicated metadata may split one logical source function across rows. These rows must be resolved with compiler lineage before an update; neither a name nor a metadata record defines an ELF admission identity.

## Widest observed inline attribution

| Source scope (file:line; record) | Containing functions | Source groups | Attributed instructions |
| --- | ---: | ---: | ---: |
| `arch_atomic64_try_cmpxchg` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/include/asm/atomic64_64.h:99; 722) | 962 | 180 | 10,885 |
| `get_current` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/include/asm/current.h:20; 719) | 924 | 175 | 972 |
| `raw_atomic64_try_cmpxchg_release` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-arch-fallback.h:4321; 723) | 895 | 180 | 5,762 |
| `atomic_long_try_cmpxchg_release` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-instrumented.h:4476; 725) | 895 | 180 | 5,762 |
| `raw_atomic_long_try_cmpxchg_release` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-long.h:1503; 724) | 895 | 180 | 5,762 |
| `__mutex_unlock_fast` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/locking/mutex.c:167; 720) | 894 | 180 | 5,851 |
| `mutex_unlock` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/locking/mutex.c:576; 721) | 893 | 180 | 9,283 |
| `raw_atomic64_try_cmpxchg_acquire` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-arch-fallback.h:4287; 730) | 874 | 176 | 5,123 |
| `atomic_long_try_cmpxchg_acquire` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-instrumented.h:4454; 732) | 874 | 176 | 5,123 |
| `raw_atomic_long_try_cmpxchg_acquire` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-long.h:1479; 731) | 874 | 176 | 5,123 |
| `__mutex_trylock_fast` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/locking/mutex.c:153; 727) | 870 | 176 | 5,878 |
| `mutex_lock` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/locking/mutex.c:314; 728) | 837 | 171 | 8,575 |
| `arch_atomic_set` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/arch/x86/include/asm/atomic.h:26; 87) | 389 | 109 | 524 |
| `raw_atomic_set` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-arch-fallback.h:501; 88) | 389 | 109 | 524 |
| `atomic_set` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/atomic/atomic-instrumented.h:65; 89) | 389 | 109 | 524 |
| `refcount_set` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/refcount.h:132; 90) | 389 | 109 | 524 |
| `refcount_warn_saturate` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/lib/refcount.c:13; 91) | 388 | 109 | 523 |
| `seq_buf_has_overflowed` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/seq_buf.h:53; 2) | 248 | 53 | 1,266 |
| `trace_seq_has_overflowed` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/include/linux/trace_seq.h:78; 0) | 248 | 53 | 2,528 |
| `trace_handle_return` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/trace/trace.c:1697; 1) | 246 | 53 | 2,714 |

## Tree and constructor observations

| Source scope | Containing functions | Source groups | Same-scope standalone definitions |
| --- | ---: | ---: | --- |
| `__init_waitqueue_head` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/wait.c:9; 5994) | 41 | 39 | `__init_waitqueue_head` |
| `__init_swait_queue_head` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/swait.c:7; 6020) | 35 | 23 | `__init_swait_queue_head` |
| `rb_first_postorder` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/lib/rbtree.c:611; 14569) | 4 | 3 | `rb_first_postorder` |
| `rb_left_deepest_node` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/lib/rbtree.c:580; 14570) | 6 | 4 | None observed |
| `rb_next_postorder` (/workspaces/repository/.build/m2-canonical-de109/kernel-src/lib/rbtree.c:592; 14571) | 2 | 2 | `rb_next_postorder` |

The first-postorder scopes are observed in `__is_local_mountpoint`, `__reset_stat_session`, `bpf_rb_root_free` and `mount_too_revealing`; successor scopes occur in `__reset_stat_session` and `bpf_rb_root_free`. Queue-constructor owners include `alloc_pipe_info` and `alloc_tty_struct` for wait queues, plus wait/work/CPU/RCU helpers for swait queues. The raw inventory retains every name. These original owners are separate from the later pilot-driver inlining documented by U and V.

## Switching obligation and limits

A change to a source function requires replacement and drain of every compiled owner that contains its code. Patchable root entries and frames named after that source function do not cover its inlined copies. The type-update set must include those owners and their old continuations too. The observed owners are positive obligations, never a complete update set.

Missing or optimized-away locations cannot prove absence. Even zero missing locations would not establish complete lineage, layout use, call paths, live frames or quiescence. This original-IR census does not include later BPF optimization/inlining. A future component build must retain compiler lineage through those transformations. The source-group join is the existing compilation-unit diagnostic, not a permission boundary. Instruction counts are static attribution counts, not executed calls; they cannot correct the recorded ftrace cross-group rate.

No source body, handled idiom, complete subsystem or KVM switch is added. [STATUS.md](STATUS.md) retains the current admitted caller scopes. The actual switching test still requires a complete admitted subsystem and compiled migration/reference/drain/publication/handover closures.

Raw: `results/m2-inline-owners-20261007.tar.gz`. Every source/owner pair, depth range and containing-function omission count is retained in `inline-owners.json`. The structure join references the recorded source-object census; no overwritten vmlinux is used.
