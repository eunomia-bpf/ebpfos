# Missing external BTF symbols in the clean BusyBox census

The generic extern audit joins each libbpf `failed to find BTF for extern`
message with the exact Clang LTO IR function inventory and `llvm-nm` symbol
table. On the clean pinned `08c459978` image, all 14 missing-BTF first
failures have a symbol in the retained four-vCPU KVM guest log:

| Matching IR status | Rows | First missing symbols |
| --- | ---: | --- |
| Defined function in linked IR | 4 | `enqueue_task_fair`, `page_cache_pipe_buf_confirm`, `noop_dirty_folio`, `bad_inode_lookup` |
| Text symbol supplied by module assembly, without an IR body | 1 | `__SCT__apic_call_send_IPI` |
| No definition in linked IR | 9 | `init_stack` (6), `jiffies` (2), `phys_base` (1) |

These are the **first** libbpf failures for each object, not a complete list
of unresolved references. The four same-IR functions are addresses in global
records; blindly copying every initializer target made selected closure
sizes reach 11,189 definitions and did not produce a new verifier admission
(`extern-closure.md`). The nine symbols absent from the linked IR need
explicit typed kernel data effects or handle access if their semantics are
required. The module-assembly target needs its own typed call boundary.
The audit makes no verifier or execution claim. Arena compat isolation is
not verification.

Raw per-function classification: `results/m2-busybox-clean-line-census-20261002/externs.tsv`.
Matching image, compiler and guest evidence: `clean-line-pinned.md`.
