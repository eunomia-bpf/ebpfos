# pp-export-prepare-20261016-01

Recorded 2026-10-10 from `results/pp-export-prepare-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/exports-analysis.md](../../archive/experiments/pp-process-versions/exports-analysis.md):

> The C++ memory-free source packager now permits scalar integer results up to
> 64 bits. It supplies no function body. The original64-byte `to_ratio` body
> and the existing16-byte Linux denial body reproduce exactly after packaging;
> the artificial roots are load-only callers. Actual compiler binary and relative
> header inputs remain in `results/pp-export-prepare-20261016-01/`.
> Bodies.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-export-prepare-20261016-01/failure.log.gz`: subprocess.CalledProcessError: Command '['/usr/bin/python3', '/workspaces/repository/archive/experiments/pp-process-versions/integrated_image.py', '--work', '.build/pp-export-image-20261016-01', '--out', 'results/pp-export-image-20261016-01', '--rt-image', 'results/rt-export-symbol-20261016-01/execution-image/vmlinux', '--rt-inputs', 'results/rt-export-symbol-20261016-01/inputs.zip', '--rt-commands', '/workspaces/repository/.build/pp-export-prepare-20261016-01/commands.json.gz', '--machine', '/workspaces/repository/.build/pp-export-prepare-20261016-01/native-machine.o', '--native-set', '/workspaces/repository/.build/pp-export-prepare-202610

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-export-prepare-20261016-01.001.csv](pp-export-prepare-20261016-01.001.csv).
