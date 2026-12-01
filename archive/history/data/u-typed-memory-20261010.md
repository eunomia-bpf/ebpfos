# u-typed-memory-20261010

Recorded 2026-10-10 from `results/u-typed-memory-20261010`. Run date 2026-10-10 (name); workstream U; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-kernel-memory/README.md](../../../tests/typed-kernel-memory/README.md):

> ```sh
> python3 tests/typed-kernel-memory/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-endstate-kernel/vmlinux \
>   --types-plugin .build/wk-whole-kernel/20261010T001808Z/types.so \
>   --build .build/u-typed-memory \
>   --out results/u-typed-memory-20261010
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-typed-memory-20261010/summary.json`: synthetic_pointer_poison_admitted=true
- `u-typed-memory-20261010/summary.json`: real_source_control_units_admitted=4
- `u-typed-memory-20261010/summary.json`: pointer_write_model_status=Unsafe: field hook admits scalar pointer-slot corruption, and cannot prove walked destination lifetime or identify the current writer subprogram.
- `u-typed-memory-20261010:artifact-counts`: regular_files=1
- `u-typed-memory-20261010:artifact-counts`: member_bytes=5074

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-typed-memory-20261010.001.csv](u-typed-memory-20261010.001.csv).
