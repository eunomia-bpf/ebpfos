# Wait wakeup handover: source obligations — 2026-10-07

**Headline unchanged: 70/21,462 confirmed closure-complete.** No wait/restart/handover closure or concurrent KVM switch is admitted by this report. Complete subsystem admissions / switches remain **0 / 0**.

The [handover argument](../../docs/idioms/wait-handover.md) distinguishes coalescible task-readiness notifications from conserved source inputs and completed operation progress. It preserves the source predicate check, task state and registration protocol; it does not generate a replacement wait queue.

Z3 5.1.0.0 returns **10 UNSAT conditional queries and 4 SAT missing-premise controls**. These sequential linearization/Boolean formulas assume source ordering, compatible non-exclusive wakeups, stable synchronized notification handover and serialized resume ownership. They do not prove Linux memory ordering, fairness, exclusive wake selection, arbitrary callback keys, code lowering or a KVM switch.

## Original source-operation direct envelopes

The original saved canonical LLVM census supplies these counts; source files at the exact pinned kernel commit are archived for human review. Every known direct callee is included. Callback targets/assembly/unknown indirect edges remain obligations, so open rows have no exact complete-closure size. Scoped admitted members are private-leaf evidence, not admission of these callers.

| Source operation | Known direct names | Scoped admitted members | Unavailable | Indirect functions | Assembly functions |
| --- | ---: | ---: | ---: | ---: | ---: |
| `prepare_to_wait_event` | 10 | 0 | 3 | 0 | 7 |
| `finish_wait` | 10 | 0 | 3 | 0 | 7 |
| `remove_wait_queue` | 8 | 0 | 2 | 0 | 5 |
| `__wake_up_common` | 1 | 0 | 0 | 1 | 0 |
| `autoremove_wake_function` | 204 | 1 | 14 | 20 | 96 |
| `default_wake_function` | 204 | 1 | 14 | 20 | 95 |
| `try_to_wake_up` | 203 | 1 | 14 | 20 | 95 |
| `wake_up_process` | 204 | 1 | 14 | 20 | 95 |
| `wait_woken` | 1184 | 10 | 99 | 110 | 700 |
| `woken_wake_function` | 204 | 1 | 14 | 20 | 96 |

## Source closure witnesses

| Root | Structural witness | Top unresolved idiom candidates |
| --- | --- | --- |
| `prepare_to_wait_event` | unavailable: `prepare_to_wait_event` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; assembly: `prepare_to_wait_event` | per_cpu (7), kernel_field_write (5), kernel_global_write (3), lock_acquire (3), lock_interrupt_state (3) |
| `finish_wait` | unavailable: `finish_wait` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; assembly: `finish_wait` | per_cpu (7), kernel_field_write (5), kernel_global_write (3), lock_acquire (3), lock_interrupt_state (3) |
| `remove_wait_queue` | unavailable: `remove_wait_queue` → `_raw_spin_lock_irqsave` → `queued_spin_lock_slowpath` → `__do_trace_contention_begin.5500` → `__SCT__tp_func_contention_begin`; assembly: `remove_wait_queue` → `_raw_spin_lock_irqsave` | per_cpu (5), kernel_field_write (4), kernel_global_write (3), lock_acquire (3), lock_interrupt_state (3) |
| `__wake_up_common` | indirect: `__wake_up_common` | container_of_candidate (1), indirect_call (1), list_or_tree (1), loop_no_static_bound (1) |
| `autoremove_wake_function` | unavailable: `autoremove_wake_function` → `try_to_wake_up` → `__do_trace_sched_wakeup` → `__SCT__tp_func_sched_wakeup`; indirect: `autoremove_wake_function` → `try_to_wake_up`; assembly: `autoremove_wake_function` | per_cpu (69), kernel_field_write (64), loop_no_static_bound (57), kernel_global_write (30), rcu (25) |
| `default_wake_function` | unavailable: `default_wake_function` → `try_to_wake_up` → `__do_trace_sched_wakeup` → `__SCT__tp_func_sched_wakeup`; indirect: `default_wake_function` → `try_to_wake_up`; assembly: `default_wake_function` → `try_to_wake_up` | per_cpu (69), kernel_field_write (63), loop_no_static_bound (57), kernel_global_write (30), rcu (25) |
| `try_to_wake_up` | unavailable: `try_to_wake_up` → `__do_trace_sched_wakeup` → `__SCT__tp_func_sched_wakeup`; indirect: `try_to_wake_up`; assembly: `try_to_wake_up` | per_cpu (69), kernel_field_write (63), loop_no_static_bound (57), kernel_global_write (30), rcu (25) |
| `wake_up_process` | unavailable: `wake_up_process` → `try_to_wake_up` → `__do_trace_sched_wakeup` → `__SCT__tp_func_sched_wakeup`; indirect: `wake_up_process` → `try_to_wake_up`; assembly: `wake_up_process` → `try_to_wake_up` | per_cpu (69), kernel_field_write (63), loop_no_static_bound (57), kernel_global_write (30), rcu (25) |
| `wait_woken` | unavailable: `wait_woken` → `__do_trace_sched_set_state_tp` → `__SCT__tp_func_sched_set_state_tp`; indirect: `wait_woken` → `schedule_timeout` → `schedule` → `__schedule`; assembly: `wait_woken` | kernel_field_write (592), per_cpu (500), loop_no_static_bound (357), kernel_global_write (224), list_or_tree (219) |
| `woken_wake_function` | unavailable: `woken_wake_function` → `try_to_wake_up` → `__do_trace_sched_wakeup` → `__SCT__tp_func_sched_wakeup`; indirect: `woken_wake_function` → `try_to_wake_up`; assembly: `woken_wake_function` | per_cpu (69), kernel_field_write (63), loop_no_static_bound (57), kernel_global_write (30), rcu (25) |

Rows overlap. A missing body or target is a structural obligation, not a measured load failure. No native callback registration, dispatcher, per-call switch counter or product-path Python is introduced. The runtime still needs the complete compiled synchronization, scheduler, wait-state migration, frame/registration discovery and publication/handover closures.

[Current STATUS](STATUS.md), [subsystem candidates](MILESTONE.md), [wait operands](WAIT-EFFECTS.md), [component switching](../../docs/idioms/component-switching.md).

Raw: `results/m2-wait-handover-20261007.tar.gz`; solver formulas/countermodels, exact report scripts, pinned source files and complete direct-closure JSON are retained. Payloads are independently read back before deleting own expanded results. Python orchestrates/reports structured LLVM-census data only; no source/IR parsing.
