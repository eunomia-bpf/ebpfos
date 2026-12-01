# sc-scheduler-prototypes-20261015

Recorded 2026-10-10 from `results/sc-scheduler-prototypes-20261015`. Run date 2026-10-15 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015.md](../../archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015.md):

> Counts,
> every selected site,
> new typed entries / stock-interface choices.
> Raw: `results/sc-scheduler-prototypes-20261015/evidence.tar.gz`, with frozen C++
> sources, commands, mutations, generated IR/object/BTF and outputs. Canonical
> inputs are borrowed unchanged (`d391012a6ba4` / `2148e80a7b61`); LLVM 18.1.3,
> pahole 1.25. These are compiler checks, with no execution or admission credit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-scheduler-prototypes-20261015/whitespace-audit.json.gz`: corrected_checks[0].whitespace_errors=false
- `sc-scheduler-prototypes-20261015/whitespace-audit.json.gz`: corrected_checks[1].whitespace_errors=false
- `sc-scheduler-prototypes-20261015/whitespace-audit.json.gz`: corrected_checks[2].whitespace_errors=false
- `sc-scheduler-prototypes-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015-counts.csv.mode=100644
- `sc-scheduler-prototypes-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015-counts.csv.oid=b92b5aae6c03dbe29e4d958d5e8d4a2f35f8ec02
- `sc-scheduler-prototypes-20261015/publication.json.gz`: staged.archive/experiments/sc-static-calls/SCHEDULER-PROBES-20261015-counts.csv.sha256=d4ad86b74e4d8bb3ea35b3901f44a863d3b328d8283961f0c624711326bca90f

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-scheduler-prototypes-20261015.001.csv](sc-scheduler-prototypes-20261015.001.csv).
