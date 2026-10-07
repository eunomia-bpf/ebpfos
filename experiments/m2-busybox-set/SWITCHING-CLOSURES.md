# Switching source-operation closure obligations — 2026-10-07

These are **measured Linux source operations related to switching duties**, not a selected runtime implementation, complete prerequisite set or native-call API. The future runtime and every callee must themselves be compiled and admitted. Existing scoped leaf admissions do not admit these untested callers. No execution, admission, code patch, effect reversal or component switch is added.

Inputs are the original saved canonical LLVM call/idiom census and the current same-program closure ledger. The milestone archive supplies incomplete candidate envelopes with known MC dependencies. Each row follows all known direct source edges, including unavailable endpoints. Indirect functions and assembly functions are counted separately; these obligations overlap. Callback target expansion is not included in this direct closure count. Unknown targets can make the actual closure larger. No exact complete size is assigned to an open row.

## Source operation counts

| Duty / original root | Known direct names | Scoped admitted members | Unproved names | Unavailable | Indirect functions | Assembly functions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| task scheduling / `schedule` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| task scheduling / `__schedule` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| RCU grace period / `synchronize_rcu` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| timer effects / `timer_init_key` | 3 | 0 | 3 | 1 | 0 | 2 |
| timer effects / `__mod_timer` | 19 | 0 | 19 | 4 | 0 | 13 |
| timer effects / `timer_delete_sync` | 13 | 0 | 13 | 3 | 0 | 9 |
| timer effects / `__try_to_del_timer_sync` | 12 | 0 | 12 | 3 | 0 | 8 |
| hrtimer effects / `__hrtimer_setup` | 1 | 0 | 1 | 0 | 0 | 1 |
| hrtimer effects / `hrtimer_start_range_ns` | 42 | 0 | 42 | 8 | 4 | 24 |
| hrtimer effects / `hrtimer_cancel` | 19 | 0 | 19 | 3 | 0 | 11 |
| work effects / `queue_work_on` | 216 | 1 | 215 | 16 | 20 | 104 |
| work effects / `cancel_work_sync` | 1187 | 10 | 1177 | 99 | 110 | 702 |
| work effects / `__flush_work` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| instruction publication / `smp_text_poke_batch_finish` | 1193 | 10 | 1183 | 99 | 111 | 706 |
| instruction publication / `smp_text_poke_sync_each_cpu` | 16 | 0 | 16 | 6 | 1 | 9 |
| instruction publication / `bpf_arch_text_poke` | 1210 | 10 | 1200 | 99 | 111 | 709 |
| storage allocation / `__kmalloc_noprof` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| storage allocation / `kfree` | 1183 | 10 | 1173 | 99 | 110 | 699 |
| verification and JIT / `bpf_check` | 1800 | 13 | 1787 | 107 | 144 | 854 |
| verification and JIT / `bpf_int_jit_compile` | 1313 | 13 | 1300 | 106 | 114 | 772 |

Exact member-set comparison finds the same 1183-name direct envelope for `schedule`, `__schedule`, `synchronize_rcu`, `__flush_work`, `__kmalloc_noprof`, `kfree`. Shared dependencies are counted once within each row; these six rows are not six independent populations. This equality does not resolve the recorded unknown targets or admit any root.

Counts are distinct function names per row, not disjoint populations, measured failures or predicted gains. Scoped admitted members remain tied to their private entry contexts. A source operation having no admitted root is unmeasured as a whole closure, not established rejected. A missing root may be absent or represented by another inline/alias form; this report supplies no substitution.

## Blocking idiom candidates and direct witnesses

