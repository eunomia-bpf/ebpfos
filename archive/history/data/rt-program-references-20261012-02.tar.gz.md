# rt-program-references-20261012-02.tar.gz

Recorded 2026-10-10 from `results/rt-program-references-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/reference-analysis.md](../../archive/experiments/rt-component-runtime/reference-analysis.md):

> Run 01 and
> run 02 admit the initial
> component in native KVM but fail before completing the held-entry trial. Run 02
> records a found BTF variable with no selected map descriptor. Source inspection
> shows `bpf_map__reuse_fd` can replace the source map's name with the kernel display
> name. Retaining the map object selected before reuse fixes the subsequent lookup;
> exact before/after names were not logged. These runs have no completed source
> comparison and their compiled guests are not run. Original logs remain compressed.

Recorded command/input/tool observations:

- `rt-program-references-20261012-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !836, globals: !2137, splitDebugInlining: false, nameTableKind: None)
- `rt-program-references-20261012-02/entry2-ir.log.gz`: !2161 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-program-references-20261012-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !836, globals: !2137, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-program-references-20261012-02/failure.log.gz`: if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
- `rt-program-references-20261012-02/failure.log.gz`: RuntimeError: native controller failed
- `rt-program-references-20261012-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-program-references-20261012-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-program-references-20261012-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-program-references-20261012-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-prog
- `rt-program-references-20261012-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-references-20261012-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-prog
- `rt-program-references-20261012-02/native/child-0-verifier.log.gz`: processed 645 insns (limit 1000000) max_states_per_insn 3 total_states 61 peak_states 61 mark_read 0
- `rt-program-references-20261012-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-program-references-20261012-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 118 regular files and read 73 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-program-references-20261012-02.tar.gz.001.csv](rt-program-references-20261012-02.tar.gz.001.csv).
