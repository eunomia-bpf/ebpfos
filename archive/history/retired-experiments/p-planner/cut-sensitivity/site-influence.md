# Pipe cut: one matched site drives the weight-sensitive placement

The previous all-site scaling moved ten pipe combined-cut functions outside
at 2× E2 dynamic counts. `cut_site_influence.py` held every other measured
count at its 1× value and varied each of the 16 matched field keys in turn.
Those keys sum to 20 matched executions. Only one key changed the placement:
`pipe.c:alloc_pipe_info`, `task_struct.cred` read at source line 796, observed
once in E2's earlier `busybox_dd_cat` KVM workload.

| That key's count | Combined crossings after cut | Optimizable cut cost | Changed from committed cut |
| ---: | ---: | ---: | --- |
| 0 | 273 | 124 | No |
| 1 (committed) | 273 | 125 | No |
| 2 | 275 | 126 | 10 functions, 9 field sites, 9 imports |
| 3 or 10 | 275 | 126 | Same placement as count 2 |

Increasing any of the other 15 keys alone to 2×, 3× or 10× left the
committed placement intact. The committed cut crosses this one `cred` read;
under the stated edge weights, holding that placement while adding one
execution would raise its cost from 125 to 126. The alternative also costs
126 at count 2, so the solver's tie choice matters there. At count 3, the
held placement would cost 127 and the alternative remains 126. In that
alternative, `alloc_pipe_info` and nine helpers leave the cut, eight exact
`pipe_inode_info` sites become crossings, and the `cred` site stops crossing.
This is a planning sensitivity, not evidence that the alternative preserves
pipe initialization semantics or that the single E2 observation predicts
another workload.

Raw per-key cases are in `results/p-cut-influence-20261002/pipe.tsv`.
The script checks the 1× baseline against the committed `contract.yaml` and
does not change it. No new guest was run; E2's original dynamic count came
from a real KVM trace. No component was admitted or executed in this step.
Arena compat isolation is not verification.

Reproduce from the repository root with:

```sh
python3 tools/componentizer/plan/cut_site_influence.py \
  --ir results/p-planner-20261001/ir \
  --inventory results/p-planner-20261001/inventory \
  --dynamic archive/history/retired-experiments/e2-ownership/scale-dynamic-sites.tsv \
  --solver results/p-planner-20261001/mincut \
  --reference-contract archive/experiments/p-planner/contract.yaml \
  --object pipe --out results/p-cut-influence-20261002/pipe.tsv
```
