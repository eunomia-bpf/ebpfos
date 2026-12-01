# sc-core-merged-inputs-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-merged-inputs-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CORE-MERGED-INPUTS-20261011.md](../../archive/experiments/sc-static-calls/CORE-MERGED-INPUTS-20261011.md):

> Key CSV. Raw:
> `results/sc-core-merged-inputs-20261011.tar.gz`. The leaf query is extracted
> from the frozen `5d33eb703` query in
> `results/sc-core-cpu-select-effects-20261011.tar.gz`; its canonical private
> input results agree with the subsequent export repair. The separate NULL
> contract query uses LLVM 18.1.3 directly. Canonical IR/BTF are read in place;
> only the selected writer and its three callers are materialized. Existing
> WK reports supply the binding readback; no whole-image run or fixture.

Recorded command/input/tool observations:

- `sc-core-merged-inputs-20261011/toolchain.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-core-merged-inputs-20261011/manifest-sha256.json`: baseline/source/tools/componentizer/static_calls/pass.cpp=76930700d562e709e70ad674c6bdbba96e1204f9c9363e4d2f5cd944c7f846c3
- `sc-core-merged-inputs-20261011/leaves.log`: dequeue_entities: LLVM verified; printed body unchanged
- `sc-core-merged-inputs-20261011/nonnull.log`: LLVM verified; printed body unchanged
- `sc-core-merged-inputs-20261011/wk-readback.json`: write_effects.unattributed_by_reason.opaque_call_memory_effect=3208
- `sc-core-merged-inputs-20261011/wk-readback.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=1715
- `sc-core-merged-inputs-20261011/wk-readback.json`: write_effects.unattributed_by_reason.unmapped_code_residence=12845

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-merged-inputs-20261011.tar.gz.001.csv](sc-core-merged-inputs-20261011.tar.gz.001.csv).
