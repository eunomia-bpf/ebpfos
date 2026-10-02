# Lane P boundary planner, 2026-10-02

The in-Kbuild E2 ownership pass and P ops inventory provide exact IR access sites, direct call sites, and typed constant ops slots. The planner discovers entry roots, closes over direct calls and known callback targets within each source unit, and uses a weighted source/sink min-cut. Declared private structs are pinned inside; other encountered structs are pinned outside. Each exact access costs one static site plus the matched E2 KVM execution count. Direct call edges and imports have one static unit of cost. `contract.yaml` is a planning contract for Z, M1 and M2, not an admitted component.

| Target | Local roots / external slots | Combined closure inside / outside | Local crossings before → after | Combined crossings before → after | Combined L1 / handle / inline / unresolved |
|---|---:|---:|---:|---:|---:|
| eventfd | 5 / 1 | 19 / 18 | 25 → 25 | 34 → 34 | 5 / 28 / 29 / 1 |
| pipe | 7 / 1 | 65 / 78 | 253 → 253 | 275 → 273 | 49 / 200 / 119 / 24 |
| brd | 1 / 0 | 2 / 77 | 7 → 7 | 7 → 4 | 0 / 2 / 1 / 2 |
| dummy | 7 / 2 | 20 / 26 | 5 → 5 | 5 → 5 | 3 / 2 / 12 / 0 |

Four external ops slots resolve to unique definitions with matching LLVM function signatures: `noop_llseek` in `fs/read_write.c`, `iter_file_splice_write` in `fs/splice.c`, and `eth_mac_addr` / `eth_validate_addr` in `net/ethernet/eth.c`. Their source-unit closures have 1, 45, 18 and 4 functions. The combined cut includes these closures, cross-unit calls between functions already in the closure, exact field sites, external imports, and private-state sites outside the closure. It does not transitively compile every external call; the remaining imports are listed. LLVM opaque-pointer signature matches do not prove BTF compatibility or pointer provenance.

The same-build vmlinux BTF check found exact return and argument type IDs for the eventfd and pipe external slots. Both dummy slots use BTF type ID 1202 for the expected first argument and 13736 for the function argument. A recursive comparison found matching BTF type shapes, including qualifiers, member layouts, array shapes, enum values and nested function prototypes. The raw IDs and field names are in `btf-entry-checks.tsv`. This resolves the recorded prototype-shape question; pointer provenance and callable admission remain open.

The combined cut reduces two counted pipe crossings and three brd crossings by placing helpers outside. These are planning choices, not verified replacements; pipe has 24 unresolved imports after the cut. The `inlined_helper` count is inside the boundary and does not contribute to crossing totals. Counts are exact IR sites and call sites, not runtime calls. E2 dynamic weights came from its earlier real KVM trace in `experiments/e2-ownership/scale-dynamic-sites.tsv`; this planner rerun did not execute a guest. `brd_device` still has no exact owned IR access. Transaction APIs, locks, lifetime and typed bindings still need validation. Arena compat safety is isolation, not verification.

Known effect kinds now take precedence over a native export match: the same source symbol may be a proposed L1 lock, wait, wake, signal, fasync or network effect even when Linux exports it. This corrects 3 eventfd, 37 pipe and 1 dummy import-site classifications. It does not change the cut or claim an implemented service binding. Raw rerun: `results/p-service-20261002/plan/`.

The measured wait and net-effect catalog now also classifies `do_wait_intr_irq`,
`__init_waitqueue_head`, `init_wait_entry`, `schedule`, and
`netif_carrier_on/off` by effect kind. In the combined cut this moves two
eventfd, seven pipe, and two dummy import sites from proposed handle calls
to proposed L1 services. Cut positions, before/after crossings, unresolved
imports and BTF checks are unchanged. The detailed binding gap is in
`effect-classification/summary.md`.

Raw planner output: `results/p-planner-cross-tu-20261002/combined-plan/` (untracked). The rerun reused the earlier in-Kbuild IR and inventory from `results/p-planner-20261001/`. Machine-readable counts are in `boundary-summary.tsv`; the full per-site proposal is in `contract.yaml` under `combined_cut`.
