# Immediate uses of returned table-bearing files (2026-10-02)

`table_return_uses.cpp` scans saved consumer LLVM IR for direct calls receiving
each typed table global, then reports immediate SSA uses of each call's returned
pointer. It follows pointer casts and freezes, and stops at calls and memory
stores. Its TSV is an optional `--table-return-report` input to the planner;
`contract.yaml` carries the rows as `caller_result_uses`.

| Table-bearing call | Observed immediate result use |
| --- | --- |
| eventfd `anon_inode_getfile_fmode` | `do_eventfd` passes the result as `fd_install` argument 1 |
| pipe `alloc_file_clone` | `create_pipe_files` stores the result at output argument 0, byte 0 |
| pipe `alloc_file_pseudo` | `create_pipe_files` passes the result to `alloc_file_clone` argument 0, stores it at output argument 0, byte 8, and passes it to `fput` on an error path |

The two pipe output stores are memory escapes; this analysis does not follow
the later loads in `do_pipe_flags` or infer that either stored pointer reaches
`fd_install`. The eventfd call is an observed direct SSA use, not a proof of
successful registration, table lifetime, or safe update. The root list,
result TSV and regenerated contract are under `results/p-table-flow-20261002/`;
the saved Clang 18.1.3 consumer IR is under
`results/p-table-field-20261002/ir/`. No new guest run or verifier admission
is claimed. Only the three `caller_result_uses` fields change in the contract;
the eight committed planner tables are byte identical.
