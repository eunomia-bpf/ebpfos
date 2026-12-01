# z-irq-effect-build-20261001.log

Recorded 2026-10-10 from `results/z-irq-effect-build-20261001.log`. Run date 2026-10-01 (name); workstream Z; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> The IRQ transaction compiled as a kernel object (`results/z-irq-effect-build-20261001.log`). A shared L1 image, `7.1.8-00134-g24d7e24f6397-dirty` built with GCC 13.3, includes that kfunc and the new KUnit calls; its four-vCPU KVM boot passes the effect-service suite (3/3) and route fallback (`results/z-irq-e1-kvm-20261001/guest.log`, image hash beside it). This tests kernel service behavior, not BPF admission of the transaction or eventfd takeover.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `z-irq-effect-build-20261001.log:artifact-counts`: regular_files=1
- `z-irq-effect-build-20261001.log:artifact-counts`: member_bytes=436

The extract contains 3 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [z-irq-effect-build-20261001.log.001.csv](z-irq-effect-build-20261001.log.001.csv).
