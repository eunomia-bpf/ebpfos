# Callback metadata grew with unrelated catalogs

A callback analysis can preserve the right target set yet make extracted units too expensive to compile if it attaches every adapter and debug graph to every call. Losing the catalog during extraction and retaining far too much of it were successive failures in the same metadata transport design. [I Steps 5–6](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## What happened

On 2026-10-03, the splitter retained instruction metadata but discarded the named static-adapter inventory. Whole-module host tests therefore passed while extracted units still imported assembler trampolines. The first repair attached full catalogs to each call; its census stopped at **712/999 rows**, with early-pass timeouts and **no verifier batches**. The incomplete run remains at `results/i-indirect-20261003/incomplete-step6-full-catalog/`. [I Steps 5–6](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

[380e71c1](https://github.com/eunomia-bpf/ebpfos/commit/380e71c1), 2026-10-04, transported each site's complete reachable adapter graph, including transitive relays. The host regression deliberately dropped the named inventory; the repeated four-vCPU KVM fixture passed six loads and executions, including a real key's unmatched-target fault. Raw: `results/i-indirect-20261004/host-extracted-query-test.log` and `fixture-extracted-query-kvm/guest.log`. The canonical rerun could not start because its pinned temporary inputs had disappeared; the last complete census stayed **276 compiled /109 admitted /999**. No full-cohort gain was established. [I Step 6](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Root cause

The extractor's metadata preservation boundary differed from the whole-module test's boundary. Inference: replicating unrelated catalogs increased parsing and analysis work without adding a reachable target; the report establishes timeouts but gives no general memory or complexity bound. [I Step 6](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Options and trade-offs

A named module catalog is compact but needs deliberate extraction support. Copying the whole catalog onto every retained call survives extraction but duplicates unrelated source/debug graphs. Per-site transitive reachability costs an analysis and must handle cycles, while retaining every reachable source target and reducing redundant work. Pruning merely to meet a timeout risks changing Linux behavior. None of these representations supplies verifier authority: generated direct-call graphs still face stock recursion, argument and complexity checks. These trade-offs follow the [archived dispatch design](../history/toolchain-before-end-state/indirect/README.md).

## Decision and rule location

The historical pass chose complete reachable instruction metadata. Native-key reads, target imports and per-call accounting are retired. Today's [design](../../docs/design.md) requires compiled mutable bindings and complete callback closure; the transferable rule is to preserve actual dependencies through extraction without transporting unrelated catalogs. Complete whole-kernel closure remains open. [Implementation plan](../../docs/implementation.md)

## Notice it early

Test the actual extracted unit after intentionally removing supplementary module metadata, include a multi-hop adapter, and inspect timeout stages before claiming any admissions. Preserve candidate membership across representation changes. Those controls caught the two failures above. [I Steps 5–6](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)
