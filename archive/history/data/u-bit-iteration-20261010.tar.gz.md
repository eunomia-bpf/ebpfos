# u-bit-iteration-20261010.tar.gz

Recorded 2026-10-10 from `results/u-bit-iteration-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 1,478,656 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/bit-iteration-20261010.md](../../archive/experiments/u-imports/bit-iteration-20261010.md):

> Four-row CSV retains both baseline loads and
> both failed candidates, object hashes and archive members. Raw:
> `results/u-bit-iteration-20261010.tar.gz`, with retained
> `results/u-bit-iteration-20261010/summary.json`: exact prototype source,
> prepared single-function IR, stage commands/outputs, objects, guest commands,
> serial/verifier logs and compiler identities. Source/plugin snapshots describe
> the final candidate; the first candidate retains its transformed IR/object.
> Canonical IR/BTF/image were
> referenced in place; only the derived single-function unit is retained.
> Initial missing-environment and matcher-API errors were observed before local
> logging; `setup-observations.json` explicitly identifies that evidence limit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bit-iteration-20261010/initial-canonical/linux-summary.txt`: PX3_EXIT=0
- `u-bit-iteration-20261010/canonical/linux-summary.txt`: PX3_EXIT=0
- `u-bit-iteration-20261010/identities.json`: diagnostic_sources.discarded-bit_iteration_counts.h=f3f59b597770c4749d23b0d5a57660ae24115e8dccba21f77ba5a93d1fb5abff
- `u-bit-iteration-20261010.tar.gz:artifact-counts`: member_bytes=1895589
- `u-bit-iteration-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `u-bit-iteration-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 68 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-bit-iteration-20261010.tar.gz.001.csv](u-bit-iteration-20261010.tar.gz.001.csv).
