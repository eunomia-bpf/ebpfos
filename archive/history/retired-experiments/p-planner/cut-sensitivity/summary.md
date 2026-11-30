# Weighted cut sensitivity, four selected targets

`cut_sensitivity.py` reused the saved in-Kbuild E2 ownership and P inventory
records, the same min-cut solver, and E2's earlier KVM execution counts. It
recomputed local and combined cuts with the matched dynamic counts scaled by
0, 1, 2 and 10; every exact site retains its static weight of one. The 1×
combined function placements, field crossings, imports and before/after counts
match the committed `contract.yaml` for all four targets. Later contract
service/type annotations are outside this topology comparison.

| Target | Matched E2 executions at 1× | Combined crossings at 0× / 1× / 2× / 10× | Placement change from 1× |
| --- | ---: | --- | --- |
| eventfd | 12 | 34 / 34 / 34 / 34 | None |
| pipe | 20 | 273 / 273 / 275 / 275 | 10 functions leave at 2× and 10× |
| brd | 0 | 4 / 4 / 4 / 4 | None; no matched dynamic weight |
| dummy | 0 | 5 / 5 / 5 / 5 | None; no matched dynamic weight |

All four local cuts retain their original before/after counts. At 2×, pipe's
combined cut moves `alloc_pipe_info` and nine functions in its helper region
outside. Relative to the committed cut, eight exact `pipe_inode_info` field
sites become crossings, one `task_struct.cred` site stops crossing, two imports
are added and seven are removed. Pipe's two-site combined reduction therefore
disappears: 275 → 275. At 10× the same placement remains. This shows that the
pipe boundary choice depends on the relative weight assigned to this earlier
workload; the scaled counts are sensitivity cases, not additional execution
measurements or a prediction of another workload.

Raw `sensitivity.tsv` and exact changed sites in `changes.tsv` are under
`results/p-cut-sensitivity-20261002/`. This step did not boot a new
guest, change `contract.yaml`, admit a component, or establish ownership,
locking or pointer lifetime. The dynamic counts came from E2's earlier real
KVM trace. Arena compat isolation is not verification.

Reproduce from the repository root with:

```sh
python3 tools/componentizer/plan/cut_sensitivity.py \
  --ir results/p-planner-20261001/ir \
  --inventory results/p-planner-20261001/inventory \
  --dynamic archive/history/retired-experiments/e2-ownership/scale-dynamic-sites.tsv \
  --solver results/p-planner-20261001/mincut \
  --reference-contract archive/experiments/p-planner/contract.yaml \
  --out results/p-cut-sensitivity-20261002/sensitivity.tsv
```
