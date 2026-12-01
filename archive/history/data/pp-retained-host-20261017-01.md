# pp-retained-host-20261017-01

Recorded 2026-10-10 from `results/pp-retained-host-20261017-01`. Run date 2026-10-17 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/retained-analysis.md](../../archive/experiments/pp-process-versions/retained-analysis.md):

> Raw evidence: `results/pp-retained-host-20261017-01/` retains an unexecuted
> warnings-as-errors diagnostic that stops on the existing unused
> `pp_aligned_result` header function. `results/pp-retained-host-20261017-02/`
> retains successful single-export and component worker builds using the runner's
> actual flags. `results/pp-retained-kvm-20261017-01/{native,compiled}/` retains the
> separate KVM guests, selected artifacts, commands, source and relative include
> closure. The unchanged native image and its constructor/compiler inputs are
> retained at `results/pp-component-image-20261017-01/`; the preceding cohort is
> `results/pp-component-kvm-20261017-01/`. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-retained-host-20261017-01/single-build.log.gz`: archive/experiments/pp-process-versions/aligned.h:12:12: error: ‘pp_aligned_result’ defined but not used [-Werror=unused-function]
- `pp-retained-host-20261017-01/single-build.log.gz`: 12 | static int pp_aligned_result(unsigned version,unsigned long address)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-retained-host-20261017-01.001.csv](pp-retained-host-20261017-01.001.csv).
