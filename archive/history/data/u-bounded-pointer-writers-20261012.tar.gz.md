# u-bounded-pointer-writers-20261012.tar.gz

Recorded 2026-10-10 from `results/u-bounded-pointer-writers-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bounded-pointer-writers-20261012.md](../../archive/experiments/u-imports/bounded-pointer-writers-20261012.md):

> Raw `results/u-bounded-pointer-writers-20261012/` retains compressed build
> logs, original load logs, both guest outputs and `source-and-products.tar.gz`.
> The first field-tool build lacked the explicit LLVM range header; the first
> control object used a symbol with the same name as its ELF license section.
> Both failed preparations remain recorded before the corrected builds.
> The WK readback in that directory is a
> separate analysis of existing WK results, not another whole-image run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bounded-pointer-writers-20261012/build.log.gz`: /workspaces/repository/.build/u-bounded-pointer-writers/snapshot/tools/componentizer/idioms/field_write_table.cpp:291:20: error: calling 'computeConstantRange' with incomplete return type 'ConstantRange'
- `u-bounded-pointer-writers-20261012/build.log.gz`: /workspaces/repository/.build/u-bounded-pointer-writers/snapshot/tools/componentizer/idioms/field_write_table.cpp:292:13: error: incomplete type 'llvm::ConstantRange' named in nested name specifier
- `u-bounded-pointer-writers-20261012/build.log.gz`: /workspaces/repository/.build/u-bounded-pointer-writers/snapshot/tools/componentizer/idioms/field_write_table.cpp:293:13: error: incomplete type 'llvm::ConstantRange' named in nested name specifier
- `u-bounded-pointer-writers-20261012/diff-bpf-symbol-collision.log.gz`: error: symbol 'license' is already defined
- `u-bounded-pointer-writers-20261012/diff-bpf-symbol-collision.log.gz`: error: license changed binding to STB_GLOBAL

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 54 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bounded-pointer-writers-20261012.tar.gz.001.csv](u-bounded-pointer-writers-20261012.tar.gz.001.csv).
