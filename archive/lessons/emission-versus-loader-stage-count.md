# A link-stage label did not establish compiler emission

A report must retain that a BPF ELF was emitted even when its subsequent preparation, linking or loading fails. Collapsing all stages into one success flag turns runtime failures into apparent compiler regressions.

## What happened

On 2026-10-05 [0b738fc2](https://github.com/eunomia-bpf/ebpfos/commit/0b738fc2) changed the component linker to consume explicit unified emission outcomes. Its [era runtime record](https://github.com/eunomia-bpf/ebpfos/blob/0b738fc2/experiments/lk-component-linker/STATUS.md) identifies the opposite error in its consumer: treating every `link` row as emitted inflated the actual 743 objects to 787 by counting 44 pre-codegen failures. Explicit `compiler_emitted=1` corrected that count; an empty field remained unmeasured. Raw: `results/lk-cpp-unified-tsv-20261005/`. This is reporting repair, not a compiler or admission change.

The same day's [77f97940](https://github.com/eunomia-bpf/ebpfos/commit/77f97940) and [M2 symbol/emission record](../history/m2-busybox-unified-rounds.md#symbol-inventory-and-emission-accounting-2026-10-05) preserve a completed KVM reload as 784 emitted, seven admitted, 362 BTF-resolution failures, 414 verifier failures and one runtime call-link failure. Reprocessing changed neither emission nor admission. Raw: `results/m2-measurement-handoff-20261005/` and `results/m2-repin-de109-20261005/`. Running was unmeasured in that reload.

## Root cause

The records identify a shared success field for compiler output and later stages. Inference: the final failure overwrote facts about earlier completed work instead of adding a distinct outcome.

## Options and trade-offs

One Boolean is simple but loses useful compiler progress and misattributes regressions. Retaining emission plus the first later failure needs modest report/schema effort and no runtime overhead. Counting every emitted ELF as admitted or executed changes the claim rather than fixing the report. Faithful Linux closure still needs every actual dependency and the stock verifier's acceptance; correct accounting supplies neither. This fits [Design Measurement](../../docs/design.md) and does not justify product identity gates or a performance claim.

## Decision and rule location

The historical reports retained explicit compiler emission independently of loader outcomes. [AGENTS.md execution evidence](../../AGENTS.md) and [Design compilation/measurement](../../docs/design.md) own honest stage and closure claims. The recorded counting defect was fixed; full admitted source closure remains **open**.

## Notice it early

Follow one emitted object into an intentional relocation failure and confirm its compiler count stays present. Reconcile all load-stage outcomes with the actual submitted objects before subtracting before/after totals.
