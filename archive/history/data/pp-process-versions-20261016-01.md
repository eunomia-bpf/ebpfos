# pp-process-versions-20261016-01

Recorded 2026-10-10 from `results/pp-process-versions-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/analysis.md](../../archive/experiments/pp-process-versions/analysis.md):

> Raw: `results/pp-process-versions-20261016-09/`; preceding failures and controls:
> `results/pp-process-versions-20261016-01/` through `-08/`, enumerated with their
> full paths in attempts.csv.
> Outcomes, process groups,
> costs, binding cost and
> unchanged RT instructions are the small extracts.
> Run `report.py --run RAW --out EXTRACTS` to regenerate the final guest tables.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-process-versions-20261016-01/module-build.log`: probe.c:24:13: error: implicit declaration of function ‘btf_type_is_modifier’; did you mean ‘btf_type_skip_modifiers’? [-Werror=implicit-function-declaration]
- `pp-process-versions-20261016-01/module-build.log`: probe.c:25:2: error: this ‘if’ clause does not guard... [-Werror=misleading-indentation]
- `pp-process-versions-20261016-01/module-build.log`: 25 |  if(result)*result=id;return t;
- `pp-process-versions-20261016-01/runner-09.log`: compiled KVM passed
- `pp-process-versions-20261016-01/source-tool-build.log.gz`: archive/experiments/pp-process-versions/source_policy.cpp:48:19: error: use of undeclared identifier 'StripDeadDebugInfo'; did you mean 'StripDebugInfo'?
- `pp-process-versions-20261016-01/source-tool-build.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 27 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-process-versions-20261016-01.001.csv](pp-process-versions-20261016-01.001.csv).
