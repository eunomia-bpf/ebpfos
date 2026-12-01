# wk-native-merged-20261013

Recorded 2026-10-10 from `results/wk-native-merged-20261013`. Run date 2026-10-13 (name); workstream WK. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-native-merged-20261013.md](../../../docs/history/wk-runs/wk-native-merged-20261013.md):

> # Merged native-image handoff
>
> Raw: `results/wk-native-merged-20261013/`; key CSV.
>
> The next-boundary image includes all **26 registered imports** from kernel
> `0d1a9d8a0`: the previously queued twenty, P's original `native_irq_enable`,
> and SC's five original APIC EOI/native-EOI/ICR bindings. It reuses V's retained
> kernel objects, including the approved generic fixed-interior-pointer checks
> (`f014c2159`), and rebuilds the two native registration/template objects and
> the BTF resolver against the frozen list. The base verifier object stays
> byte-identical; all twenty prior prototypes and declaration tags remain
> unchanged after discarding numeric BTF IDs for comparison. LLVM 18.1.3,
> pahole 1.31, and zero canonical configuration differences. No canonical
> IR/BTF/image is copied.

Recorded command/input/tool observations:

- Inspection scope: `WK raw excluded from inspection and cleanup; use its committed workstream report`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [wk-native-merged-20261013.001.csv](wk-native-merged-20261013.001.csv).
