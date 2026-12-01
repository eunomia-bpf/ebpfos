# proto-serio-match-20261013-preflight

Recorded 2026-10-10 from `results/proto-serio-match-20261013-preflight`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/serio-match-verified-steps/README.md](../../../experiments/proto/archive/loops/serio-match-verified-steps/README.md):

> ```sh
> python3 experiments/proto/archive/loops/serio-match-verified-steps/run.py --out results/<fresh-run> --source results/proto-serio-match-20261013-preflight/leaf.bc.gz
> python3 experiments/proto/archive/loops/serio-match-verified-steps/extract.py --raw results/<fresh-run>
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-serio-match-20261013-preflight/first-layout-error.json.gz`: exit_status=134
- `proto-serio-match-20261013-preflight/first-layout-error.json.gz`: reason=struct.serio exists but the source ID record was merged into LLVM struct.anon.50; requested struct.serio_device_id name is absent

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-serio-match-20261013-preflight.001.csv](proto-serio-match-20261013-preflight.001.csv).
