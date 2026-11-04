# Read-only indirect-call target census

Source: `20261006-2d3e88d9f`, LLVM18.1.3 original linked IR. [Archived-run analysis and CSV](../../archive/history/data/m2-call-targets-20261007.tar.gz.md); raw removed after publication.

**4 formerly indirect sites in 4 functions have complete statically known target sets.** 3464 sites in 2192 functions remain unresolved. 0 configured-image roots gain a structurally closed graph (all known target alternatives, no unavailable body, unresolved target or inline assembly); none are inferred compiled or admitted.

This C++ LLVM pass only measures. It does not generate dispatch, change instructions, classify a direct BPF call, bind native code, or prove call context/ABI/admission. Target sets contain **all** PHI/select alternatives; cyclic, partial, null/undefined, signature-mismatched and unknown inputs stay open. Loads resolve only from an immutable definitive initializer at a constant address/offset, through LLVM constant folding; atomic/volatile loads and mutable/interposable/externally initialized globals stay open. Analysis limits leave large flows unresolved. Mutable ops tables and runtime callback registrations are not inferred from initializers.

The existing headline and conditional idiom coverage use the original conservative graph. This supplementary known-target graph expands candidate dependencies without assigning an unknown callee an empty idiom set or promoting a statically known target to a verified program. Every newly exposed callee still needs its own idiom census and same-program admission. Neither the conservative callback envelope nor this expansion is an exact dynamic closure.

## Complete target-set sites

| Function | IR instruction ordinal | Forms | Every possible target |
| --- | ---: | --- | --- |
| `irq_thread` | 290 | phi | irq_forced_thread_fn, irq_thread_fn |
| `rcu_gp_fqs_loop` | 249 | select | rcu_watching_snap_recheck, rcu_watching_snap_save |
| `bpf_obj_pin_user` | 125 | phi | bpf_mklink, bpf_mkmap, bpf_mkprog |
| `i8042_probe` | 328 | phi | i8042_enable_aux_port, i8042_enable_mux_ports |

## Remaining unknowns

Reasons overlap when a merged value has several unknown alternatives.

| Reason | Sites |
| --- | ---: |
| nonconstant_load_address | 2645 |
| ordered_load | 313 |
| unknown_operand | 265 |
| mutable_global | 242 |
| null_target | 7 |

## Newly structurally closed configured roots

None.
