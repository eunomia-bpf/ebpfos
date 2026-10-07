# Pointer observations and layout-migration contracts

Canonical `20261006-2d3e88d9f`, original LLVM18.1.3 IR. Read-only C++ LLVM pass; no compiler lowering, admission or switching execution.

**10,821/20,965 IR definitions contain explicit pointer-observation/address-encoding records; 710 occur among the 1,012 traced BusyBox functions.** Counts below overlap across classes; they are potential semantic obligations, not verified blockers or inferred migration failures.

Excluding bodies with only syntactic NULL comparisons leaves 5,858 functions (437 traced) with other observations or constant address origins. This exclusion does not establish that a runtime operand is non-NULL.

| IR observation | Sites | Functions | Traced functions |
| --- | ---: | ---: | ---: |
| `encoded_arithmetic` | 9,639 | 2,665 | 191 |
| `encoded_assembly_argument` | 190 | 127 | 11 |
| `encoded_call_argument` | 953 | 656 | 40 |
| `encoded_comparison` | 2,458 | 1,106 | 79 |
| `encoded_control` | 180 | 107 | 7 |
| `encoded_reconstruction` | 3,450 | 1,785 | 143 |
| `encoded_return` | 480 | 480 | 35 |
| `encoded_store` | 1,344 | 645 | 38 |
| `pointer_equality` | 5,776 | 2,637 | 255 |
| `pointer_null_comparison` | 21,560 | 8,482 | 548 |
| `pointer_order` | 3,186 | 1,517 | 94 |
| `pointer_to_integer` | 6,340 | 2,686 | 201 |

## First-milestone dependency envelopes

Joined by containing-function name to the recorded construction/lifecycle plus assembly dependency envelopes. Counts include shared core bodies and overlap across columns. They neither attribute an observation to a changed type nor complete an unresolved closure.

| Candidate | Known envelope functions | Bodies with records beyond NULL-only | Pointer equality | Pointer order | Encoded flow |
| --- | ---: | ---: | ---: | ---: | ---: |
| pipes | 3,066 | 1,058 | 584 | 275 | 615 |
| ramfs construction + lifecycle | 3,149 | 1,075 | 590 | 273 | 630 |
| tmpfs construction + lifecycle | 3,192 | 1,106 | 603 | 286 | 649 |
| tty + console construction + lifecycle | 4,173 | 1,326 | 758 | 368 | 718 |
| eventfd | config disabled | — | — | — | — |

## Interpretation and limits

Pointer equality without a syntactic NULL constant and pointer ordering are explicit observations of addresses. NULL comparisons are reported separately: retaining NULL and valid non-NULL targets generally preserves that observation, but the census does not prove validity. Equal logical object/selector edges are insufficient to preserve comparisons between different selectors; moving a member to offset zero can change equality with its containing object.

Every explicit `ptrtoint` instruction and constant-expression origin used in a function seeds syntactic integer data flow through casts, arithmetic, PHI/select values, freeze and vector operations. Comparisons, arithmetic, stored/atomic values, returned integers, call/assembly arguments, reconstructed pointers and direct encoded control conditions are reported. Bitwise arithmetic may encode tags or hashes; the pass does not assign either semantic meaning from opcode or callee names. Select conditions do not taint their selected values. A single site is counted once per category even when several origins reach it.

Flow stops at memory writes/reads, call boundaries and integer-to-pointer reconstruction. No interprocedural or memory-based alias/encoding recovery is performed; a loaded address-bearing integer, opaque assembly result, global initializer, erased address computation or external device address can remain absent. Constant-expression origins are retained separately from instruction site counts. Inlined debug locations identify the containing IR body and the recorded source position, not a source caller proof. The pass preserves all analyses and produces no modified IR.

These counts do not identify a complete holder inventory, the particular BTF type observed, a live object, ownership, synchronization or a safe layout edit. Before relocation, the migration contract must preserve every required address observation or establish that it is outside the interface abstraction. Persisted hashes/keys, exported numeric addresses and address-bearing registrations need their own current-state transformation and holder authority; silently keeping their bytes is insufficient. Ordinary execution gains no new handle, lookup, tag or per-call check from this analysis.

## Largest traced observation bodies

| Containing IR function | Recorded sites | Categories |
| --- | ---: | --- |
| `handle_mm_fault` | 102 | encoded_arithmetic, encoded_comparison, encoded_reconstruction, encoded_store, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `__zap_vma_range` | 93 | encoded_arithmetic, encoded_call_argument, encoded_comparison, encoded_reconstruction, encoded_store, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `select_task_rq_fair` | 75 | encoded_arithmetic, encoded_reconstruction, pointer_equality, pointer_null_comparison |
| `sched_balance_rq` | 64 | encoded_arithmetic, encoded_reconstruction, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `copy_page_range` | 50 | encoded_arithmetic, encoded_call_argument, encoded_comparison, encoded_reconstruction, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `__get_user_pages` | 49 | encoded_arithmetic, encoded_comparison, encoded_control, encoded_reconstruction, encoded_return, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `attach_recursive_mnt` | 43 | encoded_comparison, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `create_elf_tables` | 40 | encoded_arithmetic, encoded_assembly_argument, encoded_call_argument, encoded_comparison, encoded_reconstruction, encoded_store, pointer_null_comparison, pointer_to_integer |
| `do_exit` | 38 | encoded_reconstruction, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `__send_signal_locked` | 33 | encoded_arithmetic, encoded_control, encoded_reconstruction, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `__dequeue_entity` | 32 | encoded_arithmetic, encoded_comparison, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `anon_vma_interval_tree_remove` | 32 | encoded_arithmetic, encoded_comparison, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `free_unref_folios` | 32 | encoded_arithmetic, encoded_call_argument, encoded_comparison, encoded_reconstruction, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `link_path_walk` | 32 | encoded_arithmetic, encoded_call_argument, encoded_return, encoded_store, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `switch_mm_irqs_off` | 32 | encoded_arithmetic, encoded_assembly_argument, encoded_call_argument, encoded_comparison, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `vma_interval_tree_remove` | 32 | encoded_arithmetic, encoded_comparison, encoded_store, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `__vmap_pages_range_noflush` | 31 | encoded_arithmetic, encoded_assembly_argument, encoded_call_argument, encoded_comparison, encoded_store, pointer_null_comparison, pointer_to_integer |
| `get_page_from_freelist` | 31 | encoded_arithmetic, encoded_call_argument, encoded_comparison, encoded_reconstruction, pointer_equality, pointer_null_comparison, pointer_to_integer |
| `uprobe_mmap` | 31 | encoded_arithmetic, encoded_comparison, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |
| `copy_process` | 30 | encoded_comparison, encoded_reconstruction, pointer_equality, pointer_null_comparison, pointer_order, pointer_to_integer |

Raw:`results/m2-pointer-observations-20261007.tar.gz` retains every recorded function, instruction ordinal, opcode, operands and source location. [Switching design](../../docs/idioms/component-switching.md#pointer-observations-arrivals-and-reverse-updates) states the semantic obligation. [STATUS.md](STATUS.md) retains the unchanged scoped source headline and zero complete subsystem/switch counts.
