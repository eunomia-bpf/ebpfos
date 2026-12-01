# pp-constructor-image-20261016-01

Recorded 2026-10-10 from `results/pp-constructor-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/constructor-analysis.md](../../archive/experiments/pp-process-versions/constructor-analysis.md):

> Image01 at `results/pp-constructor-image-20261016-01/` stops before linking:
> parsing two modules into one LLVMContext renamed a record, despite its matching
> source identity/layout. The repaired compiler uses source declarations and
> the linked layout; image02 (`results/pp-constructor-image-20261016-02/`) builds.
> Final image03 (`results/pp-constructor-image-20261016-03/`) refreshes the compiler with
> argument-origin checking and regenerates initcall selectors. Its valid constructor,
> projection and diagnostic-owner objects match image02 byte-for-byte. Only 03
> runs in KVM. Source bitcode, tools/headers, commands, binaries and failures remain.
> The first report stops after its 21 inherited tables because a text-only helper
> tries to decode an object file as UTF-8; its source/error are retained. The
> corrected read-only report generates 24 tables.
> Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-constructor-image-20261016-01/prepare-failure.log.gz`: subprocess.CalledProcessError: Command '['/usr/bin/python3', '/workspaces/repository/archive/experiments/pp-process-versions/integrated_image.py', '--work', '/workspaces/repository/.build/pp-constructor-image-20261016-01/image-build', '--out', '/workspaces/repository/results/pp-constructor-image-20261016-01', '--rt-image', 'results/rt-export-symbol-20261016-01/execution-image/vmlinux', '--rt-inputs', 'results/rt-export-symbol-20261016-01/inputs.zip', '--rt-commands', '/workspaces/repository/.build/pp-constructor-image-20261016-01/commands.json.gz', '--machine', '/workspaces/repository/.build/pp-constructor-image-20261016-01/native-machine.o
- `pp-constructor-image-20261016-01/failure.log.gz`: RuntimeError: constructor-lower: ops-constructor: projection record differs from table

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-constructor-image-20261016-01.001.csv](pp-constructor-image-20261016-01.001.csv).
