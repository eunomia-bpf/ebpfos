# Pruning unreachable native data after P lowering

The whole-kernel driver now has an optional `--prune-dead-data` pass. Starting
at the extracted BPF entry and required license/map data, it follows direct
calls, global operands and live initializers. It internalizes definitions
outside that reachable graph, then LLVM `globaldce` removes them. It does not
change instructions in reachable functions or replace a live native address.

The exact clean pinned `08c459978` image and Clang/LLVM 18.1.3 IR were used
for paired runs of the same 16 functions. Both used committed F/P/U/arena
revision `1729acef`, the round-16 P table, bound imports, matching KOperation
BTF IDs and BTF line normalization. Every emitted object was submitted to
the stock verifier in a real four-vCPU KVM guest; both loops reached
`F_GUEST_END`.

| Outcome among 16 functions | Without pruning | With pruning |
| --- | ---: | ---: |
| BPF objects emitted | 16 | 16 |
| First missing-BTF failures | 14 | 8 |
| Verifier pointer-type failures | 0 | 5 |
| Verifier invalid-access failures | 0 | 1 |
| Stock verifier admissions | 2 | 2 |

Six roots (`pid_vnr`, `in_group_p`, `mutex_trylock`,
`memalloc_apply_gfp_scope`, `unmapped_area_topdown`, `inode_init_owner`)
lost the copied `current_task → init_task → init_stack` dependency. Their
unpruned ELFs all had an `init_stack` undefined symbol; their pruned ELFs
have none and are 58–60 KB smaller. Five now fail verifier pointer-type
checks and one fails invalid access. The four live native ops-table refs
retain their callback imports and still fail external BTF resolution.
`__file_ref_put` and `task_work_match` pass in both runs. The three scalar
data roots and one assembly-backed call remain unresolved.

Raw IR probes, object files, per-function rows and both guest logs:
`results/m2-prune-unit-20261002/`. This is load admission for synthetic
entries, not live component execution. Arena compat isolation is not
verification.
