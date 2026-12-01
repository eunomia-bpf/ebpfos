# u-percpu-base-20261009.tar.gz

Recorded 2026-10-10 from `results/u-percpu-base-20261009.tar.gz`. Run date 2026-10-09 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-per-cpu-pointers-before-typed-control.md](../../../docs/history/2026-10-10-per-cpu-pointers-before-typed-control.md):

> The control uses libbpf C BTF
> APIs, the unchanged canonical image `2d3e88d9f` and unchanged limits. Raw:
> `results/u-percpu-base-20261009.tar.gz`; summary:
> `results/u-percpu-base-20261009/summary.json`. These are load controls; rejected
> writes were never executed. The canonical pin has no GS section-base
> KOperation. The prototype control fails before a typed-base program can be
> loaded, so **typed-base read/write admission and execution remain unproved**.
> This rules out a direct DATASEC-pointee contract, not every possible stock
> contract over the unchanged areas. The compiler's per-variable instance
> arrays and CPU-argument replacement are retired; GS sites stay unresolved
> until the original-area producer and writable field view are admitted.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-base-20261009/summary.json`: type_failure=[6361] PTR (anon) type_id=4367 Invalid type_id
- `u-percpu-base-20261009/summary.json`: write_failure=R6 cannot write into rdonly_mem
- `u-percpu-base-20261009/summary.json`: typed_base_read_write_admitted=false
- `u-percpu-base-20261009/summary.json`: assembly_pass_build.passed=true
- `u-percpu-base-20261009/summary.json`: assembly_pass_build.sha256=674268bba14c213f68b46c58bc58232b62cfd485748a305f2d5002f9b22a8576
- `u-percpu-base-20261009/summary.json`: scalar_base_failure=R1 invalid mem access 'scalar'
- `u-percpu-base-20261009.tar.gz:artifact-counts`: regular_files=1
- `u-percpu-base-20261009.tar.gz:artifact-counts`: member_bytes=1933

The extract contains 41 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-percpu-base-20261009.tar.gz.001.csv](u-percpu-base-20261009.tar.gz.001.csv).
