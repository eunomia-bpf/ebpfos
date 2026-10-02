# Linked-IR use paths for first missing-BTF symbols

The 14 first missing-BTF symbols in the clean pinned `08c459978` BusyBox
census were traced through operand globals and their initializer dependencies
in the exact Clang/LLVM 18.1.3 linked IR. The audit follows direct calls from
each root. Its 16 rows include three `current_task` call sites in one root.

| Roots | Missing symbol and dependency | Executed IR use |
| ---: | --- | --- |
| 6 | `current_task → init_task → init_stack` | x86 per-CPU current-task call operand |
| 3 | `fair_sched_class`, `shmem_aops`, `bad_inode_ops` → callback | compare native table address |
| 1 | `page_cache_pipe_buf_ops` → callback | store native table address |
| 2 | `jiffies` | volatile scalar load |
| 1 | `phys_base` | scalar load |
| 1 | `__SCT__apic_call_send_IPI` | direct assembly-backed call |

For the six `init_stack` roots, the emitted ELF has an `init_stack`
relocation in the copied `init_task` data initializer. The corresponding
`current_task` instruction was already lowered by P's KOperation rule, so
this is a dead-data retention issue after lowering. For example, `pid_vnr`
has a `.rel.data` relocation for `init_stack`; its source instruction is the
`%gs` current-task read. A pass may remove a definition only after proving
that no remaining instruction or live initializer reaches it.

The four ops-table cases require native address identity: three comparisons
and one stored address. Pruning them would change live source semantics; they
need typed native reference effects or handles. The scalar reads and assembly
call are separate effect kinds. This host-side IR audit explains earlier
matching-image KVM load failures; it makes no new compilation or verifier
admission claim. Arena compat isolation is not verification.

Raw operand paths and source instructions:
`results/m2-extern-use-20261002/uses.tsv`. Earlier guest failure log:
`results/m2-busybox-clean-line-census-20261002/census/guests/0/guest.log`.
