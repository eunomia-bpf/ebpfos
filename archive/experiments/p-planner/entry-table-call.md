# Same-build parameters for ops-table call uses (2026-10-02)

The in-Kbuild inventory now records the zero-based LLVM argument index for
each direct call that receives a constant typed table address. The selected
eventfd and pipe tables have three such uses:

| Object | Callee | Table argument | Provider |
| --- | --- | ---: | --- |
| eventfd | `anon_inode_getfile_fmode` | 1 | `fs/anon_inodes.c` |
| pipe | `alloc_file_clone` | 2 | `fs/file_table.c` |
| pipe | `alloc_file_pseudo` | 4 | `fs/file_table.c` |

For all three, same-build consumer and provider object DWARF have the same
full C declaration, with `const file_operations *` at that index. The
planner image's BTF FUNC prototype has the same argument count and a pointer
to `file_operations` at that index. `contract.yaml` carries the argument
index, provider, C parameter names, same-image BTF FUNC/prototype IDs and
bounded status under `entry_table_uses[].callee_parameter_evidence`.

Only these call-argument fields differ from the prior contract. Eight
committed planner tables, including the boundary and 337-candidate coverage
tables, compare byte-for-byte. The Clang 18.1.3 replayed inventory and IR,
per-call comparison, BTF probe output and regenerated contract are under
`results/p-table-call-20261002/`.

This establishes the parameter shape at each call. It does not prove where
the callee later stores the pointer, that the table reaches a live registered
file, or that object lifetime and update semantics are safe. The BTF FUNC
IDs are type evidence, not callable-kfunc admission. This was static compile
evidence; no guest execution or verifier admission is claimed.
