# pp-factory-image-20261016-02

Recorded 2026-10-10 from `results/pp-factory-image-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/stale-output-files.md](../../../docs/lessons/stale-output-files.md):

> The PP file-constructor refresh
> compiled its revised owner, then stopped because the frozen relinker refuses an
> existing output directory. The orchestration had already copied the previous
> run's compressed image and object beside the new build logs. Those files were
> old inputs, not outputs of the stopped link; no KVM was launched from that run.
> Raw: `results/pp-factory-image-20261016-02/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-factory-image-20261016-02/refresh-failure.log.gz`: subprocess.CalledProcessError: Command '['python3', '/workspaces/repository/.build/pp-factory-image-20261016-01/image-build/frozen/tools/componentizer/native_set/relink_registered_image.py', '--base', '/var/tmp/sc-native-inline-cr4-20261012/image', '--source', '/tmp/p-native-coherent-20261015/source', '--native-set', '/workspaces/repository/.build/pp-factory-image-20261016-01/registration.def', '--machine-object', '/workspaces/repository/.build/pp-factory-image-20261016-01/image-build/vmlinux.o', '--btf-source', '/workspaces/repository/.build/pp-factory-image-20261016-01/image-build/native/seed.btf', '--output', '/workspaces/reposit
- `pp-factory-image-20261016-02/native-link.log.gz`: FileExistsError: [Errno 17] File exists: '/workspaces/repository/.build/pp-factory-image-20261016-01/image-build/image'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 44 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-factory-image-20261016-02.001.csv](pp-factory-image-20261016-02.001.csv).
