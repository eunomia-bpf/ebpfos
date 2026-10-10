# sc-code-dependencies-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-code-dependencies-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md](../../../experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md):

> Current first priority: `clocksource.read` (**1,491 core / 14,389 image roots**).
> APIC read is **1,485 / 14,368**; both remain open on source effects.
> Full ranking; scoped key data.
> Raw: `results/sc-code-dependencies-20261010.tar.gz` (paired inventories,
> canonical query, controls, builds including failed include-path invocations,
> frozen sources, `checks.json`, `priority.json`, and M2 ranking script).
> No image compilation round, trampoline compilation or entry execution was run.

Recorded command/input/tool observations:

- `sc-code-dependencies-20261010/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-code-dependencies-20261010/inventory-baseline-command.txt`: .build/sc-code-dependencies-20261010/batch-baseline
- `sc-code-dependencies-20261010/inventory-baseline-command.txt`: --input

Observed results (source statements, including failed attempts):

- `sc-code-dependencies-20261010/batch-build-complete-libs.log`: tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `sc-code-dependencies-20261010/batch-build.log`: tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `sc-code-dependencies-20261010/archive-files.json`: target-verdicts.json=649d007d4193169cdfa6ee1add9e4d2fd53688b28482b4ffcf072ac94001e9b1
- `sc-code-dependencies-20261010/batch-build-complete-libs.log`: 1 error generated.
- `sc-code-dependencies-20261010/target-verdicts.json`: [1].verdict_cache_origin.run=/workspaces/repository/results/wk-20261010T073245Z
- `sc-code-dependencies-20261010/target-verdicts.json`: [1].verdict_cached=true
- `sc-code-dependencies-20261010/unit-context.log`: PASS: observed unused-kind miss, stable unit bytes, retained changed metadata, identical full IR and BPF ELF

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-code-dependencies-20261010/roots.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-code-dependencies-20261010.tar.gz.001.csv](sc-code-dependencies-20261010.tar.gz.001.csv).
