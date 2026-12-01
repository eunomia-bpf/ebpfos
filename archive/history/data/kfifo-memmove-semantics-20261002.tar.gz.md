# kfifo-memmove-semantics-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-memmove-semantics-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> `results/kfifo-memmove-semantics-20261002/` records 4,352 deterministic
> source/destination/length cases on 32-byte arrays through LLVM's x86 JIT.
> Both the original intrinsic and lowered IR matched an independent copy via
> a temporary array, including overlapping and zero-length cases. This is a
> bounded semantic check of the IR transformation, not a proof of all lengths
> or verifier acceptance. The lifecycle KVM comparisons using this pass are
> documented in `experiments/kfifo-lifecycle/README.md`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-memmove-semantics-20261002/summary.txt`: memmove_semantics=pass
- `kfifo-memmove-semantics-20261002/summary.txt`: cases=4352

The extract contains 7 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-memmove-semantics-20261002.tar.gz.key-001.csv](kfifo-memmove-semantics-20261002.tar.gz.key-001.csv).
