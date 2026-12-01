# m2-busybox-frontier-20261001.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-frontier-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M2; stored allocation 155,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The measured base table was extended with **2,850** additional exact forms from the LTO IR before KOperation generation, so unlisted forms with ready descriptors are recognized. Generated lowering table SHA-256: `74de340115ad4f7a1d184ae6b41c5665fc0241080033b20f818752e712e099b4`. Source: the saved whole-kernel vmlinux inventory and the real 4-vCPU BusyBox KVM trace. The trace image differs from the LTO image, so exact symbol joins are comparative. No new BPF codegen, verifier, or execution outcome is claimed. Arena compat isolation is not verification.
>
> Raw per-function and exact-form rows: `/workspaces/repository/results/m2-busybox-frontier-20261001`.
>
> <a id="loop-endpoint-indices"></a>

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-busybox-frontier-20261001/executed-frontier.tsv`: counts.baseline_failure.unmapped_x86_operation=917
- `m2-busybox-frontier-20261001/executed-frontier.tsv`: counts.baseline_failure.verifier_invalid_access=59
- `m2-busybox-frontier-20261001/whole-form-catalog.tsv`: rows=3538
- `m2-busybox-frontier-20261001/whole-form-catalog.tsv`: counts.kind.asm=3152
- `m2-busybox-frontier-20261001/whole-form-catalog.tsv`: counts.kind.intrinsic=2
- `m2-busybox-frontier-20261001/generator/lowering-table.tsv`: counts.call_kind.module=384
- `m2-busybox-frontier-20261001.tar.gz:artifact-counts`: regular_files=6
- `m2-busybox-frontier-20261001.tar.gz:artifact-counts`: member_bytes=1779966

The extract contains 1,065 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-busybox-frontier-20261001.tar.gz.001.csv](m2-busybox-frontier-20261001.tar.gz.001.csv).