| Root | Top closure-wide unproved idiom candidates (functions) | First structural witness |
| --- | --- | --- |
| `schedule` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `schedule` → `__schedule` → `__switch_to_asm`; indirect: `schedule` → `__schedule`; assembly: `schedule` |
| `__schedule` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `__schedule` → `__switch_to_asm`; indirect: `__schedule`; assembly: `__schedule` |
| `synchronize_rcu` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `synchronize_rcu` → `synchronize_rcu_expedited` → `finish_wait` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; indirect: `synchronize_rcu` → `synchronize_rcu_normal` → `__wait_rcu_gp`; assembly: `synchronize_rcu` |
| `timer_init_key` | kernel_field_write (2), per_cpu (2), list_or_tree (1), rcu (1), rcu_pointer_load_candidate (1) | unavailable: `timer_init_key` → `__do_trace_timer_init` → `__SCT__tp_func_timer_init`; assembly: `timer_init_key` |
| `__mod_timer` | per_cpu (11), kernel_field_write (8), kernel_global_write (5), lock_acquire (5), lock_interrupt_state (4), lock_release (4) | unavailable: `__mod_timer` → `detach_if_pending` → `__do_trace_timer_cancel` → `__SCT__tp_func_timer_cancel`; assembly: `__mod_timer` |
| `timer_delete_sync` | per_cpu (8), kernel_field_write (6), lock_interrupt_state (4), kernel_global_write (3), lock_acquire (3), lock_release (3) | unavailable: `timer_delete_sync` → `__try_to_del_timer_sync` → `detach_if_pending` → `__do_trace_timer_cancel` → `__SCT__tp_func_timer_cancel`; assembly: `timer_delete_sync` |
| `__try_to_del_timer_sync` | per_cpu (7), kernel_field_write (6), lock_interrupt_state (4), kernel_global_write (3), lock_acquire (3), lock_release (3) | unavailable: `__try_to_del_timer_sync` → `detach_if_pending` → `__do_trace_timer_cancel` → `__SCT__tp_func_timer_cancel`; assembly: `__try_to_del_timer_sync` → `_raw_spin_unlock_irqrestore` |
| `__hrtimer_setup` | kernel_field_write (1), list_or_tree (1), per_cpu (1) | assembly: `__hrtimer_setup` |
| `hrtimer_start_range_ns` | kernel_field_write (22), per_cpu (20), loop_no_static_bound (11), rcu (8), rcu_pointer_load_candidate (8), list_or_tree (7) | unavailable: `hrtimer_start_range_ns` → `__do_trace_hrtimer_start` → `__SCT__tp_func_hrtimer_start`; indirect: `hrtimer_start_range_ns` → `__hrtimer_cb_get_time` → `ktime_get`; assembly: `hrtimer_start_range_ns` |
| `hrtimer_cancel` | kernel_field_write (9), per_cpu (7), loop_no_static_bound (6), pointer_traversal_candidate (5), lock_interrupt_state (4), kernel_global_write (3) | unavailable: `hrtimer_cancel` → `hrtimer_try_to_cancel` → `__do_trace_hrtimer_cancel` → `__SCT__tp_func_hrtimer_cancel`; assembly: `hrtimer_cancel` |
| `queue_work_on` | per_cpu (75), kernel_field_write (68), loop_no_static_bound (61), kernel_global_write (34), rcu (28), rcu_pointer_load_candidate (22) | unavailable: `queue_work_on` → `__queue_work` → `__do_trace_workqueue_activate_work` → `__SCT__tp_func_workqueue_activate_work`; indirect: `queue_work_on` → `__queue_work` → `kick_pool` → `try_to_wake_up`; assembly: `queue_work_on` |
| `cancel_work_sync` | kernel_field_write (591), per_cpu (500), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `cancel_work_sync` → `__cancel_work_sync` → `__flush_work` → `wait_for_common` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; indirect: `cancel_work_sync` → `__cancel_work_sync` → `__cancel_work` → `work_grab_pending` → `pwq_dec_nr_in_flight` → `kick_pool` → `try_to_wake_up`; assembly: `cancel_work_sync` → `__cancel_work_sync` |
| `__flush_work` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `__flush_work` → `wait_for_common` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; indirect: `__flush_work` → `wait_for_common` → `schedule_timeout` → `schedule` → `__schedule`; assembly: `__flush_work` |
| `smp_text_poke_batch_finish` | kernel_field_write (593), per_cpu (505), loop_no_static_bound (358), kernel_global_write (226), list_or_tree (219), rcu (219) | unavailable: `smp_text_poke_batch_finish` → `on_each_cpu_cond_mask` → `smp_call_function_many_cond` → `__do_trace_csd_function_entry` → `__SCT__tp_func_csd_function_entry`; indirect: `smp_text_poke_batch_finish` → `__text_poke`; assembly: `smp_text_poke_batch_finish` |
| `smp_text_poke_sync_each_cpu` | per_cpu (9), kernel_field_write (7), rcu (6), rcu_pointer_load_candidate (6), loop_no_static_bound (2), indirect_call (1) | unavailable: `smp_text_poke_sync_each_cpu` → `on_each_cpu_cond_mask` → `smp_call_function_many_cond` → `__do_trace_csd_function_entry` → `__SCT__tp_func_csd_function_entry`; indirect: `smp_text_poke_sync_each_cpu` → `on_each_cpu_cond_mask` → `smp_call_function_many_cond`; assembly: `smp_text_poke_sync_each_cpu` → `on_each_cpu_cond_mask` |
| `bpf_arch_text_poke` | kernel_field_write (604), per_cpu (506), loop_no_static_bound (361), kernel_global_write (228), list_or_tree (219), rcu (219) | unavailable: `bpf_arch_text_poke` → `__bpf_arch_text_poke` → `__mutex_lock_slowpath` → `__mutex_lock` → `__do_trace_contention_begin` → `__SCT__tp_func_contention_begin`; indirect: `bpf_arch_text_poke` → `__bpf_arch_text_poke` → `__mutex_unlock_slowpath` → `wake_up_q` → `try_to_wake_up`; assembly: `bpf_arch_text_poke` |
| `__kmalloc_noprof` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `__kmalloc_noprof` → `__do_trace_kmalloc` → `__SCT__tp_func_kmalloc`; indirect: `__kmalloc_noprof` → `slab_alloc_node` → `___slab_alloc` → `new_slab`; assembly: `__kmalloc_noprof` |
| `kfree` | kernel_field_write (591), per_cpu (499), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219), rcu (218) | unavailable: `kfree` → `__do_trace_kfree` → `__SCT__tp_func_kfree`; indirect: `kfree` → `free_large_kmalloc` → `_printk` → `vprintk_emit` → `__const_udelay`; assembly: `kfree` → `__do_trace_kfree` |
| `bpf_check` | kernel_field_write (880), per_cpu (569), loop_no_static_bound (551), pointer_traversal_candidate (386), kernel_global_write (276), list_or_tree (264) | unavailable: `bpf_check` → `__kmalloc_noprof` → `__do_trace_kmalloc` → `__SCT__tp_func_kmalloc`; indirect: `bpf_check` → `__bpf_free_used_maps`; assembly: `bpf_check` |
| `bpf_int_jit_compile` | kernel_field_write (643), per_cpu (537), loop_no_static_bound (390), kernel_global_write (254), list_or_tree (234), rcu (226) | unavailable: `bpf_int_jit_compile` → `__kmalloc_cache_noprof` → `__do_trace_kmalloc` → `__SCT__tp_func_kmalloc`; indirect: `bpf_int_jit_compile` → `bpf_jit_binary_pack_alloc`; assembly: `bpf_int_jit_compile` |

