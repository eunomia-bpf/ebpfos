# z-irq-effect-build-20261001.log

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/z-irq-effect-build-20261001.log`. Run date 2026-10-01 (name); lane Z; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> The IRQ transaction compiled as a kernel object (`results/z-irq-effect-build-20261001.log`). A shared L1 image, `7.1.8-00134-g24d7e24f6397-dirty` built with GCC 13.3, includes that kfunc and the new KUnit calls; its four-vCPU KVM boot passes the effect-service suite (3/3) and route fallback (`results/z-irq-e1-kvm-20261001/guest.log`, image hash beside it). This tests kernel service behavior, not BPF admission of the transaction or eventfd takeover.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [z-irq-effect-build-20261001.log.key-001.csv](z-irq-effect-build-20261001.log.key-001.csv).
