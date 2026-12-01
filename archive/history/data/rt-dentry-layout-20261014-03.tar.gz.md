# rt-dentry-layout-20261014-03.tar.gz

Recorded 2026-10-10 from `results/rt-dentry-layout-20261014-03.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/dentry-layout-analysis.md](../../archive/experiments/rt-component-runtime/dentry-layout-analysis.md):

> - `results/rt-dentry-layout-20261014-01/`: host preparation reaches contract
>   packaging, which refuses absent owned-record BTF. Component C now provides
>   real storage definitions reused from the manager's maps. No KVM guest ran.
>   Initial host development also retained refusals on enum leaves, const
>   pointer views and the PID's anonymous struct before adding the conservative
>   structural cases described above.
> - `results/rt-dentry-layout-20261014-02/`: one native guest executes eighteen
>   requests. Copies refuse because top-level const prevents recognizing the
>   operations-table subobject; no layout publication succeeds. The refusal
>   preserves the active version. This is repaired by the qualified address
>   match, not an unchecked cast or pointer-byte copy.
> - `results/rt-dentry-layout-20261014-03/`: native completes all 152 requests
>   without failure. The compiled manager load returns `ENOSPC`; its level-two
>   verifier log fills exactly 16,777,215 bytes and ends with the 78,953-work
>   success statistics. The next attempt lowers only manager log verbosity;
>   all three executable objects remain identical. No compiled source request
>   is attributed to this failed manager load.
> - `results/rt-dentry-layout-20261014-04/`: both final KVM guests pass. Manager
>   logging is level one; all nine component logs per guest remain level two
>   and retain both independently checked original entries. The initial
>   controller snapshot and the actual lower-verbosity compilation input are
>   separately retained. Final host diagnostics and the byte-identical
>   generator comparison are supplemen [context excerpt ends]

Recorded command/input/tool observations:

- `rt-dentry-layout-20261014-03/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !266, globals: !855, splitDebugInlining: false, nameTableKind: None)
- `rt-dentry-layout-20261014-03/component2-ir.log.gz`: !872 = distinct !DICompileUnit(language: DW_LANG_C11, file: !873, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-dentry-layout-20261014-03/component2-ir.log.gz`: !874 = distinct !DICompileUnit(language: DW_LANG_C11, file: !875, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-dentry-layout-20261014-03/component2-ir.log.gz`: !3621 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3614, file: !3567, line: 100, baseType: !3622, size: 64, offset: 128)
- `rt-dentry-layout-20261014-03/component2-ir.log.gz`: !7305 = !DIEnumerator(name: "FS_CONTEXT_FAILED", value: 6)
- `rt-dentry-layout-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-dentry-layout-20261014-03/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-dentry-layout-20261014-03/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-dentry-layout-20261014-03/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-dentry-layout-20261014-03/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-dentry-layout-20261014-03/btf-report.json.gz`: type_versions.seqcount_spinlock[0].size=4
- `rt-dentry-layout-20261014-03/btf-report.json.gz`: type_versions.seqcount_spinlock[0].version=ff1a57eb6f7accabcd730ddf89058372b59d24cfe851e9415f395cf6d3febfcf
- `rt-dentry-layout-20261014-03/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-layout-20261014-03/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-dentry-layout-20261014-03/work/context1.bc", "-o", "/workspaces/repository/results/rt-dentry-layout-20261014-03/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 244 regular files and read 159 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-dentry-layout-20261014-03/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/compiled/ordinary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/native/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/native/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-dentry-layout-20261014-03/native/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-dentry-layout-20261014-03.tar.gz.001.csv](rt-dentry-layout-20261014-03.tar.gz.001.csv).
