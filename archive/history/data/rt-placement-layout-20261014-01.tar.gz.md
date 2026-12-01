# rt-placement-layout-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-placement-layout-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/placement-layout-analysis.md](../../archive/experiments/rt-component-runtime/placement-layout-analysis.md):

> Raw execution is compressed under `results/rt-placement-layout-20261014-01/`.
> Both four-vCPU, 1-GiB KVM guests run Linux 7.1.8 #6, built by Clang/LLD 18.1.3.
> The image SHA256 is
> `2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
> libbpf SHA256 is
> `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
> The retained compiler record gives the seven actual lowering stages and frozen
> compiler sources. Canonical IR/BTF and the image are read in place; selected
> units, schema, generated C, tools, objects, native oracle and logs are archived.

Recorded command/input/tool observations:

- `rt-placement-layout-20261014-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !296, splitDebugInlining: false, nameTableKind: None)
- `rt-placement-layout-20261014-01/entry2-ir.log.gz`: !327 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-placement-layout-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !296, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-placement-layout-20261014-01/extract-initial.log.gz`: json.decoder.JSONDecodeError: Extra data: line 2 column 1 (char 393)
- `rt-placement-layout-20261014-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-placement-layout-20261014-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-placement-layout-20261014-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-placement-layout-20261014-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-placement-layout-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layo
- `rt-placement-layout-20261014-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layo
- `rt-placement-layout-20261014-01/native/component-5-verifier.log.gz`: processed 3637 insns (limit 1000000) max_states_per_insn 4 total_states 179 peak_states 261 mark_read 0
- `rt-placement-layout-20261014-01/native/component-1-verifier.log.gz`: processed 3637 insns (limit 1000000) max_states_per_insn 4 total_states 179 peak_states 261 mark_read 0
- `rt-placement-layout-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-layout-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-placement-layout-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-placement-layout-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 287 regular files and read 194 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-placement-layout-20261014-01/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-placement-layout-20261014-01/compiled/shared-maps.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

20 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-placement-layout-20261014-01.tar.gz.001.csv](rt-placement-layout-20261014-01.tar.gz.001.csv).
