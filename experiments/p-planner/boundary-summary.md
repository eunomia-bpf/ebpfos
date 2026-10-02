# Lane P boundary planner, 2026-10-02

The in-Kbuild E2 ownership pass and P ops inventory provide exact IR access sites, direct call sites, and typed constant ops slots. The planner discovers local entries, closes over local direct calls and known callback targets, and uses a weighted source/sink min-cut. Declared private structs are pinned inside; other encountered structs are pinned outside. Each exact access costs one static site plus the matched E2 KVM execution count. `contract.yaml` is a planning contract for Z, M1 and M2, not an admitted component.

| Target | Local roots / external slots | Functions inside / outside local cut | Local crossings before → after | L1 / handle / inline / unresolved |
|---|---:|---:|---:|---:|
| eventfd | 5 / 1 | 18 / 18 | 25 → 25 | 0 / 24 / 29 / 1 |
| pipe | 7 / 1 | 50 / 48 | 253 → 253 | 5 / 235 / 95 / 13 |
| brd | 1 / 0 | 30 / 49 | 7 → 7 | 0 / 4 / 42 / 3 |
| dummy | 7 / 2 | 13 / 14 | 5 → 5 | 0 / 5 / 6 / 0 |

All four external ops slots now resolve to a unique definition with a matching LLVM function signature: `noop_llseek` in `fs/read_write.c` (1-function source-unit closure), `iter_file_splice_write` in `fs/splice.c` (45 functions, 12 remaining cross-unit calls), and `eth_mac_addr` / `eth_validate_addr` in `net/ethernet/eth.c` (18 / 4 functions; 2 / 0 remaining calls). These closures are listed in `contract.yaml` under `external_entry_slots` and `granularity.verification_units`. They have not been joined to the owning class's weighted cut, compiled as entries, or checked against BTF. `coverage.tsv` calls this `cross_unit_entry_uncut`.

Counts are exact IR sites and call sites in the local cut, not runtime calls. Inlined helper sites do not contribute to crossing totals. E2 dynamic weights came from its earlier real KVM trace in `experiments/e2-ownership/scale-dynamic-sites.tsv`; this planner rerun did not execute a guest. The local cut did not reduce counted crossings on these four targets. Unmapped imports remain explicit. `brd_device` has no exact owned IR access in the entry closure. The proposed L1/handle classifications still need typed binding, pointer/lifetime checks, and transaction validation. Arena compat safety is isolation, not verification.

Raw planner output: `results/p-planner-cross-tu-20261002/plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`. Machine-readable counts are in `boundary-summary.tsv`; the full contract is `contract.yaml`.
