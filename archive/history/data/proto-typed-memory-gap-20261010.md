# proto-typed-memory-gap-20261010

Recorded 2026-10-10 from `results/proto-typed-memory-gap-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-proto-typed-memory-gap-rounds.md](../../../docs/history/2026-10-10-proto-typed-memory-gap-rounds.md):

> Raw final run: `results/proto-typed-memory-gap-sysfs-20261010/`, compressed
> serial, `guest-output.tar.gz` including every calibration log, WK baseline,
> rows, experimental sources and image SHA in `command.json.gz`. Earlier
> `results/proto-typed-memory-gap-20261010/` contains the stale-image attempt and
> compressed incremental build; `...-rebuilt-20261010/` lacks the sysfs mount needed
> by the BTF calibration loader. The compiled image context changed from 32 to
> 56 bytes; list/LRU BTF IDs remained 43538 / 33335 / 33338. No images were copied.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-typed-memory-gap-20261010/rows.json.gz`: [5].wk_own_body_verdict=rejected
- `proto-typed-memory-gap-20261010/rows.json.gz`: [6].wk_own_body_verdict=rejected
- `proto-typed-memory-gap-20261010/rows.json.gz`: [0].wk_own_body_verdict=admitted
- `proto-typed-memory-gap-20261010/rows.json.gz`: [0].wk_admitted=true
- `proto-typed-memory-gap-20261010/rows.json.gz`: [1].wk_own_body_verdict=admitted
- `proto-typed-memory-gap-20261010/wk-baseline.json.gz`: device_is_bound.subprogram_verdicts[1].verdict=admitted
- `proto-typed-memory-gap-20261010:artifact-counts`: regular_files=10
- `proto-typed-memory-gap-20261010:artifact-counts`: member_bytes=28608

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-typed-memory-gap-20261010.001.csv](proto-typed-memory-gap-20261010.001.csv).
