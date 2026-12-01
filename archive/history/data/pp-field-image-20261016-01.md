# pp-field-image-20261016-01

Recorded 2026-10-10 from `results/pp-field-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/canonical-inputs-tmp.md](../../../docs/lessons/canonical-inputs-tmp.md):

> The field-policy check/CSVs
> loses P's borrowed callback-bulk native aggregate during image preparation.
> The missing-input command stops before image linking or KVM. Recovery uses
> P's surviving published aggregate and retains one compressed copy of that
> actual input for this run, together with its original prototype additions
> and complete catalog. Pairing a newer aggregate with old metadata is not
> identity-preserving: the first resulting registry refuses, and a separate
> corrected KVM pair is required. Keep both failures distinct from the final
> execution claim. Raw preparations: `results/pp-field-image-20261016-01/`
> through `-03/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-field-image-20261016-01/append-machine.log.gz`: ld.lld-18: error: cannot open .build/p-native-binding-bulk-20261014/callback-bulk/vmlinux.o: No such file or directory
- `pp-field-image-20261016-01/failure.log.gz`: RuntimeError: append-machine: ld.lld-18: error: cannot open .build/p-native-binding-bulk-20261014/callback-bulk/vmlinux.o: No such file or directory

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-field-image-20261016-01.001.csv](pp-field-image-20261016-01.001.csv).
