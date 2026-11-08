# Lane P boundary planner, 2026-10-02

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The in-Kbuild E2 ownership pass and P ops inventory provide exact IR access sites, direct call sites, and typed constant ops slots. The planner discovers entry roots, closes over direct calls and known callback targets within each source unit, and uses a weighted source/sink min-cut. Declared private structs are pinned inside; other encountered structs are pinned outside. Each exact access costs one static site plus the matched E2 KVM execution count. Direct call edges and imports have one static unit of cost. `contract.yaml` is a planning contract for Z, M1 and M2, not an admitted component.

| Target | Local roots / external slots | Combined closure inside / outside | Local crossings before → after | Combined crossings before → after | Combined L1 / handle / inline / unresolved |
|---|---:|---:|---:|---:|---:|
| eventfd | 5 / 1 | 19 / 18 | 25 → 25 | 34 → 34 | 5 / 28 / 29 / 1 |
| pipe | 7 / 1 | 65 / 78 | 253 → 253 | 275 → 273 | 49 / 200 / 119 / 24 |
| brd | 1 / 0 | 2 / 77 | 7 → 7 | 7 → 4 | 0 / 2 / 1 / 2 |
| dummy | 7 / 2 | 20 / 26 | 5 → 5 | 5 → 5 | 3 / 2 / 12 / 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-service-20261002/plan/`, `results/p-planner-cross-tu-20261002/combined-plan/`, `results/p-planner-20261001/`.

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#boundary-summary).
