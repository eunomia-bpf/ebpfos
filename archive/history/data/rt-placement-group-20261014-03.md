# rt-placement-group-20261014-03

Recorded 2026-10-10 from `results/rt-placement-group-20261014-03`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/placement-group-analysis.md](../../archive/experiments/rt-component-runtime/placement-group-analysis.md):

> Final compressed raw: `results/rt-placement-group-20261014-03/`, four-vCPU,
> 1-GiB owned KVM, Linux 7.1.8 #6, Clang/LLD 18.1.3. Actual image SHA256 is
> `2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
> actual libbpf SHA256 is
> `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
> The retained compiler record gives the seven actual lowering stages and tool
> identities; WK's open-boundary compiler is a separate measurement.

Recorded command/input/tool observations:

- `rt-placement-group-20261014-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !288, splitDebugInlining: false, nameTableKind: None)
- `rt-placement-group-20261014-03/entry2-ir.log.gz`: !319 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-placement-group-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !288, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-placement-group-20261014-03/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-placement-group-20261014-03/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-placement-group-20261014-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-placement-group-20261014-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-placement-group-20261014-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-placement-group-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-202
- `rt-placement-group-20261014-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-202
- `rt-placement-group-20261014-03/native/component-8-verifier.log.gz`: processed 3503 insns (limit 1000000) max_states_per_insn 4 total_states 182 peak_states 261 mark_read 0
- `rt-placement-group-20261014-03/native/component-5-verifier.log.gz`: processed 3637 insns (limit 1000000) max_states_per_insn 4 total_states 179 peak_states 261 mark_read 0
- `rt-placement-group-20261014-03/native/component-1-verifier.log.gz`: processed 3637 insns (limit 1000000) max_states_per_insn 4 total_states 179 peak_states 261 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 263 regular files and read 183 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-placement-group-20261014-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-group-20261014-03/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-placement-group-20261014-03.001.csv](rt-placement-group-20261014-03.001.csv), [rt-placement-group-20261014-03.002.csv](rt-placement-group-20261014-03.002.csv), [rt-placement-group-20261014-03.003.csv](rt-placement-group-20261014-03.003.csv), [rt-placement-group-20261014-03.004.csv](rt-placement-group-20261014-03.004.csv), [rt-placement-group-20261014-03.005.csv](rt-placement-group-20261014-03.005.csv), [rt-placement-group-20261014-03.006.csv](rt-placement-group-20261014-03.006.csv), [rt-placement-group-20261014-03.007.csv](rt-placement-group-20261014-03.007.csv).
