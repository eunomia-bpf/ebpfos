# rt-loaded-effects-20261012-02.tar.gz

Recorded 2026-10-10 from `results/rt-loaded-effects-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loaded-effects-analysis.md](../../archive/experiments/rt-component-runtime/loaded-effects-analysis.md):

> Run 02 passes that boundary but
> rejects the manager with EACCES at 2,551 instructions, `R3 invalid mem access
> 'mem_or_null'`. Verbose run 03
> uses the byte-identical BPF object and identifies the first handle read in
> independent `ebpfos_program_remove_effects`, with a nullable 496-byte registration
> formal. The authored runtime APIs now explicitly refuse NULL inputs with EINVAL;
> no compiler-inserted Linux check, forced inlining, stronger trust promise or
> verifier change is used. All three native guests complete with eight rollbacks,
> nine removals and zero failures. Their compiled guests execute no source entries.

Recorded command/input/tool observations:

- `rt-loaded-effects-20261012-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !854, globals: !2189, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-effects-20261012-02/entry2-ir.log.gz`: !2213 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-loaded-effects-20261012-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !854, globals: !2189, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-loaded-effects-20261012-02/compiled/control.log.gz`: libbpf: prog 'rt_reference_manager': BPF program load failed: -EACCES
- `rt-loaded-effects-20261012-02/compiled/control.log.gz`: libbpf: prog 'rt_reference_manager': failed to load: -EACCES
- `rt-loaded-effects-20261012-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-loaded-effects-20261012-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-loaded-effects-20261012-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-loaded-effects-20261012-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-
- `rt-loaded-effects-20261012-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-effects-20261012-
- `rt-loaded-effects-20261012-02/native/child-5-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0
- `rt-loaded-effects-20261012-02/native/child-7-verifier.log.gz`: stack depth 24+0+0+0
- `rt-loaded-effects-20261012-02/native/child-7-verifier.log.gz`: processed 757 insns (limit 1000000) max_states_per_insn 5 total_states 72 peak_states 57 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 159 regular files and read 102 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-loaded-effects-20261012-02/compiled/manager-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/policy.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/inflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/effect-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-loaded-effects-20261012-02/native/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-loaded-effects-20261012-02.tar.gz.001.csv](rt-loaded-effects-20261012-02.tar.gz.001.csv).
