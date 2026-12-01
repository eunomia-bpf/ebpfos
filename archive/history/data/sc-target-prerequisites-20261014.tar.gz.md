# sc-target-prerequisites-20261014.tar.gz

Recorded 2026-10-10 from `results/sc-target-prerequisites-20261014.tar.gz`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/TARGET-PREREQUISITES-20261014.md](../../archive/experiments/sc-static-calls/TARGET-PREREQUISITES-20261014.md):

> LLVM 18.1.3; canonical IR read in place; current WK native-stage headers only.
> Existing CORE/image priority remains in force.
> Compressed commands, proposed source, outputs and the corrected include failure:
> `results/sc-target-prerequisites-20261014/`. Latest WK `093522Z` remains 92 own bodies / 77 closures on 1,012 roots,
> with no admission losses; its changed inputs establish no isolated SC gain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-target-prerequisites-20261014/final-stage-retirement.json.gz`: error=FileNotFoundError
- `sc-target-prerequisites-20261014/key-data.csv.gz`: outcomes[0].status=unchanged
- `sc-target-prerequisites-20261014/key-data.csv.gz`: outcomes[1].status=unchanged
- `sc-target-prerequisites-20261014/key-data.csv.gz`: outcomes[1027].status=no native_local_irq_save entry
- `sc-target-prerequisites-20261014/key-data.csv.gz`: outcomes[1028].status=unchanged; no new execution
- `sc-target-prerequisites-20261014/key-data.csv.gz`: outcomes[1029].status=unchanged; no new execution

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-target-prerequisites-20261014.tar.gz.001.csv](sc-target-prerequisites-20261014.tar.gz.001.csv).
