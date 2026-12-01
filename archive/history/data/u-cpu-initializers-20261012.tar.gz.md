# u-cpu-initializers-20261012.tar.gz

Recorded 2026-10-10 from `results/u-cpu-initializers-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-initializers-20261012.md](../../archive/experiments/u-imports/cpu-initializers-20261012.md):

> Raw **`results/u-cpu-initializers-20261012/`**, CSV:
> frozen C++ sources, selected inputs, paired tables, controls and complete
> KVM open failure are compressed. LLVM 18.1.3, fixture-free L1 `35c68d729`,
> image `1d1d9af62b94`, unchanged verifier limits. No whole-image batch, kernel
> change or read promotion. Annotations **+0 / 1 total**. WK containing scoped check at
> `177bec5bb` confirms both CPU preparation stops disappear, with six-hub
> compiled/own-body/closure delta **0/0/0** and two diagnostic changes. Its raw
> is `results/wk-hubs-20261012T013553593767Z/`. Full-image admission, zone dynamic
> CPU storage and ring construction/nullability remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-initializers-20261012/build-missing-include.log.gz`: /workspaces/repository/.build/u-cpu-link-repair/snapshot/tools/componentizer/idioms/field_write_table.cpp:129:30: error: no member named 'cpuSelectionInitializer' in namespace 'ebpfos'
- `u-cpu-initializers-20261012/build-missing-include.log.gz`: /workspaces/repository/.build/u-cpu-link-repair/snapshot/tools/componentizer/idioms/field_write_table.cpp:506:17: error: no member named 'cpuSelectionInitializer' in namespace 'ebpfos'
- `u-cpu-initializers-20261012/build-missing-include.log.gz`: /workspaces/repository/.build/u-cpu-link-repair/snapshot/tools/componentizer/idioms/field_write_table.cpp:520:17: error: no member named 'cpuSelectionSymbol' in namespace 'ebpfos'
- `u-cpu-initializers-20261012/origins.log.gz`: POINTER_FACT_CONTROLS passed=20 deterministic=1 source_unchanged=1 read_promotions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-initializers-20261012.tar.gz.001.csv](u-cpu-initializers-20261012.tar.gz.001.csv).
