# File-assembly obligations in subsystem closures — 2026-10-07

**Headline unchanged: 87/21,462 confirmed closure-complete.** No new compiler/admission/execution result is inferred. Complete subsystem admissions / concurrent KVM switches remain **0/0**.

This joins the original read-only LLVM census and the candidate MC dependency envelopes with P-ASM's structured original-image file-assembly census. The sets have exactly the same 497 image names without IR definitions; source aliases and names reached only in inline assembly are retained separately. The current persistent ELF discrepancy remains. P-ASM extracts the ELF from the pinned image and uses its saved linker-map extents; this report does not replace the ELF or denominator.

## Candidate unavailable-body attribution

| Candidate | MC envelope names | Unavailable | Static-call entries | Matched object sources | IR aliases | Module aliases | Decoded, source unresolved | No extent | Outside image set |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pipes | 3066 | 145 | 134 | 11 | 0 | 0 | 0 | 0 | 0 |
| ramfs file operations | 2686 | 150 | 139 | 11 | 0 | 0 | 0 | 0 | 0 |
| tmpfs file operations | 2637 | 145 | 133 | 12 | 0 | 0 | 0 | 0 | 0 |
| tty line discipline + console write | 3207 | 144 | 133 | 11 | 0 | 0 | 0 | 0 | 0 |
| ramfs construction + lifecycle | 3149 | 152 | 141 | 11 | 0 | 0 | 0 | 0 | 0 |
| tmpfs construction + lifecycle | 3192 | 147 | 135 | 12 | 0 | 0 | 0 | 0 | 0 |
| tty + console construction + lifecycle | 4173 | 145 | 134 | 11 | 0 | 0 | 0 | 0 | 0 |
| eventfd | N/A: disabled | — | — | — | — | — | — | — | — |

Columns partition each candidate's unavailable names. They do not remove an unavailable-body barrier: an assembled source match, IR alias or decoded extent still requires complete semantic compilation, typed entry/callee links and stock admission in the actual caller context. Names outside the original image set remain obligations too. Rows overlap; static callback/assembly expansion is conservative and incomplete, not an exact dynamic call closure.

## Original image-wide attribution

| Attribution | Missing image bodies |
| --- | ---: |
| mutable_static_call_entry | 374 |
| matching_object_source | 69 |
| decoded_unattributed_extent | 4 |
| module_alias_with_body | 47 |
| ir_alias_with_body | 2 |
| no_complete_extent | 1 |

Module-assembly aliases have an existing C IR target and a recorded equal address/size in the saved image. They are additional names, not additional implementations or admissions; configured alias linking and entry ABI remain open. [Module-store review](MODULE-STORE-REVIEW.md) qualifies only the original plain store helper in a private buffer context. Exception entry, no-op body retention and existing callers retain their own obligations. This attribution table retains the original missing-IR set; the compiled-body overlay is measured separately in IDIOMS.md.


The 374 `__SCT__` names are Linux module-assembly static-call entries, not 374 ordinary `.S` implementations. Their macro-family attribution comes from the P-ASM source census; a display name does not identify the originating translation unit. Decoding the initial jump does not exhaust its runtime-selected target set. Source candidates compare exact sizes and every non-relocation byte; relocation targets and runtime alternative selection remain separate obligations.

| Missing image name | Original direct closures reaching it | Attribution |
| --- | ---: | --- |
| `__SCT__tp_func_contention_begin` | 12110 | mutable_static_call_entry |
| `__SCT__tp_func_contention_end` | 12110 | mutable_static_call_entry |
| `__SCT__tp_func_cap_capable` | 11678 | mutable_static_call_entry |
| `__SCT__tp_func_ipi_send_cpu` | 11211 | mutable_static_call_entry |
| `__SCT__tp_func_sched_wake_idle_without_ipi` | 11124 | mutable_static_call_entry |
| `__SCT__tp_func_csd_queue_cpu` | 11093 | mutable_static_call_entry |
| `__SCT__apic_call_send_IPI_self` | 11080 | mutable_static_call_entry |
| `__SCT__apic_call_wait_icr_idle` | 11080 | mutable_static_call_entry |
| `__SCT__tp_func_sched_set_need_resched_tp` | 11009 | mutable_static_call_entry |
| `__SCT__tp_func_sched_migrate_task` | 10985 | mutable_static_call_entry |
| `__SCT__tp_func_softirq_raise` | 10981 | mutable_static_call_entry |
| `__SCT__tp_func_sched_wakeup` | 10979 | mutable_static_call_entry |

These are overlapping structural reach counts, not measured workload call rates or the number of callers a compiler fix would admit. Every caller still needs its full closure and entry context checked. Original direct counts omit calls hidden in assembly.

## Consequences for switching

A mutable Linux static-call binding is part of the code-reference/publication set. Its permitted compiled targets, all callers and source update operations must be discovered; a source register/unregister-pair catalog alone cannot supply that set. Rebinding a shared call target while an old task can later call it would tear a whole-call epoch. Direct-patch publication therefore follows closure of affected entries and complete drain; rollback restores bindings from the drained checkpoint. Hardware/task contexts, references held by suspended frames, and alternatives/fault metadata cannot be excluded using the boot-time jump bytes.

The pipe envelope includes matching source candidates for both preemption scheduler thunks and the user-copy alternative. The thunks' scheduler callees and the copy's fault/alternative contracts remain open, as the actual RCU/user-memory compiler diagnostics show. No native dispatcher, per-call version lookup or counter, synthetic switch or wrapper is proposed. Components the switch uses need the same complete compiled closures and independent handover.

Pipes remain the smallest measured construction/lifecycle envelope (3,066 known names); exact complete size remains unresolved. Eventfd stays disabled. Candidate sizes, original idiom coverage and admission evidence are unchanged. [MILESTONE.md](MILESTONE.md), [P-ASM census](../p-asm-files/CENSUS.md), [switching design](../../docs/idioms/component-switching.md).

Raw: `results/m2-fill-source-effects-round-20261007.tar.gz`, containing the frozen structured source censuses, exact candidate member sets, source-attribution join and report script. Python reports structured C++ LLVM/MC output only; no source/IR text parsing or generation. No new KVM execution is claimed. Own compressed payloads are individually read back before expanded output removal.