Raw `operations.json` retains every member, unproved member, idiom count, candidate-envelope membership, shortest witness, leaf-first layer and residual cycle/dependent set. Source effect labels are descriptive; they are not independent design targets or permission to call native code. All callees must be compiled too.

## Switching interpretation and limits

- Scheduling/RCU code must have admitted closures in the actual entry contexts. An RCU grace period alone is not a certificate that suspended task/interrupt frames or layout/code references are gone. The SSA wait census is partial caller-local state.
- Timer/work cancellation or flushing does not by itself establish an inverse effect. Callback identity, the owning registration, pending/fired state and already committed output must be accounted for. Drain progress and arrivals survive an abort; rollback cannot erase work that committed before the migration checkpoint.
- Instruction publication requires a verified compiled protocol and single-instruction KOperation semantics with CPU visibility and context arguments. Existing Linux text routines are source measurements only; no native patch path or post-codegen admission repair is built or proposed.
- Allocation closure size does not establish owned live-object enumeration, escaped reference migration or abstract-state preservation. The current generator theorem covers supported retained scalar values conditionally, not every kernel object.
- The stock verifier and JIT must eventually be compiled components themselves. Source graph sizes do not prove that bootstrap, self-admission or independent handover works. No custom verifier, interpreter, JIT or code cache is introduced.

The runtime implementation has not been selected/generated here. Additional hardware-entry, migration, input parking, object/reference discovery, effect ledger and handover functions are still missing, so a complete runtime dependency closure cannot yet be measured. This table is an evidence-backed diagnostic of known source work, not a claim that compiling its roots would suffice for safe switching.

Complete subsystem admissions / concurrent KVM switches: **0 / 0**. The current [STATUS.md](STATUS.md) headline and [MILESTONE.md](MILESTONE.md) candidate recommendation retain their scoped evidence. [Component-switching design](../../docs/idioms/component-switching.md), [effect catalog](../../docs/idioms/effect-ledger-catalog.md), [wait obligations](WAIT-CONTINUATIONS.md).

Raw: `results/m2-switching-operation-closures-20261007.tar.gz`; Python reads structured C++ census output only. No source/IR text parsing or product lowering. Archive payloads are read back and hash-checked before expanded own output is removed.
