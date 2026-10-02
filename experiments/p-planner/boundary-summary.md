# Lane P boundary planner, 2026-10-02

The in-Kbuild E2 ownership pass and P ops inventory provide exact IR access sites, direct call sites, and typed constant ops slots. The planner discovers local entries, closes over local direct calls and known callback targets, and uses a weighted source/sink min-cut. Declared private structs are pinned inside; other encountered structs are pinned outside. Each exact access costs one static site plus the matched E2 KVM execution count. `contract.yaml` is a planning contract for Z, M1 and M2, not an admitted component.

| Target | Ops slots resolved / unresolved | Functions inside / outside | Crossings before → after | L1 / handle / inline / unresolved |
|---|---:|---:|---:|---:|
| eventfd | 5 / 1 | 18 / 18 | 25 → 25 | 0 / 24 / 29 / 1 |
| pipe | 7 / 1 | 50 / 48 | 253 → 253 | 5 / 235 / 95 / 13 |
| brd | 1 / 0 | 30 / 49 | 7 → 7 | 0 / 4 / 42 / 3 |
| dummy | 7 / 2 | 13 / 14 | 5 → 5 | 0 / 5 / 6 / 0 |

Counts are exact IR sites and call sites, not runtime calls. Inlined helper sites are inside the cut, so they do not contribute to the crossing totals. E2 dynamic weights came from its earlier real KVM trace in `experiments/e2-ownership/scale-dynamic-sites.tsv`; this planner rerun did not execute a guest. The cut did not reduce the counted crossings on these four targets. Unmapped imports and unresolved ops slots remain explicit. `brd_device` has no exact owned IR access in the entry closure. The proposed L1/handle classifications still need typed binding, pointer/lifetime checks, and transaction validation. Arena compat safety is isolation, not verification.

Raw planner output: `results/p-planner-20261002/plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`; the updated inventory plugin was compiled but Kbuild was not rerun. Machine-readable counts are in `boundary-summary.tsv`; the full contract is `contract.yaml`.
