# rt-setup-filesystem-regression-20261014-02

Recorded 2026-10-10 from `results/rt-setup-filesystem-regression-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/exec-README.md](../../archive/experiments/rt-component-runtime/native-entry/exec-README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/native-entry/run.py --busybox-exec \
>   --out results/rt-busybox-exec-replay
> python3 archive/experiments/rt-component-runtime/native-entry/extract_setup.py --exec \
>   --run results/rt-busybox-exec-replay \
>   --regression results/rt-setup-filesystem-regression-20261014-02 \
>   --out /tmp/rt-busybox-exec-tables
> ```

Recorded command/input/tool observations:

- `rt-setup-filesystem-regression-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !331, globals: !757, splitDebugInlining: false, nameTableKind: None)
- `rt-setup-filesystem-regression-20261014-02/component2-ir.log.gz`: !785 = distinct !DICompileUnit(language: DW_LANG_C11, file: !786, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !787, retainedTypes: !1905, globals: !2452, splitDebugInlining: false, nameTableKind: None)
- `rt-setup-filesystem-regression-20261014-02/component2-ir.log.gz`: !8755 = distinct !DICompileUnit(language: DW_LANG_C11, file: !8756, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !8757, retainedTypes: !9060, globals: !2452, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-setup-filesystem-regression-20261014-02/component2-ir.log.gz`: !1731 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-setup-filesystem-regression-20261014-02/component2-ir.log.gz`: !1732 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-setup-filesystem-regression-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/runti
- `rt-setup-filesystem-regression-20261014-02/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-setup-filesystem-regression-20261014-02/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-setup-filesystem-regression-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-setup-filesystem-regression-20261014-02/compiled/control-legacy-modification-policy.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-setup-filesystem-regression-20261014-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-setup-filesystem-regression-20261014-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 206 regular files and read 123 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-setup-filesystem-regression-20261014-02/compiled/lifecycle-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/lifecycle-guards.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/lifecycles.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/operations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-setup-filesystem-regression-20261014-02/compiled/lifecycle-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

24 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-setup-filesystem-regression-20261014-02.001.csv](rt-setup-filesystem-regression-20261014-02.001.csv).
