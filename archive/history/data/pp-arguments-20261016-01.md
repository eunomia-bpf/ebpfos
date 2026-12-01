# pp-arguments-20261016-01

Recorded 2026-10-10 from `results/pp-arguments-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/argument-analysis.md](../../archive/experiments/pp-process-versions/argument-analysis.md):

> The23 host cases cover matching and absent requirements, argument indices,
> nullable suffixes, trust, context and unrelated annotations. A separate
> 272-object census finds269 argument contracts compatible and three CPU-bound
> exports whose compiler-derived maxima are absent from native BTF. This is
> **argument compatibility only**, not pure-view admission. The existing RT
> entry path is unchanged: this new check applies to `open_pure`. Applying it
> to RT entries would first require carrying those compiler-derived caller
> facts into their interface. Census, raw
> `results/pp-arguments-20261016-01/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-arguments-20261016-01/iterator-host-tests.log.gz`: 23 host cases pass
- `pp-arguments-20261016-01/final-host-tests.log.gz`: 23 host cases pass
- `pp-arguments-20261016-01/host-tests.log.gz`: 23 host cases pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-arguments-20261016-01/objects.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-arguments-20261016-01.001.csv](pp-arguments-20261016-01.001.csv).
