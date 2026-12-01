# pp-compose-image-20261016-01

Recorded 2026-10-10 from `results/pp-compose-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/compose-analysis.md](../../archive/experiments/pp-process-versions/compose-analysis.md):

> The focused image build at `results/pp-compose-image-20261016-01/` changes the
> cold view service and adds its prototype. All74,648 original BTF records remain
> identical in the seed; the final link changes only four original DATASECs.
> The12 service types produce74,676 seed /74,685 final records. The reporter
> now records actual counts rather than requiring the previous service's six
> types. Image types.
> The retained272 units are re-emitted for new addresses: all272 objects and
> write tables are identical,261 bitcode files are identical, and every native
> site moves. Every executable section and native function BTF ID is unchanged.
> The60-byte ordinary `__split_vma` caller prefix remains identical, adding zero
> version-selection instructions. Reuse,
> per-function comparison, caller.
> This is scoped relinking, not a whole-image compiler batch or new Linux source
> compilation. No verifier, JIT or budget changes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-compose-image-20261016-01/image/linux-zoffset-symbols.log.gz`: 0000000000337610 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-compose-image-20261016-01.001.csv](pp-compose-image-20261016-01.001.csv).
