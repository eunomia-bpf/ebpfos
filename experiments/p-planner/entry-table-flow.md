# Direct-call table-parameter flow (2026-10-02)

`table_parameter_flow.cpp` follows a selected pointer parameter through exact
SSA uses and uniquely resolved direct calls in saved Kbuild LLVM IR. It reports
direct stores to constant-offset struct GEPs. The planner checks each resulting
struct size and offset against the matching-image BTF member and the table's
typed initializer, then adds `callee_state_flow_candidate` to `contract.yaml`.

| Table use | Direct-call path | Store destination |
| --- | --- | --- |
| eventfd `anon_inode_getfile_fmode` arg 1 | `anon_inode_getfile_fmode → alloc_file_pseudo → file_init_path` | `file.f_op`, byte 8 |
| pipe `alloc_file_clone` arg 2 | `alloc_file_clone → file_init_path` | `file.f_op`, byte 8 |
| pipe `alloc_file_pseudo` arg 4 | `alloc_file_pseudo → file_init_path` | `file.f_op`, byte 8 |

All stores are LLVM field index 2 in a 184-byte `struct file`. The same-image
BTF names `f_op` as a `file_operations *` at byte 8 in all three size-matched
variants. These are three uses but one provider store instruction. The saved
Clang 18.1.3 Kbuild commands replayed `fs/anon_inodes.c` and `fs/file_table.c`;
the root list, IR, trace TSV, replay log, and regenerated planner output are
under `results/p-table-flow-20261002/`.

The trace does not follow a pointer through memory, PHIs, selects, indirect
calls, or unresolved external calls. It does not establish that the table
reaches a live registered file or prove aliasing, lifetime, or update safety.
No new guest run or verifier admission is claimed. After removing only the
three new flow fields, the contract equals the previous contract; eight
committed planner tables, including cut and 337-candidate coverage, are byte
identical.
